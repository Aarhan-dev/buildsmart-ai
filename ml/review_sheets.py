"""
Sheets for correcting the labels. The public dataset often leaves an item unlabelled: sometimes because it cannot be
seen, sometimes by oversight. Those two must not be mixed up, so every such worker is looked at and answered by hand,
without showing what any model thinks. Answers go to ml/labels/reviewed.json: P worn, M visibly not worn, U cannot be seen.

  python ml/review_sheets.py --data ../datasets/construction-ppe --split val --out /tmp/sheets
"""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps
from common import ITEMS, samples, worker_truth

ASK = {"helmet": "H", "vest": "V", "gloves": "G", "goggles": "E"}
MIN_PX = 90
COLS, ROWS, W, H = 10, 6, 176, 214

if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--data", type=Path, required=True); a.add_argument("--split", required=True); a.add_argument("--out", type=Path, required=True)
    a = a.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    font = ImageFont.load_default(13)
    tiles, keys = [], []
    for name, image, truth in samples(a.data, a.split):
        for k, (p, state) in enumerate(worker_truth(truth)):
            ask = "".join(c for i, c in ASK.items() if i not in state)
            if p.h < MIN_PX or not ask:
                continue
            t = Image.new("RGB", (W, H), "white")
            t.paste(ImageOps.contain(image.crop((int(p.x1), int(p.y1), int(p.x2), int(p.y2))), (98, 196)), (0, 16))
            side = max(p.w * .6, p.h * .24)
            t.paste(image.crop((int(p.cx - side / 2), int(p.y1 - side * .1), int(p.cx + side / 2), int(p.y1 + side * .9))).resize((74, 74)), (100, 16))
            t.paste(ImageOps.contain(image.crop((int(p.x1 - .1 * p.w), int(p.y1 + .3 * p.h), int(p.x2 + .1 * p.w), int(p.y1 + .75 * p.h))), (74, 118)), (100, 94))
            ImageDraw.Draw(t).text((2, 0), f"{len(keys)} {ask}", fill="red", font=font)
            tiles.append(t); keys.append([name, k, ask])
    n = COLS * ROWS
    for s in range(0, len(tiles), n):
        sheet = Image.new("RGB", (COLS * W, ROWS * H), "white")
        for j, t in enumerate(tiles[s:s + n]):
            sheet.paste(t, (j % COLS * W, j // COLS * H))
        sheet.save(a.out / f"{a.split}-{s // n:02d}.jpg", quality=82)
    (a.out / f"{a.split}.json").write_text(json.dumps(keys))
    print(a.split, len(tiles), "workers")
