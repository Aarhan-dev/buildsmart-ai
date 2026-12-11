"""
Second look at each detected person.

The detector finds people and equipment in the whole picture. What it does not find may be missing, hidden or simply
too small, and it cannot tell which. This network sees an enlarged crop of one person and answers, for every item,
present / missing / cannot be seen. Vest and gloves are judged from the whole person, helmet and goggles from a view
of the head only: otherwise the network learns that a vest means a helmet, as nearly everyone in the training
pictures wears both or neither. A worker turned away or cut off at the chest is therefore no violation.
Trained with ml/train_checker.py; its answers are calibrated together with the detector's in ppe.py.
"""
import threading
from pathlib import Path

import numpy as np
from PIL import Image

from backend.app.services.vision.detector import MODEL_DIR, Box

STATES = ("present", "missing", "unseen")
ITEMS = ("helmet", "vest", "gloves", "goggles")
SIZE = 256
PAD = 0.08  # margin around the person, the same as in training
BATCH = 2  # people at a time, two views each: keeps memory low on a small server
HEAD_VIEW = ("helmet", "goggles")


def head_region(x1, y1, x2, y2) -> tuple[float, float, float, float]:
    """The part of a person box that holds the head: a small share of a standing person, most of someone close to a webcam."""
    w, h = x2 - x1, y2 - y1
    share = min(.75, max(.24, .7 * w / max(h, 1)))
    return x1 - .05 * w, y1 - .12 * h, x2 + .05 * w, y1 + share * h


def fit(image: Image.Image, box) -> np.ndarray:
    im = image.crop((int(max(0, box[0])), int(max(0, box[1])), int(min(image.width, box[2])), int(min(image.height, box[3]))))
    s = SIZE / max(im.size)
    im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.BILINEAR)
    out = Image.new("RGB", (SIZE, SIZE), (114, 114, 114))
    out.paste(im, ((SIZE - im.width) // 2, (SIZE - im.height) // 2))
    return np.asarray(out, np.float32).transpose(2, 0, 1) / 255


def views(image: Image.Image, p: Box) -> tuple[np.ndarray, np.ndarray]:
    return (fit(image, (p.x1 - PAD * p.w, p.y1 - PAD * p.h, p.x2 + PAD * p.w, p.y2 + PAD * p.h)),
            fit(image, head_region(p.x1, p.y1, p.x2, p.y2)))


class Checker:
    def __init__(self, path: Path = MODEL_DIR / "checker.onnx"):
        import onnxruntime as ort
        options = ort.SessionOptions()
        options.enable_cpu_mem_arena = False
        self.session = ort.InferenceSession(str(path), options, providers=["CPUExecutionProvider"])
        self._lock = threading.Lock()

    def look(self, image: Image.Image, people: list[Box]) -> list[dict[str, dict[str, float]]]:
        """For each person {item: {present, missing, unseen}}, raw network outputs that add up to 1."""
        out = []
        for k in range(0, len(people), BATCH):
            x = np.stack([v for p in people[k:k + BATCH] for v in views(image, p)])
            with self._lock:
                y = self.session.run(None, {"crops": x})[0]  # [views, items, states]
            e = np.exp(y - y.max(-1, keepdims=True)); e /= e.sum(-1, keepdims=True)
            out += [{i: dict(zip(STATES, map(float, (head if i in HEAD_VIEW else body)[j]))) for j, i in enumerate(ITEMS)} for body, head in zip(e[::2], e[1::2])]
        return out


_checker: Checker | None = None
_checker_lock = threading.Lock()


def get_checker() -> Checker:
    global _checker
    if _checker is None:
        with _checker_lock:
            if _checker is None:
                _checker = Checker()
    return _checker
