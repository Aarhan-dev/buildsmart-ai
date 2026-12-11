"""
Training list for the detector: the merged set with fewer pictures of the rooftop figure, plus Construction-PPE 2026
(CC BY 4.0) translated to our classes. Pictures are linked, not copied. Nothing from vg-ppe or vg-eval: those photos are
the independent test (ml/independent.py).

  python ml/prepare_2026.py --datasets ../datasets      -> ../datasets/merged-2026
"""
import argparse
import os
import shutil
from pathlib import Path

from train import CLASSES
from workers import NEW, ROOFTOP, ROOFTOP_KEPT

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--datasets", type=Path, required=True); root = a.parse_args().datasets.resolve()
    out = root / "merged-2026"
    if out.exists():
        shutil.rmtree(out)  # links and label files made by this script only
    for k in ("images", "labels"):
        (out / k / "train").mkdir(parents=True)
    skip, n = {Path(f).stem for f in ROOFTOP[ROOFTOP_KEPT:]}, [0, 0]
    for f in sorted((root / "merged/images/train").iterdir()):
        if f.name.startswith("vg_") or any(f.stem == s or f.stem.endswith("_" + s) or f.stem.endswith("-" + s) for s in skip):
            continue
        os.symlink(f.resolve(), out / "images/train" / f.name)
        label = root / "merged/labels/train" / f"{f.stem}.txt"
        if label.exists():
            os.symlink(label.resolve(), out / "labels/train" / label.name)
        n[0] += 1
    for f in sorted((root / "construction-ppe-2026/images/train").iterdir()):
        lines = []
        for line in (root / "construction-ppe-2026/labels/train" / f"{f.stem}.txt").read_text().splitlines():
            c, *box = line.split()
            if NEW[int(c)] in CLASSES:  # no forklifts
                lines.append(" ".join([str(CLASSES.index(NEW[int(c)])), *box]))
        os.symlink(f, out / "images/train" / f"new_{f.name}"); (out / "labels/train" / f"new_{f.stem}.txt").write_text("\n".join(lines)); n[1] += 1
    print("pictures: merged", n[0], "new", n[1])
