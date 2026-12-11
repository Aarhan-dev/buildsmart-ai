"""Which person boxes to keep: labelled people found, and boxes with no labelled person, on validation pictures."""
import sys
from pathlib import Path
from common import match
from backend.app.services.vision.checker import Checker
from backend.app.services.vision.detector import Detector, iou
from second_look import seen

def inside(a, b):
    iw, ih = min(a.x2, b.x2) - max(a.x1, b.x1), min(a.y2, b.y2) - max(a.y1, b.y1)
    return max(0, iw) * max(0, ih) / (a.w * a.h + 1e-9)

def keep(boxes, score, overlap, contain):
    out = []
    for b in boxes:
        if b.label == "Person" and b.score >= score and b.h >= 24 and all(iou(b, k) < overlap and max(inside(b, k), inside(k, b)) < contain for k in out):
            out.append(b)
    return out

if __name__ == "__main__":
    run, root = Path(sys.argv[1]), Path("../datasets"); det = Detector(); ck = Checker(run / "checker.onnx")
    data = {d: seen(det, ck, root / d, "val", run / "seen") for d in ("construction-ppe", "vg-eval")}
    for score in (.35, .45, .5, .55, .6):
        for overlap, contain in ((.6, 2), (.6, .85), (.55, .75), (.5, .7)):
            line = []
            for d, rows in data.items():
                found = total = ghosts = kept = 0
                for r in rows:
                    ks = keep(r["boxes"], score, overlap, contain); truth = [p for p, _ in r["people"]]
                    kept += len(ks); ghosts += sum(match(truth, k) is None for k in ks)
                    total += len(truth); found += sum(match(ks, p) is not None for p in truth)
                line.append(f"{d[:6]} found {found}/{total} ghosts {ghosts}/{kept}")
            print(score, overlap, contain, "|", " | ".join(line))
