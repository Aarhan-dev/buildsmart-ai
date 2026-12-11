"""
Train the second stage: a small network that looks at an enlarged crop of one person and answers, for each item,
present / missing / cannot be seen. Vest and gloves are judged from the whole person, helmet and goggles from an
enlarged view of the head. It starts from the detector's own backbone.

  python ml/train_checker.py --datasets ../datasets --out ../runs-checker --epochs 50
  python ml/train_checker.py --datasets ../datasets --out runs/checker-6 --start runs/checker-5/best.pt --epochs 24   (fine-tune)
"""
import argparse
import io
import json
import random
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image, ImageEnhance, ImageFilter
from torch import nn
from workers import CHECKED, construction, edition_2026, training
from backend.app.services.vision.checker import head_region
from backend.app.services.vision.detector import Box

STATES = ["present", "missing", "unseen"]
SIZE = 256


class Checker(nn.Module):
    def __init__(self, weights: str):
        super().__init__()
        from ultralytics import YOLO
        self.stem = YOLO(weights).model.model[:11]  # backbone up to the attention block
        for m in self.stem.parameters():
            m.requires_grad = True
        with torch.no_grad():
            mid, deep = self.backbone(torch.zeros(1, 3, SIZE, SIZE))
        width = 128
        self.mid, self.deep = nn.Conv2d(mid.shape[1], width, 1), nn.Conv2d(deep.shape[1], width, 1)
        self.mix = nn.Sequential(nn.BatchNorm2d(width), nn.SiLU(), nn.Conv2d(width, width, 3, padding=1, bias=False), nn.BatchNorm2d(width), nn.SiLU())
        self.place = nn.Parameter(torch.zeros(1, width, SIZE // 16, SIZE // 16))
        self.look = nn.Conv2d(width, len(CHECKED), 1)  # where to look for each item
        self.drop = nn.Dropout(.3)
        self.heads = nn.ModuleList(nn.Linear(width, len(STATES)) for _ in CHECKED)

    def backbone(self, x):
        mid = None
        for i, layer in enumerate(self.stem):
            x = layer(x)
            if i == 6:
                mid = x
        return mid, x

    def forward(self, x):
        mid, deep = self.backbone(x)
        f = self.mix(self.mid(mid) + F.interpolate(self.deep(deep), scale_factor=2.0, mode="nearest") + self.place)
        where = self.look(f).flatten(2).softmax(-1)
        pooled = where @ f.flatten(2).transpose(1, 2)
        return torch.stack([h(self.drop(pooled[:, i])) for i, h in enumerate(self.heads)], 1)  # [n, items, states]


def letterbox(im: Image.Image) -> Image.Image:
    s = SIZE / max(im.size)
    im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.BILINEAR)
    out = Image.new("RGB", (SIZE, SIZE), (114, 114, 114))
    out.paste(im, ((SIZE - im.width) // 2, (SIZE - im.height) // 2))
    return out


def tensor(im):
    return torch.from_numpy(np.asarray(im, np.float32).transpose(2, 0, 1) / 255)


def head_of(person, mine, state):
    """Head and some air above it, from the labelled helmet or bare head. None when there is not exactly one or it is tiny."""
    if len(mine["helmet"]) != 1:
        return None
    x1, y1, x2, y2 = mine["helmet"][0]; w, h = x2 - x1, y2 - y1
    if state not in ("present", "missing") or w < 14 or h < 10 or w > .95 * (person[2] - person[0]) or y1 > person[1] + .3 * (person[3] - person[1]):
        return None
    chin = y2 + (.75 * h if state == "present" else .02 * h)  # a helmet is labelled without the face below it
    tall = 1.35 * w
    return [x1 - .12 * w, min(y1 - .05 * h, chin - tall), x2 + .12 * w, chin]


class Workers(torch.utils.data.Dataset):
    """Keeps a generous cut-out of each person, so that framing can be varied while training."""

    def __init__(self, source, train: bool):
        self.train, self.items = train, []
        for tag, image, truth, people in source:
            for p, state in people:
                if p.h < 40 or not state:
                    continue
                m = .25
                box = [max(0, p.x1 - m * p.w), max(0, p.y1 - m * p.h), min(image.width, p.x2 + m * p.w), min(image.height, p.y2 + m * p.h)]
                cut = image.crop([int(v) for v in box])
                s = min(1, 420 / max(cut.size))
                cut = cut.resize((max(1, int(cut.width * s)), max(1, int(cut.height * s))), Image.BILINEAR)
                buf = io.BytesIO(); cut.save(buf, "JPEG", quality=90)
                rel = lambda b: [(b.x1 - int(box[0])) * s, (b.y1 - int(box[1])) * s, (b.x2 - int(box[0])) * s, (b.y2 - int(box[1])) * s]  # noqa: E731
                mine = {i: [] for i in CHECKED}
                for b in truth:
                    for i, names in {"helmet": ("helmet", "no_helmet"), "vest": ("vest", "none"), "gloves": ("gloves", "no_gloves"), "goggles": ("goggles", "no_goggle")}.items():
                        if b.label in names and p.x1 <= b.cx <= p.x2 and p.y1 - .1 * p.h <= b.cy <= p.y2:
                            mine[i].append(rel(b))
                self.items.append((buf.getvalue(), rel(p), state, mine, tag))

    def __len__(self):
        return len(self.items)

    def cut_out(self, k):
        raw, person, state, mine, _ = self.items[k]
        return Image.open(io.BytesIO(raw)).convert("RGB"), person, state, mine, head_of(person, mine, state.get("helmet"))

    def stranger(self, head: bool, size):
        """Somebody else's head, or body below the chin, whatever they wear."""
        for _ in range(6):
            im, p, _, _, h = self.cut_out(random.randrange(len(self.items)))
            box = h if h and head else [p[0], h[3], p[2], p[3]] if h else None
            if box and box[2] - box[0] > 8 and box[3] - box[1] > 8:
                return im.crop([int(v) for v in box]).resize(size, Image.BILINEAR)
        return Image.new("RGB", size, tuple(random.randrange(256) for _ in range(3)))

    def head_view(self, k):
        """
        Helmet and goggles are judged from the head alone. While training, whatever is below the chin is cut away or belongs
        to a random other person, so a vest can never hint at a helmet: nearly everyone in the pictures wears both or neither.
        """
        im, (x1, y1, x2, y2), state, _, head = self.cut_out(k)
        label = {i: state.get(i) for i in ("helmet", "goggles")}
        l, t, r, b = head_region(x1, y1, x2, y2)
        if self.train:
            if not head:
                return im, {}
            chin, tall, w = head[3], head[3] - head[1], x2 - x1
            if random.random() < .07 and y2 - chin > 1.2 * tall:  # the head is outside the picture: the view starts below the chin
                top = chin + tall * random.uniform(.15, .5)
                return im.crop((int(max(0, l)), int(top), int(min(im.width, r)), int(min(im.height, top + (b - t))))), {i: "unseen" for i in label}
            if random.random() < .5:
                b = chin + tall * random.uniform(-.04, .2)
            else:
                b = max(chin + .15 * tall, t + (b - t) * random.uniform(.8, 1.3)); size = (max(8, int(r - l)), max(8, int(b - chin)))
                im.paste(self.stranger(False, size), (int(l), int(chin)))
            l += w * random.uniform(-.1, .22); r += w * random.uniform(-.22, .1); t += tall * random.uniform(-.15, .12)
            l, r, t = min(l, head[0]), max(r, head[2]), min(t, head[1] + .1 * tall)
        return im.crop((int(max(0, l)), int(max(0, t)), int(min(im.width, r)), int(min(im.height, b)))), label

    def body_view(self, k):
        """Vest and gloves, from the whole person. Often with a covered or exchanged head, for the same reason."""
        im, (x1, y1, x2, y2), state, mine, head = self.cut_out(k)
        w, h = x2 - x1, y2 - y1
        label = {i: state.get(i) for i in ("vest", "gloves")}
        pad = .08
        if self.train:
            if head and random.random() < .5:
                size = (int(head[2] - head[0]), int(head[3] - head[1]))
                im.paste(self.stranger(True, size), (int(head[0]), int(head[1])))
            # Cut off at the waist, chest or shoulders, as a webcam or a doorway does. What is outside can no longer be judged.
            if random.random() < .3:
                y2 = y1 + h * random.uniform(.28, .75)
                if label["gloves"] not in (None, "unseen"):
                    seen = [max(0, min(y2, b[3]) - max(y1, b[1])) / max(1, b[3] - b[1]) for b in mine["gloves"]]
                    best = max(seen, default=None)
                    label["gloves"] = None if best is None else label["gloves"] if best > .6 else "unseen" if best < .1 else None
                if label["vest"] not in (None, "unseen") and (y2 - y1) / h <= .45:
                    label["vest"] = None
                h = y2 - y1
            x1 += w * random.uniform(-.08, .08); x2 += w * random.uniform(-.08, .08)
            y1 += h * random.uniform(-.06, .05); y2 += h * random.uniform(-.06, .06)
            pad = random.uniform(.02, .14)
        return im.crop((int(max(0, x1 - pad * w)), int(max(0, y1 - pad * h)), int(min(im.width, x2 + pad * w)), int(min(im.height, y2 + pad * h)))), label

    def spoil(self, im):
        r = random.random
        if r() < .5:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        if r() < .35:  # far away or a poor camera
            f = random.uniform(.15, .6)
            im = im.resize((max(8, int(im.width * f)), max(8, int(im.height * f))), Image.BILINEAR)
            if r() < .5:
                b = io.BytesIO(); im.save(b, "JPEG", quality=random.randint(25, 70)); im = Image.open(b).convert("RGB")
        for cls, lo, hi in ((ImageEnhance.Brightness, .45, 1.6), (ImageEnhance.Contrast, .6, 1.4), (ImageEnhance.Color, .4, 1.6)):
            if r() < .5:
                im = cls(im).enhance(random.uniform(lo, hi))
        if r() < .2:
            im = im.filter(ImageFilter.GaussianBlur(random.uniform(.5, 2)))
        if r() < .3:
            im = im.rotate(random.uniform(-12, 12), Image.BILINEAR, fillcolor=(114, 114, 114))
        return im

    def __getitem__(self, k):
        xs, ys = [], []
        for im, label in (self.body_view(k), self.head_view(k)):
            x = tensor(letterbox(self.spoil(im) if self.train else im))
            if self.train and random.random() < .3:
                x = (x + torch.randn_like(x) * random.uniform(.01, .07)).clamp(0, 1)
            xs.append(x); ys.append(torch.tensor([STATES.index(label[i]) if label.get(i) else -1 for i in CHECKED]))
        return torch.stack(xs), torch.stack(ys)


def scores(model, loader, device):
    model.eval()
    with torch.no_grad():
        pairs = [(model(x.flatten(0, 1).to(device)).float().softmax(-1).cpu().numpy(), y.flatten(0, 1).numpy()) for x, y in loader]
    return np.concatenate([p for p, _ in pairs]), np.concatenate([y for _, y in pairs])


def average_precision(s, y):
    o = np.argsort(-s); t = np.cumsum(y[o])
    return float((t / np.arange(1, len(o) + 1))[y[o] == 1].mean()) if y.any() else 0.0


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--datasets", type=Path, required=True); a.add_argument("--out", type=Path, required=True)
    a.add_argument("--weights", default="backend/app/models/weights/best.pt")
    a.add_argument("--start", type=Path, help="continue from an earlier checker"); a.add_argument("--rate", type=float, default=1.0)
    a.add_argument("--epochs", type=int, default=50); a.add_argument("--batch", type=int, default=32); a.add_argument("--seed", type=int, default=0)
    a = a.parse_args()
    random.seed(a.seed); np.random.seed(a.seed); torch.manual_seed(a.seed)
    a.out.mkdir(parents=True, exist_ok=True)
    device = "mps" if torch.backends.mps.is_available() else "cpu"

    train = Workers(training(a.datasets), True)
    val = Workers((("cp", im, t, w) for _, im, t, w in construction(a.datasets / "construction-ppe", "val")), False)
    val_new = Workers((("new", im, t, w) for _, im, t, w in edition_2026(a.datasets / "construction-ppe-2026", "val")), False)
    n = np.zeros((len(CHECKED), 3))
    for _, _, st, _, _ in train.items:
        for j, i in enumerate(CHECKED):
            if st.get(i):
                n[j, STATES.index(st[i])] += 1
    print("training workers", len(train), {i: dict(zip(STATES, n[j].astype(int).tolist())) for j, i in enumerate(CHECKED)}, flush=True)
    weight = torch.tensor((n.sum(1, keepdims=True) / np.maximum(n, 25)) ** .5, dtype=torch.float32)
    weight = (weight / weight.mean(1, keepdim=True)).to(device)

    model = Checker(a.weights)
    if a.start:
        model.load_state_dict(torch.load(a.start, map_location="cpu"))
    model = model.to(device)
    slow, fast = [p for p in model.stem.parameters()], [p for k, p in model.named_parameters() if not k.startswith("stem")]
    opt = torch.optim.AdamW([{"params": slow, "lr": 3e-4 * a.rate}, {"params": fast, "lr": 1.5e-3 * a.rate}], weight_decay=.03)
    args = dict(batch_size=a.batch, num_workers=3, persistent_workers=True)
    load = torch.utils.data.DataLoader(train, shuffle=True, drop_last=True, **args)
    checks = {"val": torch.utils.data.DataLoader(val, batch_size=32), "val_2026": torch.utils.data.DataLoader(val_new, batch_size=32)}
    plan = torch.optim.lr_scheduler.OneCycleLR(opt, [3e-4 * a.rate, 1.5e-3 * a.rate], total_steps=a.epochs * len(load), pct_start=.1)
    ema = torch.optim.swa_utils.AveragedModel(model, multi_avg_fn=torch.optim.swa_utils.get_ema_multi_avg_fn(.998), use_buffers=True)
    best, log, start = -1, [], time.time()
    for epoch in range(a.epochs):
        model.train(); total = 0
        for x, y in load:
            x, y = x.flatten(0, 1).to(device), y.flatten(0, 1).to(device)
            out = model(x)
            loss = sum(F.cross_entropy(out[:, j], y[:, j], weight=weight[j], ignore_index=-1, label_smoothing=.05)
                       for j in range(len(CHECKED)) if (y[:, j] >= 0).any())
            opt.zero_grad(); loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 5); opt.step(); plan.step(); ema.update_parameters(model)
            total += loss.item()
        # How well "missing" is ranked above everything else, unseen included: that is what decides false alarms.
        ap = {}
        for k, part in checks.items():
            p, y = scores(ema.module, part, device)
            ap[k] = {i: round(average_precision(p[y[:, j] >= 0, j, 1], (y[y[:, j] >= 0, j] == 1).astype(int)), 3) for j, i in enumerate(CHECKED)}
        mean = float(np.mean([v for k in ap for v in ap[k].values()]))
        log.append({"epoch": epoch + 1, "loss": round(total / len(load), 3), "ap_missing": ap, "mean": round(mean, 4)})
        print(json.dumps(log[-1]), round(time.time() - start), "s", flush=True)
        if mean > best:
            best = mean; torch.save(ema.module.state_dict(), a.out / "best.pt")
        (a.out / "log.json").write_text(json.dumps(log, indent=1))
