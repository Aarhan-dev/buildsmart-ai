"""
Does brightening dark frames help, and below which brightness are findings unreliable?

  python ml/low_light.py --model ml/candidates/ppe-1 --data ../datasets/construction-ppe --split val

Choose settings on `val`; run `--split test` once to report them.
"""
import argparse
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance
from common import match, prf, samples, worker_truth
from backend.app.services.vision.detector import Detector
from backend.app.services.vision.monitor import brighten, brightness
from backend.app.services.vision.ppe import assess

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--model", type=Path, required=True); p.add_argument("--data", type=Path, required=True)
    p.add_argument("--split", default="val")
    a = p.parse_args()
    det = Detector(a.model / "ppe.onnx", a.model / "ppe.json")
    data = list(samples(a.data, a.split))
    for factor in (1.0, .35, .25, .18, .12, .08):
        rng = np.random.default_rng(0)
        table, levels = {f: defaultdict(lambda: [0, 0, 0]) for f in ("as is", "brightened")}, []
        for _, image, truth in data:
            dark = np.asarray(ImageEnhance.Brightness(image).enhance(factor), float)
            frame = Image.fromarray((dark + rng.normal(0, 6 if factor < 1 else 0, dark.shape)).clip(0, 255).astype("uint8"))
            levels.append(brightness(frame))
            for name, im in (("as is", frame), ("brightened", brighten(frame))):
                workers = assess(det.detect(im), im.size, det.card)
                for person, state in worker_truth(truth):
                    m = match([w.box for w in workers], person)
                    w = next((w for w in workers if m is w.box), None)
                    for item in ("helmet", "vest"):
                        if item in state:
                            hit, miss = bool(w and w.ppe[item]["state"] == "missing"), state[item] == "missing"
                            if hit or miss:
                                table[name][item][0 if hit and miss else 1 if hit else 2] += 1
        print(f"x{factor}: median brightness {np.median(levels):.0f}")
        for name, t in table.items():
            print(f"   {name:11s}", {i: tuple(prf(*t[i])[k] for k in ("precision", "recall")) for i in ("helmet", "vest")})
