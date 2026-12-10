import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
from backend.app.services.vision.detector import Box, iou, load_image  # noqa: E402
from backend.app.services.vision.ppe import ITEMS  # noqa: E402

CLASSES = ["helmet", "gloves", "vest", "boots", "goggles", "none", "Person",
           "no_helmet", "no_goggle", "no_gloves", "no_boots"]


def samples(data: Path, split: str):
    """Yields (name, image, ground-truth boxes in pixels)."""
    for path in sorted((data / "images" / split).iterdir()):
        image = load_image(path)
        w, h = image.size
        truth = []
        for line in (data / "labels" / split / f"{path.stem}.txt").read_text().splitlines():
            if not line.strip():
                continue
            c, x, y, bw, bh = [float(v) for v in line.split()[:5]]
            truth.append(Box(CLASSES[int(c)], 1.0, (x - bw / 2) * w, (y - bh / 2) * h, (x + bw / 2) * w, (y + bh / 2) * h))
        yield path.name, image, truth


def worker_truth(truth: list[Box]) -> list[tuple[Box, dict]]:
    """Each labelled person with {item: 'present' | 'missing'}; items nobody labelled are left out."""
    out = []
    for p in [b for b in truth if b.label == "Person"]:
        state = {}
        for item, (pos, neg, (top, bottom)) in ITEMS.items():
            def near(label):
                return any(b.label == label and p.x1 - .05 * p.w <= b.cx <= p.x2 + .05 * p.w
                           and p.y1 + top * p.h <= b.cy <= p.y1 + bottom * p.h for b in truth)
            has, lacks = near(pos), near(neg)
            if has != lacks:
                state[item] = "present" if has else "missing"
        out.append((p, state))
    return out


def match(people: list[Box], target: Box, threshold=0.45):
    best = max(people, key=lambda b: iou(b, target), default=None)
    return best if best is not None and iou(best, target) >= threshold else None


def prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else None
    r = tp / (tp + fn) if tp + fn else None
    f = 2 * p * r / (p + r) if p and r else (0.0 if p is not None and r is not None else None)
    return {k: (None if v is None else round(float(v), 3)) for k, v in (("precision", p), ("recall", r), ("f1", f))}
