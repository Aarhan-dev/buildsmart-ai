"""
Sequence test on CCTV of one room ("PP-2 PRODUCT PUMP") that was kept out of all training and calibration.
The frames are labelled for helmets only and are minutes apart, so this tests single frames and the de-duplication,
not smooth motion.

  python ml/video_test.py --datasets ../datasets --old runs/ppe-1 --out ml/reports/ppe-4-cctv.json
"""
import argparse
import json
from collections import Counter
from pathlib import Path

import previous_rule
from common import match, prf
from prepare_data import KAXSI, coco
from workers import heads_to_people, pump_camera
from backend.app.services.vision.detector import Detector, load_image
from backend.app.services.vision.monitor import Tracker, analyse, brighten

if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--datasets", type=Path, required=True); a.add_argument("--old", type=Path, required=True); a.add_argument("--out", type=Path, required=True)
    a = a.parse_args()
    det = Detector(); old_card = json.loads((a.old / "ppe.json").read_text()); table = {"old": Counter(), "new": Counter()}
    frames = sorted(((f, b) for f, b in coco(a.datasets / "ppes-kaxsi/test", KAXSI) if pump_camera(f.name)), key=lambda x: x[0].name)
    raised = []; tracker = Tracker(3, 1e9)
    for n, (f, boxes) in enumerate(frames):
        image = load_image(f); lit = brighten(image)
        result = analyse(image, None, ["helmet"])
        found = {"new": result["workers"], "old": previous_rule.assess(det.detect(lit), image.size, old_card)}
        for person, state in heads_to_people(det, image, boxes):
            for k, workers in found.items():
                m = match([w.box for w in workers], person); w = next((w for w in workers if w.box is m), None)
                if state.get("helmet"):
                    table[k][state["helmet"], w.ppe["helmet"]["state"] if w else "not found"] += 1
        for e in tracker.update(result, n + 1.0):
            if e.kind == "new":
                raised.append({"frame": f.name, "category": e.category, "score": e.score})
    out = {"frames": len(frames), "raised": raised}
    for k, t in table.items():
        tp, fp = t["missing", "missing"], t["present", "missing"]; fn = sum(v for (x, _), v in t.items() if x == "missing") - tp
        ok, wrong = t["present", "present"], t["missing", "present"]; worn = sum(v for (x, _), v in t.items() if x == "present")
        out[k] = {"missing": {**prf(tp, fp, fn), "tp": tp, "fp": fp, "fn": fn}, "present": prf(ok, wrong, worn - ok), "confusion": {f"{x} -> {y}": v for (x, y), v in sorted(t.items())}}
        print(k, out[k])
    print(len(frames), "frames, raised:", raised); a.out.write_text(json.dumps(out, indent=1))
