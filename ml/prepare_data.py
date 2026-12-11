"""
Combine several public datasets into one training set with the app's 11 classes.

  python ml/prepare_data.py --datasets ../datasets

  construction-ppe  Ultralytics, AGPL-3.0: its own train / val / test split is kept
  vg-ppe            "ppe-detection-1" by vincentspace on Roboflow, CC BY 4.0 (helmet, vest and their absence)
  css-398           "Construction Site Safety" by Roboflow Universe Projects, CC BY 4.0
  ppes-kaxsi        "PPEs" by Personal Protective Equipment on Roboflow, CC BY 4.0: factory CCTV, only its helmet labels

Writes  merged/    training images (links) and labels
        vg-eval/   val and test pictures of vg-ppe in the app's format, never trained on

Two things would spoil the result and are handled here:
  - Leaks. Training pictures that also appear in a val or test set (same source name, or nearly the same
    picture by difference hash) are dropped. So are repeats within the CCTV footage.
  - Unlabelled objects. Each set labels only some classes, and an unlabelled glove teaches "this is background".
    The current model fills in the classes a set does not label, where it is confident.
"""
import argparse
import json
import re
import shutil
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops
from common import CLASSES
from backend.app.services.vision.detector import Box, Detector, iou, load_image

VG = {0: "helmet", 1: "no_helmet", 2: "none", 3: "Person", 4: "vest"}
CSS = {"hardhat": "helmet", "no-hardhat": "no_helmet", "no-safety vest": "none", "person": "Person", "safety vest": "vest",
       "gloves": "gloves", "safety shoes": "boots"}
KAXSI = {"helmet": "helmet", "no_helmet": "no_helmet"}
KAXSI_LIMIT = 450
FILL = 0.45  # confidence needed to add a label the set does not provide


def dhash(im: Image.Image) -> int:
    im = im.convert("L")
    edges = ImageChops.difference(im, Image.new("L", im.size, 255)).point(lambda v: 255 if v > 12 else 0).getbbox()  # white borders
    a = np.asarray((im.crop(edges) if edges else im).resize((17, 16), Image.BILINEAR), int)
    return int("".join("1" if v else "0" for v in (a[:, 1:] > a[:, :-1]).flatten()), 2)


def near(h: int, others, limit: int) -> bool:
    return any((h ^ o).bit_count() <= limit for o in others)


def yolo_file(path: Path, names: dict, w: int, h: int) -> list[Box]:
    out = []
    for line in path.read_text().splitlines():
        v = [float(x) for x in line.split()]
        if len(v) < 5 or int(v[0]) not in names:
            continue
        if len(v) > 5:  # polygon
            xs, ys = v[1::2], v[2::2]
        else:
            xs, ys = (v[1] - v[3] / 2, v[1] + v[3] / 2), (v[2] - v[4] / 2, v[2] + v[4] / 2)
        out.append(Box(names[int(v[0])], 1.0, max(0, min(xs)) * w, max(0, min(ys)) * h, min(1, max(xs)) * w, min(1, max(ys)) * h))
    return out


def coco(folder: Path, names: dict):
    d = json.loads((folder / "_annotations.coco.json").read_text())
    cat, boxes = {c["id"]: c["name"] for c in d["categories"]}, defaultdict(list)
    for a in d["annotations"]:
        if cat[a["category_id"]] in names:
            x, y, w, h = a["bbox"]
            boxes[a["image_id"]].append(Box(names[cat[a["category_id"]]], 1.0, x, y, x + w, y + h))
    for im in d["images"]:
        if boxes[im["id"]]:
            yield folder / im["file_name"], boxes[im["id"]]


def fill(truth: list[Box], found: list[Box], labelled: set[str], partial: bool) -> list[Box]:
    """Adds confident detections of classes the set leaves out. With `partial`, also of classes it labels only here and there."""
    added = []
    for b in found:
        if b.score < FILL or (b.label in labelled and not partial):
            continue
        if any(iou(b, t) > .4 for t in truth + added if t.label == b.label):
            continue
        if b.label in ("helmet", "no_helmet") and any(iou(b, t) > .15 for t in truth if t.label in ("helmet", "no_helmet")):
            continue  # a person has already decided about this head
        added.append(b)
    return truth + added


def write(out: Path, split: str, name: str, source: Path, boxes: list[Box], size) -> None:
    name = re.sub(r"[^A-Za-z0-9_-]", "_", name)
    image, label = out / "images" / split / f"{name}{source.suffix.lower()}", out / "labels" / split / f"{name}.txt"
    image.parent.mkdir(parents=True, exist_ok=True), label.parent.mkdir(parents=True, exist_ok=True)
    image.symlink_to(source.resolve())
    w, h = size
    label.write_text("\n".join(f"{CLASSES.index(b.label)} {b.cx / w:.5f} {b.cy / h:.5f} {b.w / w:.5f} {b.h / h:.5f}" for b in boxes if b.w > 1 and b.h > 1))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--datasets", type=Path, required=True)
    root = p.parse_args().datasets
    merged, held = root / "merged", root / "vg-eval"
    for d in (merged, held):
        shutil.rmtree(d, ignore_errors=True)
    det, report, count = Detector(), Counter(), Counter()

    base = root / "construction-ppe"
    reserved = [dhash(load_image(f)) for s in ("val", "test") for f in sorted((base / "images" / s).iterdir())]
    vg_files = {s: sorted((root / "vg-ppe" / s / "images").glob("*.jpg")) for s in ("train", "valid", "test")}
    source = lambda f: f.name.split(".rf.")[0]  # noqa: E731

    # Held-out pictures first: calibration (val) and a second, independent test. Near copies between the two go to neither.
    base_train = [dhash(load_image(f)) for f in sorted((base / "images/train").iterdir())]
    test_hashes, names = [], set()
    for split, target in (("test", "test"), ("valid", "val")):
        for f in vg_files[split]:
            im = load_image(f)
            h = dhash(im)
            if source(f) in names or near(h, test_hashes, 24) or near(h, base_train, 24) or near(h, reserved, 24):
                report[f"vg {split}: dropped, seen elsewhere"] += 1
                continue
            names.add(source(f)); test_hashes.append(h)
            write(held, target, f.stem, f, yolo_file(f.parents[1] / "labels" / f"{f.stem}.txt", VG, *im.size), im.size)
            report[f"vg {split}: kept for {target}"] += 1
    reserved += test_hashes

    for f in sorted((base / "images/train").iterdir()):
        im = load_image(f)
        if near(dhash(im), reserved, 10):
            report["construction-ppe train: dropped, near a held-out picture"] += 1
            continue
        boxes = yolo_file(base / "labels/train" / f"{f.stem}.txt", dict(enumerate(CLASSES)), *im.size)
        write(merged, "train", f"cp_{f.stem}", f, boxes, im.size); count.update(b.label for b in boxes); report["construction-ppe train"] += 1

    def extra(tag, pairs, labelled, partial, limit=None, distinct=0):
        kept = []
        for f, boxes in pairs:
            if limit and len(kept) >= limit:
                break
            im = load_image(f)
            h = dhash(im)
            if source(f) in names or near(h, reserved, 24):
                report[f"{tag}: dropped, near a held-out picture"] += 1
                continue
            if distinct and near(h, kept, distinct):
                report[f"{tag}: dropped, repeated frame"] += 1
                continue
            kept.append(h)
            boxes = fill(boxes, det.detect(im), labelled, partial)
            write(merged, "train", f"{tag}_{source(f)[:60]}_{f.stem[-12:]}", f, boxes, im.size); count.update(b.label for b in boxes); report[f"{tag}: used"] += 1

    def vg_pairs():
        for f in vg_files["train"]:
            label = f.parents[1] / "labels" / f"{f.stem}.txt"
            if label.exists():
                yield f, yolo_file(label, VG, *Image.open(f).size)
    extra("vg", vg_pairs(), set(VG.values()), False)
    extra("css", [x for s in ("train", "valid", "test") for x in coco(root / "css-398" / s, CSS)], set(CSS.values()), True, distinct=6)
    # Footage of people without helmets first: that is what is missing.
    cctv = sorted(coco(root / "ppes-kaxsi/test", KAXSI), key=lambda x: -sum(b.label == "no_helmet" for b in x[1]))
    extra("kaxsi", cctv, set(KAXSI.values()), True, limit=KAXSI_LIMIT, distinct=14)

    for k, v in sorted(report.items()):
        print(f"{v:5d}  {k}")
    print("labels in the training set:", dict(count))
