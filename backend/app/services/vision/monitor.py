"""
Temporal verification and de-duplication.

A single frame never raises a violation from a video source. Workers are tracked between
frames; an item must be judged missing in `confirm_frames` of the recent window, and in most
of the frames where it could be judged at all. Once raised, the same worker does not raise
the same violation again: later sightings extend the existing record.
"""
from collections import deque
from dataclasses import dataclass, field

import numpy as np
from PIL import Image

from backend.app.services.vision.detector import Box, get_detector, iou
from backend.app.services.vision.ppe import Worker, assess

WINDOW = 12


def brightness(image: Image.Image) -> float:
    return float(np.asarray(image.convert("L").resize((64, 64), Image.BILINEAR)).mean())


def brighten(image: Image.Image, below: float = 60, target: float = 95) -> Image.Image:
    """Gamma correction for dark frames; well-lit frames are returned unchanged."""
    level = brightness(image)
    if level >= below:
        return image
    gamma = max(.35, float(np.log(target / 255) / np.log(max(level, 3) / 255)))
    return image.point([round(255 * (v / 255) ** gamma) for v in range(256)] * 3)


def analyse(image: Image.Image, zones: list[dict] | None = None, required_ppe: list[str] | None = None) -> dict:
    """Run the model on one image. Coordinates in the result are fractions of the image size."""
    detector = get_detector()
    boxes = detector.detect(brighten(image))
    workers = assess(boxes, image.size, detector.card, zones)
    level = brightness(image)
    too_dark = level < detector.card.get("min_brightness", 0)
    if too_dark:
        for w in workers:
            for p in w.ppe.values():
                if p["state"] == "missing":
                    p["state"] = "uncertain"
    if required_ppe is not None:
        for w in workers:
            w.ppe = {k: v for k, v in w.ppe.items() if k in required_ppe}
    return {"workers": workers, "too_dark": too_dark, "brightness": round(level, 1), "size": image.size,
            "model_version": detector.card["version"]}


def rel(box: Box, size) -> list[float]:
    w, h = size
    return [round(box.x1 / w, 4), round(box.y1 / h, 4), round(box.w / w, 4), round(box.h / h, 4)]


def findings(worker: Worker) -> dict[str, float]:
    """category -> score for everything this worker would be flagged for in this frame."""
    out = {f"missing_{item}": p["score"] for item, p in worker.ppe.items() if p["state"] == "missing"}
    if worker.zone:
        out["restricted_zone"] = round(worker.box.score, 3)
    return out


def public_workers(result: dict) -> list[dict]:
    return [{"bbox": rel(w.box, result["size"]), "score": round(w.box.score, 3), "ppe": w.ppe,
             "zone": w.zone["name"] if w.zone else None, "findings": sorted(findings(w))} for w in result["workers"]]


def nearby(a: list[float], b: list[float]) -> bool:
    """Same place in the frame, allowing for someone who moved about one body height."""
    dx = abs((a[0] + a[2] / 2) - (b[0] + b[2] / 2))
    dy = abs((a[1] + a[3] / 2) - (b[1] + b[3] / 2))
    reach = max(a[3], b[3])
    return dx < reach and dy < reach


@dataclass
class Track:
    id: int
    box: Box
    last_t: float
    misses: int = 0
    history: dict[str, deque] = field(default_factory=dict)  # category -> recent True / False / None
    raised: set[str] = field(default_factory=set)
    peak: dict[str, float] = field(default_factory=dict)


@dataclass
class Event:
    kind: str  # "new" | "seen"
    category: str
    track_id: int
    score: float
    frames: int
    box: list[float]
    zone: dict | None


class Tracker:
    def __init__(self, confirm_frames: int = 3, max_gap_s: float = 6.0):
        self.confirm = max(2, confirm_frames)
        self.max_gap = max_gap_s
        self.tracks: list[Track] = []
        self._next = 1

    def _associate(self, workers: list[Worker]) -> list[tuple[Worker, Track]]:
        pairs = []
        for wi, w in enumerate(workers):
            for track in self.tracks:
                overlap = iou(w.box, track.box)
                dist = np.hypot(w.box.cx - track.box.cx, w.box.cy - track.box.cy) / max(w.box.h, track.box.h, 1)
                ratio = min(w.box.h, track.box.h) / max(w.box.h, track.box.h, 1)
                if overlap >= 0.2 or (dist < 0.5 and ratio > 0.6):
                    pairs.append((overlap - dist, wi, track))
        used_w, used_t, out = set(), set(), []
        for _, wi, track in sorted(pairs, key=lambda p: -p[0]):
            if wi in used_w or track.id in used_t:
                continue
            used_w.add(wi); used_t.add(track.id); out.append((workers[wi], track))
        for wi, w in enumerate(workers):
            if wi not in used_w:
                track = Track(self._next, w.box, 0.0)
                self._next += 1
                self.tracks.append(track)
                out.append((w, track))
        return out

    def update(self, result: dict, t: float) -> list[Event]:
        events = []
        self.tracks = [k for k in self.tracks if t - k.last_t <= self.max_gap or k.last_t == 0.0]
        for worker, track in self._associate(result["workers"]):
            track.box, track.last_t = worker.box, t
            flagged = findings(worker)
            judged = {f"missing_{i}": p["state"] != "uncertain" for i, p in worker.ppe.items()}
            judged["restricted_zone"] = True
            for category, could_judge in judged.items():
                history = track.history.setdefault(category, deque(maxlen=WINDOW))
                if not could_judge:
                    continue
                history.append(category in flagged)
                if category not in flagged:
                    continue
                track.peak[category] = max(track.peak.get(category, 0), flagged[category])
                hits = sum(history)
                if category in track.raised:
                    kind = "seen"
                elif hits >= self.confirm and hits / len(history) >= 0.7:
                    track.raised.add(category)
                    kind = "new"
                else:
                    continue
                events.append(Event(kind, category, track.id, track.peak[category], hits,
                                    rel(worker.box, result["size"]), worker.zone))
        return events
