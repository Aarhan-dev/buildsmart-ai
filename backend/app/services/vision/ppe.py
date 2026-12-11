"""
From two networks to one honest answer per person and item: present, missing or uncertain.

For each item a small logistic model weighs what the checker says about the enlarged person together with what the
detector found at that place. It is fitted on validation pictures only (ml/calibrate.py), so a score of 0.9 means that
about nine in ten such answers were right there. "Missing" and "present" each need to pass their own limit.
Everything else is `uncertain`, with the reason, and is never reported as a violation.
"""
import math
from dataclasses import dataclass, field

from backend.app.services.vision.detector import Box, iou

# item -> (positive class, negative class, body region as fractions of the person box)
ITEMS = {
    "helmet":  ("helmet",  "no_helmet", (-0.12, 0.32)),
    "vest":    ("vest",    "none",      (0.12, 0.80)),   # dataset class "none" = torso without a vest
    "gloves":  ("gloves",  "no_gloves", (0.20, 0.95)),
    "goggles": ("goggles", "no_goggle", (-0.05, 0.35)),
    "boots":   ("boots",   "no_boots",  (0.62, 1.10)),
}
PERSON = "Person"


def region_score(boxes: list[Box], label: str, person: Box, region: tuple[float, float]) -> float:
    pad = 0.08 * person.w
    top, bottom = person.y1 + region[0] * person.h, person.y1 + region[1] * person.h
    best = 0.0
    for b in boxes:
        if b.label == label and person.x1 - pad <= b.cx <= person.x2 + pad and top <= b.cy <= bottom:
            best = max(best, b.score)
    return best


def belongings(boxes: list[Box], persons: list[Box]) -> list[list[Box]]:
    """
    For each person the equipment that can be theirs. Where people stand in front of each other one helmet lies in the
    area of two of them: it goes to the person on whom it sits where such a thing is worn.
    """
    out: list[list[Box]] = [[] for _ in persons]
    for b in boxes:
        fits = []
        for positive, negative, (top, bottom) in ITEMS.values():
            if b.label in (positive, negative):
                for k, p in enumerate(persons):
                    across, down = abs(b.cx - p.cx) / p.w, (b.cy - p.y1) / p.h
                    if across <= .58 and top <= down <= bottom:
                        fits.append((across + abs(down - (top + bottom) / 2) / (bottom - top), k))
        if fits:
            out[min(fits)[1]].append(b)
    return out


def _logit(p: float) -> float:
    p = min(max(p, 1e-4), 1 - 1e-4)
    return math.log(p / (1 - p))


def evidence(boxes: list[Box], person: Box, item: str, look: dict[str, float]) -> list[float]:
    """What both networks say about one item of one person. `look` comes from checker.py."""
    positive, negative, region = ITEMS[item]
    return [1.0, _logit(look["missing"]), _logit(look["present"]), region_score(boxes, negative, person, region),
            region_score(boxes, positive, person, region), math.log(max(person.h, 8) / 200)]


def _inside(a: Box, b: Box) -> float:
    iw, ih = min(a.x2, b.x2) - max(a.x1, b.x1), min(a.y2, b.y2) - max(a.y1, b.y1)
    return max(0.0, iw) * max(0.0, ih) / (a.w * a.h + 1e-9)


def people(boxes: list[Box], rule: dict) -> list[Box]:
    """Person boxes without second boxes of the same person, such as one around the upper body only."""
    kept: list[Box] = []
    for b in boxes:  # best first
        if b.label == PERSON and b.score >= rule["show"] and b.h >= 24 \
                and all(iou(b, k) < rule["overlap"] and max(_inside(b, k), _inside(k, b)) < rule["contain"] for k in kept):
            kept.append(b)
    return kept


@dataclass
class Worker:
    box: Box
    ppe: dict[str, dict] = field(default_factory=dict)  # item -> {state, score, reason}
    zone: dict | None = None
    track: int | None = None  # set by the tracker, for video sources
    confirmed: set[str] = field(default_factory=set)  # categories seen in enough frames


def in_polygon(x: float, y: float, polygon: list[list[float]]) -> bool:
    inside = False
    j = len(polygon) - 1
    for i in range(len(polygon)):
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def _probability(weights: list[float], x: list[float]) -> float:
    return 1 / (1 + math.exp(-max(-30.0, min(30.0, sum(w * v for w, v in zip(weights, x))))))


def judge(check: dict, x: list[float], look: dict[str, float], person: Box, rule: dict) -> dict:
    """
    {state, score, reason}. The score belongs to the state; for `uncertain` it is the chance that the item is missing.
    """
    missing, present = _probability(check["missing"], x), _probability(check["present"], x)
    if person.score < rule["judge"]:
        reason = "person"  # perhaps no person at all
    elif person.h < check["min_person_px"]:
        reason = "small"
    elif check["alert"] and missing >= check["missing_threshold"] and missing > present:
        return {"state": "missing", "score": round(missing, 3), "reason": None}
    elif present >= check["present_threshold"]:
        return {"state": "present", "score": round(present, 3), "reason": None}
    else:
        reason = "hidden" if look["unseen"] >= .5 else "unclear"
    return {"state": "uncertain", "score": round(missing, 3), "reason": reason}


def assess(boxes: list[Box], persons: list[Box], looks: list[dict], size: tuple[int, int], card: dict, zones: list[dict] | None = None) -> list[Worker]:
    width, height = size
    workers = []
    for person, look, theirs in zip(persons, looks, belongings(boxes, persons)):
        worker = Worker(person)
        for item, check in card["checks"].items():
            worker.ppe[item] = judge(check, evidence(theirs, person, item, look[item]), look[item], person, card["person"])
        # Too few pictures of missing boots to learn them: boots are shown when seen and never reported.
        seen = region_score(theirs, "boots", person, ITEMS["boots"][2])
        worker.ppe["boots"] = {"state": "present", "score": None, "reason": None} if seen >= card["boots_threshold"] and person.score >= card["person"]["judge"] \
            else {"state": "uncertain", "score": None, "reason": "not_judged"}
        # Feet position decides whether someone stands inside a marked zone.
        fx, fy = person.cx / width, min(person.y2 / height, 0.999)
        worker.zone = next((z for z in zones or [] if in_polygon(fx, fy, z["polygon"])), None) if person.score >= card["person"]["judge"] else None
        workers.append(worker)
    return workers
