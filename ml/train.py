"""
Fine-tune the PPE detector.

  python ml/train.py --data ../datasets/construction-ppe --weights backend/app/models/weights/best.pt

The rare "missing PPE" classes are what the product alerts on, yet they are the weakest
classes of the original model. Images containing them are repeated in the training list.
Only the TRAIN split is touched here: thresholds are fitted on val (ml/export_and_calibrate.py) and
the final numbers come from test (ml/evaluate.py).
"""
import argparse
import collections
from pathlib import Path

CLASSES = ["helmet", "gloves", "vest", "boots", "goggles", "none", "Person",
           "no_helmet", "no_goggle", "no_gloves", "no_boots"]
RARE = {7: 3, 8: 3, 9: 3, 10: 5, 5: 2}  # class id -> how many times its images appear


def build_dataset(root: Path, out: Path) -> Path:
    lines, counts = [], collections.Counter()
    for img in sorted((root / "images/train").iterdir()):
        label = root / "labels/train" / (img.stem + ".txt")
        classes = set()
        if label.exists():
            classes = {int(l.split()[0]) for l in label.read_text().splitlines() if l.strip()}
        repeat = max([RARE.get(c, 1) for c in classes] or [1])
        lines += [str(img.resolve())] * repeat
        counts.update({c: repeat for c in classes})
    out.mkdir(parents=True, exist_ok=True)
    train_list = out / "train_oversampled.txt"
    train_list.write_text("\n".join(lines))
    yaml = out / "data.yaml"
    yaml.write_text(
        f"path: {root.resolve()}\ntrain: {train_list.resolve()}\nval: images/val\ntest: images/test\nnames:\n"
        + "".join(f"  {i}: {n}\n" for i, n in enumerate(CLASSES)))
    print("training images after oversampling:", len(lines), {CLASSES[c]: n for c, n in counts.items()})
    return yaml


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--data", required=True)
    p.add_argument("--weights", default="backend/app/models/weights/best.pt")
    p.add_argument("--epochs", type=int, default=25)
    p.add_argument("--imgsz", type=int, default=640)
    p.add_argument("--batch", type=int, default=8)
    p.add_argument("--device", default="mps")
    p.add_argument("--name", default="ppe-finetune")
    a = p.parse_args()

    from ultralytics import YOLO
    yaml = build_dataset(Path(a.data), Path("runs/ppe-data"))
    YOLO(a.weights).train(
        data=str(yaml), epochs=a.epochs, imgsz=a.imgsz, batch=a.batch, device=a.device,
        workers=2, seed=0, patience=8, optimizer="AdamW", lr0=5e-4, lrf=0.05, cos_lr=True,
        warmup_epochs=1, close_mosaic=6,
        # site conditions: exposure swings, tilted cameras, partial occlusion, distance
        hsv_v=0.55, hsv_s=0.7, degrees=6, translate=0.12, scale=0.6, erasing=0.3, mixup=0.05,
        project=str(Path("runs").resolve()), name=a.name, exist_ok=True, plots=False,
    )
