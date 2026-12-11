"""
Temporal verification and de-duplication.

A single frame never raises a violation from a video source. Workers are tracked between
frames; an item must be judged missing in the last `confirm_frames` frames in which it could be
judged, and in most of the recent ones. Frames in which it cannot be judged count for neither side.
Once raised, the same worker does not raise the same violation again: later sightings extend the record.
"""
from collections import deque
from dataclasses import dataclass, field

import numpy as np
from PIL import Image

from backend.app.services.vision.checker import get_checker
from backend.app.services.vision.detector import Box, get_detector, iou
from backend.app.services.vision.ppe import Worker, assess, people

WINDOW = 12
LONGEST_GAP = 30.0  # seconds; after that a person in the same place may well be somebody else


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
    """The one way pictures are judged: live cameras, photos and videos all come through here."""
    detector = get_detector()
    lit = brighten(image)
    boxes = detector.detect(lit)
    persons = people(boxes, detector.card["person"])
    workers = assess(boxes, persons, get_checker().look(lit, persons) if persons else [], image.size, detector.card, zones)
    level = brightness(image)
    too_dark = level < detector.card.get("min_brightness", 0)
    if too_dark:
        for w in workers:
            for p in w.ppe.values():
                if p["state"] == "missing":
                    p.update(state="uncertain", reason="dark")
    for w in workers:
        # Everything is shown, but only what the project requires can become a violation.
        for item, p in w.ppe.items():
            p["required"] = required_ppe is None or item in required_ppe
        if not w.ppe["boots"]["required"] and w.ppe["boots"]["state"] != "present":
            del w.ppe["boots"]
    return {"workers": workers, "too_dark": too_dark, "brightness": round(level, 1), "size": image.size,
            "model_version": detector.card["version"]}


def rel(box: Box, size) -> list[float]:
    w, h = size
    return [round(box.x1 / w, 4), round(box.y1 / h, 4), round(box.w / w, 4), round(box.h / h, 4)]


def findings(worker: Worker) -> dict[str, float]:
    """category -> score for everything this worker would be flagged for in this frame."""
    out = {f"missing_{item}": p["score"] for item, p in worker.ppe.items() if p["required"] and p["state"] == "missing"}
    if worker.zone:
        out["restricted_zone"] = round(worker.box.score, 3)
    return out


def assessment(w: Worker) -> str:
    """
    confirmed  missing in several frames of a video source
    possible   missing in this picture; a person or further frames have to confirm it
    uncertain  nothing missing, but not everything could be judged
    compliant  every required item was seen
    """
    if w.confirmed:
        return "confirmed"
    if findings(w):
        return "possible"
    return "compliant" if all(p["state"] == "present" for p in w.ppe.values() if p["required"] and p["reason"] != "not_judged") else "uncertain"


def public_workers(result: dict) -> list[dict]:
    return [{"bbox": rel(w.box, result["size"]), "score": round(w.box.score, 3), "ppe": w.ppe, "id": w.track, "assessment": assessment(w),
             "zone": w.zone["name"] if w.zone else None, "findings": sorted(findings(w)), "confirmed": sorted(w.confirmed)} for w in result["workers"]]


def short(result: dict) -> list[list]:
    """The people of one video frame in little space (read by unpack() in frontend/src/ui/people.tsx)."""
    def item(p):  # m97 = missing, 97%; uh = uncertain because hidden; a minus at the end = not required
        detail = p["reason"][0] if p["state"] == "uncertain" else "" if p["score"] is None else str(round(p["score"] * 100))
        return p["state"][0] + detail + ("" if p["required"] else "-")
    verdict = {"confirmed": "c", "possible": "p", "uncertain": "u", "compliant": "o"}
    return [[*rel(w.box, result["size"]), round(w.box.score, 2), w.track, verdict[assessment(w)], w.zone["name"] if w.zone else None,
             {i: item(p) for i, p in w.ppe.items()}] for w in result["workers"]]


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
    scores: dict[str, deque] = field(default_factory=dict)  # category -> scores of the recent frames that show it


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
        self._last: float | None = None
        self._pace = 0.0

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

    def _gap(self, t: float) -> float:
        """
        How long somebody may go unseen. A slow server can take longer per picture than max_gap, and nobody would ever
        be seen twice, so the limit follows the pace. Two long steps make a slow pace, a single one is only a pause.
        """
        step = t - self._last if self._last is not None else 0.0
        pace, self._last, self._pace = min(step, self._pace), t, step
        return max(self.max_gap, min(LONGEST_GAP, 2.5 * pace))

    def update(self, result: dict, t: float) -> list[Event]:
        events = []
        gap = self._gap(t)
        self.tracks = [k for k in self.tracks if t - k.last_t <= gap or k.last_t == 0.0]
        for worker, track in self._associate(result["workers"]):
            track.box, track.last_t, worker.track = worker.box, t, track.id
            flagged = findings(worker)
            judged = {f"missing_{i}": p["state"] != "uncertain" for i, p in worker.ppe.items() if p["required"]}
            judged["restricted_zone"] = True
            for category, could_judge in judged.items():
                history = track.history.setdefault(category, deque(maxlen=WINDOW))
                if not could_judge:
                    continue
                history.append(category in flagged)
                if category not in flagged:
                    continue
                scores = track.scores.setdefault(category, deque(maxlen=WINDOW))
                scores.append(flagged[category])
                hits, latest = sum(history), list(history)[-self.confirm:]
                if category in track.raised:
                    kind = "seen"
                elif len(latest) == self.confirm and all(latest) and hits / len(history) >= 0.7:
                    track.raised.add(category)
                    kind = "new"
                else:
                    continue
                events.append(Event(kind, category, track.id, round(sum(scores) / len(scores), 3), hits,
                                    rel(worker.box, result["size"]), worker.zone))
            # Stays confirmed through frames in which it cannot be judged, until it is judged to be in order.
            worker.confirmed = {c for c in track.raised if c in judged and track.history[c] and track.history[c][-1]}
        return events
