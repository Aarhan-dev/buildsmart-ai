"""
PPE object detector on ONNX Runtime.

PyTorch is only needed for training (requirements-ml.txt). Serving the exported model keeps
the API small enough for a 512 MB instance. The session is created on first use.
"""
import json
import logging
import threading
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

logger = logging.getLogger("safesite.vision")

MODEL_DIR = Path(__file__).resolve().parents[2] / "models" / "weights"
ONNX_PATH = MODEL_DIR / "ppe.onnx"
CARD_PATH = MODEL_DIR / "ppe.json"


@dataclass
class Box:
    label: str
    score: float
    x1: float
    y1: float
    x2: float
    y2: float

    @property
    def cx(self): return (self.x1 + self.x2) / 2
    @property
    def cy(self): return (self.y1 + self.y2) / 2
    @property
    def w(self): return self.x2 - self.x1
    @property
    def h(self): return self.y2 - self.y1


def iou(a: Box, b: Box) -> float:
    iw = min(a.x2, b.x2) - max(a.x1, b.x1)
    ih = min(a.y2, b.y2) - max(a.y1, b.y1)
    if iw <= 0 or ih <= 0:
        return 0.0
    inter = iw * ih
    return inter / (a.w * a.h + b.w * b.h - inter + 1e-9)


def session_options():
    """
    One thread that sleeps when it is idle. The live server has a fraction of one processor, so further threads gain
    nothing there, and by default they wait in a busy loop: that doubled the processor time of a picture when measured.
    """
    import onnxruntime as ort
    options = ort.SessionOptions()
    options.enable_cpu_mem_arena = False  # steadier memory on small instances
    options.intra_op_num_threads = 1
    options.add_session_config_entry("session.intra_op.allow_spinning", "0")
    return options


class Detector:
    # Raw floor. Deciding what counts as a finding happens later, with calibrated scores.
    RAW_CONFIDENCE = 0.05
    NMS_IOU = 0.6

    def __init__(self, onnx_path: Path = ONNX_PATH, card_path: Path = CARD_PATH):
        import onnxruntime as ort
        self.card = json.loads(card_path.read_text())
        self.names: list[str] = self.card["classes"]
        self.size: int = self.card["input_size"]
        self.session = ort.InferenceSession(str(onnx_path), session_options(), providers=["CPUExecutionProvider"])
        self.input_name = self.session.get_inputs()[0].name
        self._lock = threading.Lock()

    def _prepare(self, image: Image.Image):
        w, h = image.size
        scale = min(self.size / w, self.size / h)
        nw, nh = round(w * scale), round(h * scale)
        canvas = Image.new("RGB", (self.size, self.size), (114, 114, 114))
        dx, dy = (self.size - nw) // 2, (self.size - nh) // 2
        canvas.paste(image.resize((nw, nh), Image.BILINEAR), (dx, dy))
        tensor = np.asarray(canvas, dtype=np.float32).transpose(2, 0, 1)[None] / 255.0
        return np.ascontiguousarray(tensor), scale, dx, dy

    def detect(self, image: Image.Image) -> list[Box]:
        """Boxes in pixels of `image`, per-class NMS, highest score first."""
        tensor, scale, dx, dy = self._prepare(image)
        with self._lock:
            out = self.session.run(None, {self.input_name: tensor})[0][0]  # [4 + classes, anchors]
        boxes, scores = out[:4].T, out[4:].T
        cls = scores.argmax(1)
        best = scores[np.arange(len(scores)), cls]
        keep = best >= self.RAW_CONFIDENCE
        boxes, cls, best = boxes[keep], cls[keep], best[keep]
        xy = np.empty_like(boxes)
        xy[:, 0] = (boxes[:, 0] - boxes[:, 2] / 2 - dx) / scale
        xy[:, 1] = (boxes[:, 1] - boxes[:, 3] / 2 - dy) / scale
        xy[:, 2] = (boxes[:, 0] + boxes[:, 2] / 2 - dx) / scale
        xy[:, 3] = (boxes[:, 1] + boxes[:, 3] / 2 - dy) / scale
        xy[:, [0, 2]] = xy[:, [0, 2]].clip(0, image.width)
        xy[:, [1, 3]] = xy[:, [1, 3]].clip(0, image.height)
        result: list[Box] = []
        for c in np.unique(cls):
            idx = np.where(cls == c)[0]
            idx = idx[np.argsort(-best[idx])]
            while len(idx):
                i, rest = idx[0], idx[1:]
                x1, y1, x2, y2 = xy[i]
                result.append(Box(self.names[c], float(best[i]), float(x1), float(y1), float(x2), float(y2)))
                iw = (np.minimum(x2, xy[rest, 2]) - np.maximum(x1, xy[rest, 0])).clip(0)
                ih = (np.minimum(y2, xy[rest, 3]) - np.maximum(y1, xy[rest, 1])).clip(0)
                inter = iw * ih
                area = (xy[rest, 2] - xy[rest, 0]) * (xy[rest, 3] - xy[rest, 1])
                overlap = inter / ((x2 - x1) * (y2 - y1) + area - inter + 1e-9)
                idx = rest[overlap < self.NMS_IOU]
        return sorted(result, key=lambda b: -b.score)


def load_image(source) -> Image.Image:
    """Decode with the phone's EXIF rotation applied."""
    image = Image.open(source)
    return ImageOps.exif_transpose(image).convert("RGB")


_detector: Detector | None = None
_detector_lock = threading.Lock()


def get_detector() -> Detector:
    global _detector
    if _detector is None:
        with _detector_lock:
            if _detector is None:
                _detector = Detector()
                logger.info("PPE model %s loaded", _detector.card["version"])
    return _detector


def model_card() -> dict:
    """Model metadata without loading the model itself."""
    return json.loads(CARD_PATH.read_text())
