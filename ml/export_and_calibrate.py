"""
Export a trained checkpoint to ONNX and fit the per-worker decision layer on the VAL split.

  python ml/export_and_calibrate.py --weights runs/ppe-finetune/weights/best.pt \
      --data ../datasets/construction-ppe --version ppe-2 --out ml/candidates/ppe-2
"""
import argparse
import json
import shutil
from datetime import date
from pathlib import Path

import numpy as np
from common import CLASSES, match, samples, worker_truth
from backend.app.services.vision.detector import Detector
from backend.app.services.vision.ppe import ITEMS
from previous_rule import FEATURES, features, people

MIN_PRECISION = {"helmet": 0.85, "vest": 0.85, "gloves": 0.80, "goggles": 0.80, "boots": 0.85}
MIN_BRIGHTNESS = 38  # chosen on val with low_light.py: darker frames give too many false alarms
MIN_NEGATIVES = 15  # fewer labelled "missing" workers than this cannot support an alert


def fit(X, y, l2=0.3, steps=60):
    """Ridge logistic regression (Newton). The bias is not penalised."""
    w, reg = np.zeros(X.shape[1]), np.eye(X.shape[1]) * l2
    reg[0, 0] = 1e-6
    for _ in range(steps):
        p = 1 / (1 + np.exp(-(X @ w).clip(-30, 30)))
        step = np.linalg.solve(X.T @ (X * (p * (1 - p))[:, None]) + reg, X.T @ (p - y) + reg @ w)
        w -= step
        if np.abs(step).max() < 1e-6:
            break
    return w


def cross_val_scores(X, y, folds=5):
    rng = np.random.default_rng(0)
    fold = np.empty(len(y), int)
    for c in (0, 1):  # stratified
        idx = rng.permutation(np.where(y == c)[0])
        fold[idx] = np.arange(len(idx)) % folds
    s = np.empty(len(y))
    for k in range(folds):
        s[fold == k] = 1 / (1 + np.exp(-(X[fold == k] @ fit(X[fold != k], y[fold != k]))))
    return s


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--weights", required=True); a.add_argument("--data", type=Path, nargs="+", required=True, help="one or more datasets; their val splits are used together")
    a.add_argument("--version", required=True); a.add_argument("--out", type=Path, required=True)
    a.add_argument("--imgsz", type=int, default=640)
    a = a.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)

    from ultralytics import YOLO
    exported = YOLO(a.weights).export(format="onnx", imgsz=a.imgsz, simplify=True, opset=17, dynamic=False)
    shutil.move(exported, a.out / "ppe.onnx")
    card = {"version": a.version, "created": str(date.today()), "architecture": "YOLO11n", "input_size": a.imgsz,
            "classes": CLASSES, "features": FEATURES, "person_threshold": 0.35, "min_brightness": MIN_BRIGHTNESS, "ppe": {}}
    (a.out / "ppe.json").write_text(json.dumps(card))
    det = Detector(a.out / "ppe.onnx", a.out / "ppe.json")

    rows = {i: ([], []) for i in ITEMS}
    positives = {i: ([], []) for i in ITEMS}
    for _, image, truth in (x for d in a.data for x in samples(d, "val")):
        boxes = det.detect(image)
        found = people(boxes, card["person_threshold"])
        for person, state in worker_truth(truth):
            m = match(found, person)
            for item, s in state.items():
                if m:
                    rows[item][0].append(features(boxes, m, item, image.height)); rows[item][1].append(s == "missing")

    for item, (X, y) in rows.items():
        X, y = np.array(X, float), np.array(y, float)
        scores = cross_val_scores(X, y)
        best = None
        for t in np.arange(0.30, 0.96, 0.01):
            tp, fp = ((scores >= t) & (y == 1)).sum(), ((scores >= t) & (y == 0)).sum()
            if tp and tp / (tp + fp) >= MIN_PRECISION[item] and (best is None or tp > best[1]):
                best = (round(float(t), 2), tp, tp / (tp + fp), tp / y.sum())
        # positive threshold: best F1 for "the item is visibly worn"
        pt = max(np.arange(0.1, 0.8, 0.02), key=lambda t: 2 * ((X[:, 2] >= t) & (y == 0)).sum() / max(1, (X[:, 2] >= t).sum() + (y == 0).sum()))
        alert = bool(best and y.sum() >= MIN_NEGATIVES)
        card["ppe"][item] = {
            "weights": [round(float(v), 4) for v in fit(X, y)],
            "alert": alert, "missing_threshold": best[0] if best else 0.95, "present_threshold": round(float(pt), 2),
            "min_person_px": 60 if item in ("helmet", "vest") else 120,
            "calibration": {"workers": int(len(y)), "missing": int(y.sum()),
                            "cv_precision": round(float(best[2]), 3) if best else None,
                            "cv_recall": round(float(best[3]), 3) if best else None},
        }
        print(item, card["ppe"][item])
    (a.out / "ppe.json").write_text(json.dumps(card, indent=1))
