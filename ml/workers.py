"""
Labelled workers for the second stage: one entry per person with the state of every item
(present, missing, unseen) and, where known, the boxes of the items.

Used for training
  construction-ppe/train   its labels plus the reviewed answers in labels/construction-ppe-reviewed.json
  css-398                  helmet and vest, only where labelled
  ppes-kaxsi, web photos   helmet, only where labelled
Never used for training, so they can serve as independent tests
  vg-ppe                   other photos (many are watermarked stock pictures)
  ppes-kaxsi, "PP-2 PRODUCT PUMP" camera   timestamped CCTV of one room
"""
import json
import re
from pathlib import Path

from common import ITEMS, ROOT, samples, worker_truth
from prepare_data import CSS, KAXSI, coco, dhash, near
from backend.app.services.vision.detector import Box, Detector, iou, load_image
from backend.app.services.vision.ppe import people

CHECKED = ("helmet", "vest", "gloves", "goggles")
REVIEWED = json.loads((ROOT / "ml/labels/construction-ppe-reviewed.json").read_text())["labels"]
MIN_PX = 90


def construction(data: Path, split: str):
    """(name, image, all boxes, [(person, {item: state})]); items nobody could settle are left out."""
    for name, image, truth in samples(data, split):
        workers = []
        for k, (person, state) in enumerate(worker_truth(truth)):
            state = {i: s for i, s in state.items() if i in CHECKED} | REVIEWED.get(split, {}).get(name, {}).get(str(k), {})
            workers.append((person, state))
        yield name, image, truth, workers


def pump_camera(name: str) -> bool:
    """Frames of the one CCTV camera that is kept for testing."""
    n = name.split(".rf.")[0]
    return not re.match(r"^(\d|frame|packing)", n)


def heads_to_people(det: Detector, image, boxes: list[Box]):
    """For sets without person boxes: the detected person a labelled head belongs to."""
    out = []
    found = people(det.detect(image), .35)
    for p in found:
        mine = [b for b in boxes if p.x1 - .05 * p.w <= b.cx <= p.x2 + .05 * p.w and p.y1 - .15 * p.h <= b.cy <= p.y1 + .35 * p.h]
        if len(mine) == 1 and sum(q.x1 <= mine[0].cx <= q.x2 and q.y1 - .15 * q.h <= mine[0].cy <= q.y1 + .35 * q.h for q in found) == 1:
            out.append((p, {"helmet": "present" if mine[0].label == "helmet" else "missing"}))
    return out


def training(root: Path):
    """Training workers, without pictures that also occur in a validation or test set."""
    base = root / "construction-ppe"
    reserved = [dhash(load_image(f)) for s in ("val", "test") for f in sorted((base / "images" / s).iterdir())]
    reserved += [dhash(load_image(f)) for s in ("val", "test") for f in sorted((root / "vg-eval/images" / s).iterdir())]
    for name, image, truth, workers in construction(base, "train"):
        if not near(dhash(image), reserved, 10):
            yield "cp", image, truth, workers
    det = Detector()
    for s in ("train", "valid", "test"):
        for f, boxes in coco(root / "css-398" / s, CSS):
            image = load_image(f)
            if near(dhash(image), reserved, 10):
                continue
            workers = [(p, {i: v for i, v in st.items() if i in ("helmet", "vest")}) for p, st in worker_truth(boxes)]
            yield "css", image, boxes, workers
    for f, boxes in coco(root / "ppes-kaxsi/test", KAXSI):
        if f.name[0].isdigit() and not pump_camera(f.name):
            image = load_image(f)
            if not near(dhash(image), reserved, 10):
                yield "kaxsi", image, boxes, heads_to_people(det, image, boxes)


def crop_box(p: Box, size, pad=.08):
    """The person with a small margin, the same at training and in the app (backend/app/services/vision/checker.py)."""
    w, h = size
    return max(0, p.x1 - pad * p.w), max(0, p.y1 - pad * p.h), min(w, p.x2 + pad * p.w), min(h, p.y2 + pad * p.h)
