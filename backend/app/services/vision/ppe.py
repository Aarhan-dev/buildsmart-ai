"""
From raw boxes to a per-worker PPE assessment.

The detector is good at seeing PPE that is worn and weak at its explicit "no_helmet" style
classes, so neither is trusted alone. For each worker and item the strongest positive and
negative evidence in the right body region, together with how well the worker can be seen,
feed a small logistic model fitted on the validation split (ml/export_and_calibrate.py). The output is
an estimated probability that the item is missing, and three states:

  present | missing | uncertain

`uncertain` is never reported as a violation.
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
FEATURES = ["bias", "negative", "positive", "person", "size", "head_cut"]


def region_score(boxes: list[Box], label: str, person: Box, region: tuple[float, float]) -> float:
    pad = 0.08 * person.w
    top, bottom = person.y1 + region[0] * person.h, person.y1 + region[1] * person.h
    best = 0.0
    for b in boxes:
        if b.label == label and person.x1 - pad <= b.cx <= person.x2 + pad and top <= b.cy <= bottom:
            best = max(best, b.score)
    return best


def features(boxes: list[Box], person: Box, item: str, image_h: int) -> list[float]:
    positive, negative, region = ITEMS[item]
    return [
        1.0,
        region_score(boxes, negative, person, region),
        region_score(boxes, positive, person, region),
        person.score,
        math.log(max(person.h, 8) / 100),
        1.0 if person.y1 <= 0.01 * image_h else 0.0,
    ]


def people(boxes: list[Box], min_score: float) -> list[Box]:
    """Person boxes with near-duplicates removed."""
    kept: list[Box] = []
    for b in boxes:
        if b.label == PERSON and b.score >= min_score and b.h >= 24 and all(iou(b, k) < 0.6 for k in kept):
            kept.append(b)
    return kept


@dataclass
class Worker:
    box: Box
    ppe: dict[str, dict] = field(default_factory=dict)  # item -> {state, score}
    zone: dict | None = None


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


def assess(boxes: list[Box], size: tuple[int, int], card: dict, zones: list[dict] | None = None) -> list[Worker]:
    width, height = size
    workers = []
    for person in people(boxes, card["person_threshold"]):
        worker = Worker(person)
        for item, model in card["ppe"].items():
            x = features(boxes, person, item, height)
            missing = 1 / (1 + math.exp(-sum(w * v for w, v in zip(model["weights"], x))))
            if model.get("alert") and missing >= model["missing_threshold"] and person.h >= model["min_person_px"]:
                state = "missing"
            elif x[2] >= model["present_threshold"] and missing < 0.5:
                state = "present"
            else:
                state = "uncertain"
            worker.ppe[item] = {"state": state, "score": round(missing if state != "present" else x[2], 3)}
        # Feet position decides whether someone stands inside a marked zone.
        fx, fy = person.cx / width, min(person.y2 / height, 0.999)
        worker.zone = next((z for z in zones or [] if in_polygon(fx, fy, z["polygon"])), None)
        workers.append(worker)
    return workers
