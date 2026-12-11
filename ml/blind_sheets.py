"""
Contact sheets for a second look at EVERY labelled person of a split, without showing labels or model answers.
Answers are entered as one word per person, letters for helmet, vest, gloves, goggles:
  p present   m missing   u cannot be seen   x cannot be decided (for example a life jacket)
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
from workers import construction

W, H, COLS, ROWS = 375, 390, 5, 4
if __name__ == "__main__":
    split, out = sys.argv[1], Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True); tiles, order = [], []
    for name, im, _, workers in construction(Path("../datasets/construction-ppe"), split):
        for k, (p, _) in enumerate(workers):
            if p.h < 60:
                continue
            box = [max(0, p.x1 - .12 * p.w), max(0, p.y1 - .1 * p.h), min(im.width, p.x2 + .12 * p.w), min(im.height, p.y2 + .1 * p.h)]
            c = im.crop([int(v) for v in box]); d = ImageDraw.Draw(c); lw = max(1, c.width // 200)
            d.rectangle([p.x1 - box[0], p.y1 - box[1], p.x2 - box[0], p.y2 - box[1]], outline="red", width=lw)
            s = min((W - 6) / c.width, (H - 20) / c.height); c = c.resize((max(1, int(c.width * s)), max(1, int(c.height * s))), Image.LANCZOS)
            t = Image.new("RGB", (W, H), "white"); t.paste(c, (3, 17)); ImageDraw.Draw(t).text((4, 3), f"{len(order)}", fill="black"); tiles.append(t); order.append(f"{name}\t{k}")
    for n in range(0, len(tiles), COLS * ROWS):
        sheet = Image.new("RGB", (W * COLS, H * ROWS), "white")
        for i, t in enumerate(tiles[n:n + COLS * ROWS]):
            sheet.paste(t, (W * (i % COLS), H * (i // COLS)))
        sheet.save(out / f"{split}-{n // (COLS * ROWS):02d}.jpg", quality=82)
    (out / f"{split}.txt").write_text("\n".join(order)); print(split, len(order), len(tiles) // (COLS * ROWS) + 1)
