"""
The decision rule of model ppe-1 (until 11 December 2026), kept only so that new models can be compared with it.
It judged from the detector alone and called an item missing when it simply had not seen it.
"""
import math

from backend.app.services.vision.detector import Box, iou
from backend.app.services.vision.ppe import ITEMS, PERSON, Worker, in_polygon, region_score

FEATURES = ["bias", "negative", "positive", "person", "size", "head_cut"]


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
