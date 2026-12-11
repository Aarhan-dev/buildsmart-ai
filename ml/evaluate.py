"""
Evaluate a model on the held-out TEST split (never used for training or calibration).

  python ml/evaluate.py --model ml/candidates/ppe-2 --data ../datasets/construction-ppe --out ml/reports/ppe-2.json

Reports box-level metrics per class, worker-level "missing PPE" metrics, the previous
application's rule on the same detections, simulated adverse conditions and CPU latency.
"""
import argparse
import io
import json
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
from common import CLASSES, match, prf, samples, worker_truth
from backend.app.services.vision.detector import Detector, iou
from backend.app.services.vision.ppe import ITEMS, region_score
from previous_rule import assess, people

BOX_THRESHOLD = 0.30


def conditions():
    rng = np.random.default_rng(0)

    def noise(im, sigma):
        a = np.asarray(im, float)
        return Image.fromarray((a + rng.normal(0, sigma, a.shape)).clip(0, 255).astype("uint8"))

    def rain(im):
        streaks = Image.fromarray((rng.random((im.height, im.width)) > .985).astype("uint8") * 255)
        k = np.zeros((5, 5)); k[np.arange(5), [1, 1, 2, 3, 3]] = 1
        for _ in range(2):
            streaks = streaks.filter(ImageFilter.Kernel((5, 5), k.flatten().tolist(), scale=2))
        return Image.composite(Image.new("RGB", im.size, (205, 210, 215)), ImageEnhance.Contrast(im).enhance(.75),
                               streaks.point(lambda v: int(v * .6)))

    def low_res(im):
        f = 240 / max(im.size)
        small = im.resize((max(1, int(im.width * f)), max(1, int(im.height * f))), Image.BILINEAR)
        buf = io.BytesIO(); small.save(buf, "JPEG", quality=35)
        return Image.open(buf).convert("RGB").resize(im.size, Image.BILINEAR)

    def distance(im):  # same scene filling a quarter of the frame
        c = Image.new("RGB", im.size, (120, 120, 115))
        s = im.resize((im.width // 2, im.height // 2), Image.BILINEAR)
        return c, s

    return {
        "normal": lambda im: im,
        "night (dark + sensor noise)": lambda im: noise(ImageEnhance.Brightness(im).enhance(.22), 9),
        "dust / haze": lambda im: Image.blend(im, Image.new("RGB", im.size, (196, 184, 164)), .5),
        "rain": rain,
        "motion blur": lambda im: im.filter(ImageFilter.Kernel((5, 5), [0]*10 + [1]*5 + [0]*10)).filter(ImageFilter.Kernel((5, 5), [0]*10 + [1]*5 + [0]*10)),
        "low-resolution CCTV (240p, JPEG 35)": low_res,
        "over-exposed": lambda im: ImageEnhance.Brightness(im).enhance(1.9),
    }


def worker_metrics(det, data, transform):
    new, old = defaultdict(lambda: [0, 0, 0, 0]), defaultdict(lambda: [0, 0, 0, 0])  # tp fp fn tn
    for _, image, truth in samples(data, "test"):
        boxes = det.detect(transform(image))
        workers = assess(boxes, image.size, det.card)
        found = [w.box for w in workers]
        for person, state in worker_truth(truth):
            m = match(found, person)
            w = next((w for w in workers if m is w.box), None)
            for item, s in state.items():
                flagged = bool(w and w.ppe[item]["state"] == "missing")
                neg, region = ITEMS[item][1], ITEMS[item][2]
                # rule used by the previous version: negative class alone, fixed thresholds
                flagged_old = bool(m and region_score(boxes, neg, m, region) >= (.20 if neg == "none" else .38))
                for table, hit in ((new, flagged), (old, flagged_old)):
                    table[item][(0 if hit else 2) if s == "missing" else (1 if hit else 3)] += 1
    def report(t):
        return {i: {**prf(t[i][0], t[i][1], t[i][2]), "tp": t[i][0], "fp": t[i][1], "fn": t[i][2], "tn": t[i][3],
                    "false_positive_rate": round(t[i][1] / max(1, t[i][1] + t[i][3]), 3),
                    "false_negative_rate": round(t[i][2] / max(1, t[i][0] + t[i][2]), 3)} for i in ITEMS}
    return report(new), report(old)


def box_metrics(det, data):
    per = {c: ([], 0) for c in CLASSES}
    hits, total = defaultdict(list), defaultdict(int)
    for _, image, truth in samples(data, "test"):
        boxes = det.detect(image)
        for c in CLASSES:
            gt = [t for t in truth if t.label == c]; total[c] += len(gt); used = set()
            for b in [b for b in boxes if b.label == c]:
                j = max(range(len(gt)), key=lambda k: iou(b, gt[k]) if k not in used else -1, default=None)
                ok = j is not None and j not in used and iou(b, gt[j]) >= .5
                if ok: used.add(j)
                hits[c].append((b.score, ok))
    out = {}
    for c in CLASSES:
        h = sorted(hits[c], reverse=True); tp = np.cumsum([x[1] for x in h]); n = np.arange(1, len(h) + 1)
        rec, pre = tp / max(1, total[c]), tp / n
        ap = sum((pre[rec >= r].max() if (rec >= r).any() else 0) for r in np.linspace(0, 1, 101)) / 101 if len(h) else 0
        t, f = sum(x[1] for x in h if x[0] >= BOX_THRESHOLD), sum(not x[1] for x in h if x[0] >= BOX_THRESHOLD)
        out[c] = {**prf(t, f, total[c] - t), "ap50": round(float(ap), 3), "labelled": total[c]}
    out["mAP50"] = round(float(np.mean([out[c]["ap50"] for c in CLASSES])), 3)
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--model", type=Path, required=True); p.add_argument("--data", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    det = Detector(a.model / "ppe.onnx", a.model / "ppe.json")
    report = {"version": det.card["version"], "split": f"{a.data.name}/test ({len(list((a.data / 'images/test').iterdir()))} images)", "box_threshold": BOX_THRESHOLD,
              "boxes": box_metrics(det, a.data), "workers": {}}
    for name, fn in conditions().items():
        new, old = worker_metrics(det, a.data, fn)
        report["workers"][name] = new
        if name == "normal":
            report["previous_rule_same_model"] = old
    image = next(samples(a.data, "test"))[1].resize((1280, 720)); det.detect(image)
    times = []
    for _ in range(40):
        t = time.perf_counter(); det.detect(image); times.append((time.perf_counter() - t) * 1000)
    report["latency_ms_cpu"] = {"median": round(float(np.median(times)), 1), "p95": round(float(np.percentile(times, 95)), 1)}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(report, indent=1))
    print("mAP50", report["boxes"]["mAP50"], "latency", report["latency_ms_cpu"])
    for i in ITEMS:
        n, o = report["workers"]["normal"][i], report["previous_rule_same_model"][i]
        print(f"{i:8s} new P={n['precision']} R={n['recall']} FPR={n['false_positive_rate']} tp/fp/fn={n['tp']}/{n['fp']}/{n['fn']} | old rule P={o['precision']} R={o['recall']} FPR={o['false_positive_rate']}")
    for name, w in report["workers"].items():
        print(f"{name:38s}", {i: (w[i]['precision'], w[i]['recall']) for i in ("helmet", "vest")})
