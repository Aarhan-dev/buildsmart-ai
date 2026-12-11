"""
The case that matters most on site: someone in a vest without a helmet, or with a helmet and no vest. The usual sets
hardly contain the first one, so a network can learn "vest, therefore helmet" without any score showing it.

Looks for both kinds in the part of vg-ppe that no model was trained on, without repeats and without pictures of the other sets.

  python ml/mixed_cases.py --datasets ../datasets --new ml/candidates/ppe-5 --old runs/ppe-1 [--out ml/reports/x.json] [--sheet x.jpg]
"""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from common import match, worker_truth
from compare import new_rule, old_rule, wilson
from prepare_data import VG, dhash, near, yolo_file
from backend.app.services.vision.checker import Checker
from backend.app.services.vision.detector import Detector, load_image


def pictures(root: Path, part: str):
    """
    (name, image, [(person, state)]) from vg-ppe, without repeats and without pictures of the other sets. Half of its
    pictures ("calibration") help to fit the decision layer, the other half ("test") is only ever used here. No network was trained on either.
    """
    used = [dhash(load_image(f)) for d in ("construction-ppe/images/train", "construction-ppe/images/val", "construction-ppe/images/test", "vg-eval/images/val") for f in sorted((root / d).iterdir())]
    for split in ("test", "train", "valid"):
        for f in sorted((root / "vg-ppe" / split / "images").iterdir()):
            label = root / "vg-ppe" / split / "labels" / (f.stem + ".txt")
            image = load_image(f); h = dhash(image)
            if near(h, used, 10):
                continue
            used.append(h)
            mine = "calibration" if split != "test" and int(hashlib.md5(f.name.split(".rf.")[0].encode()).hexdigest(), 16) % 2 else "test"
            people = [(p, {i: v for i, v in s.items() if i in ("helmet", "vest")}) for p, s in worker_truth(yolo_file(label, VG, *image.size)) if p.h >= 60]
            if mine == part and people:
                yield f.name, image, people


def mixed(state: dict) -> bool:
    return {state.get("helmet"), state.get("vest")} == {"present", "missing"}


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--datasets", type=Path, required=True); a.add_argument("--new", type=Path, required=True); a.add_argument("--old", type=Path, required=True)
    a.add_argument("--out", type=Path); a.add_argument("--sheet", type=Path)
    a = a.parse_args()
    det, ck = Detector(), Checker(a.new / "checker.onnx"); t, tiles = Counter(), []
    cards = {"old": (old_rule, json.loads((a.old / "ppe.json").read_text())), "new": (new_rule, json.loads((a.new / "ppe.json").read_text()))}
    from backend.app.services.vision.ppe import people as kept
    for name, image, people in pictures(a.datasets, "test"):
        people = [(p, s) for p, s in people if mixed(s)]
        if not people:
            continue
        boxes = det.detect(image); persons = [k for k, b in enumerate(boxes) if b.label == "Person" and b.score >= .25 and b.h >= 24]
        r = {"boxes": boxes, "looks": dict(zip(persons, ck.look(image, [boxes[k] for k in persons]))), "size": image.size}
        said = {k: rule(r, c) for k, (rule, c) in cards.items()}
        for p, state in people:
            kind = "vest, no helmet" if state["vest"] == "present" else "helmet, no vest"; item = "helmet" if state["vest"] == "present" else "vest"
            words = []
            for k, workers in said.items():
                m = match([w.box for w in workers], p); w = next((w for w in workers if w.box is m), None)
                words.append(w.ppe[item]["state"] if w else "not found"); t[kind, k, words[-1]] += 1
            if kind == "vest, no helmet" and a.sheet:
                c = image.crop([int(v) for v in (p.x1, p.y1, p.x2, p.y2)]); c.thumbnail((230, 260)); tiles.append((c, f"{name[:12]} {words}"))
    out = {}
    for kind in ("vest, no helmet", "helmet, no vest"):
        for k in cards:
            row = {s: v for (a1, b1, s), v in t.items() if (a1, b1) == (kind, k)}; n = sum(row.values())
            out.setdefault(kind, {})[k] = {**row, "people": n, "found": round(row.get("missing", 0) / max(n, 1), 3), "found_95": wilson(row.get("missing", 0), n)}
            print(kind, "|", k, out[kind][k])
    if a.out:
        a.out.write_text(json.dumps(out, indent=1))
    if a.sheet:
        from PIL import Image, ImageDraw
        s = Image.new("RGB", (240 * 7, 285 * ((len(tiles) + 6) // 7)), "white")
        for n, (c, words) in enumerate(tiles):
            s.paste(c, (240 * (n % 7), 285 * (n // 7) + 16)); ImageDraw.Draw(s).text((240 * (n % 7), 285 * (n // 7)), words, fill="black")
        s.save(a.sheet)
