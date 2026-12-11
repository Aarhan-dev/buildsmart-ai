"""
Where do false alarms come from? Splits the "missing" answers into three groups:
  wrong      a person labelled the item as worn
  unjudged   nobody labelled the item, usually because that body part cannot be seen
  ghost      there is no labelled person at that place

  python ml/audit.py --model backend/app/models/weights --data ../datasets/construction-ppe --split val
"""
import argparse
from collections import Counter
from pathlib import Path

from common import match, samples, worker_truth
from backend.app.services.vision.detector import Detector
from backend.app.services.vision.ppe import ITEMS
from previous_rule import assess

if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--model", type=Path, required=True); a.add_argument("--data", type=Path, nargs="+", required=True); a.add_argument("--split", default="val")
    a = a.parse_args()
    det = Detector(a.model / "ppe.onnx", a.model / "ppe.json")
    c = Counter()
    for data in a.data:
        for _, image, truth in samples(data, a.split):
            people = worker_truth(truth)
            workers = assess(det.detect(image), image.size, det.card)
            for w in workers:
                p = match([p for p, _ in people], w.box)
                state = next((s for q, s in people if q is p), None)
                c["workers"] += 1
                c["ghost workers"] += state is None
                for item in ITEMS:
                    if w.ppe[item]["state"] == "missing":
                        kind = "ghost" if state is None else {"missing": "right", "present": "wrong"}.get(state.get(item), "unjudged")
                        c[item, kind] += 1
                    if state is not None and item not in state:
                        c[item, "unlabelled workers"] += 1
    print(dict((k, v) for k, v in c.items() if isinstance(k, str)))
    for item in ITEMS:
        print(f"{item:8s}", {k: c[item, k] for k in ("right", "wrong", "unjudged", "ghost", "unlabelled workers")})
