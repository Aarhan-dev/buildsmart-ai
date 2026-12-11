"""
Old and new model on the same held-out TEST pictures, the same people and the same reviewed truth.

Every "missing" answer counts against precision unless the item is really missing, also when the body part simply
cannot be seen. People the detector does not find count against recall.

  python ml/compare.py --new ml/candidates/ppe-4 --old runs/ppe-1 --datasets ../datasets --out ml/reports/ppe-4.json
"""
import argparse
import json
import time
from collections import Counter
from pathlib import Path

import numpy as np
import previous_rule
from common import match, prf
from evaluate import conditions
from second_look import second_reading, seen
from backend.app.services.vision.checker import ITEMS, Checker
from backend.app.services.vision.detector import Detector
from backend.app.services.vision.ppe import assess, people

TRUTH, SAID = ("present", "missing", "unseen"), ("present", "missing", "uncertain")


def new_rule(r, card):
    persons = people(r["boxes"], card["person"])
    return assess(r["boxes"], persons, [r["looks"][next(k for k, b in enumerate(r["boxes"]) if b is p)] for p in persons], r["size"], card)


def old_rule(r, card):
    return previous_rule.assess(r["boxes"], r["size"], card)


def wilson(k, n):
    if not n:
        return None
    z, p = 1.96, k / n
    c, h = (p + z * z / (2 * n)) / (1 + z * z / n), z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** .5) / (1 + z * z / n)
    return [round(c - h, 3), round(c + h, 3)]


def measure(rows, rule, card, items, examples=None):
    table, extra, pictures = {i: Counter() for i in items}, Counter(), Counter()
    for r in rows:
        workers = rule(r, card); taken = []
        for person, state in r["people"]:
            m = match([w.box for w in workers], person); w = next((w for w in workers if w.box is m), None)
            taken.append(m)
            for i in items:
                if state.get(i):
                    said = w.ppe[i]["state"] if w else "not found"
                    table[i][state[i], said] += 1
                    if examples is not None and (said == "missing") != (state[i] == "missing"):
                        examples.append({"picture": r["name"], "item": i, "truth": state[i], "said": said, "score": w.ppe[i]["score"] if w else None,
                                         "box": [round(v) for v in (person.x1, person.y1, person.x2, person.y2)]})
        for w in workers:  # people nobody labelled: the answer cannot be checked against the labels
            if not any(w.box is t for t in taken):
                extra["people"] += 1; extra["alerts"] += sum(w.ppe[i]["state"] == "missing" for i in items)
    out = {"not labelled": dict(extra)}
    for i in items:
        t = table[i]; tp = t["missing", "missing"]; fp = t["present", "missing"] + t["unseen", "missing"]
        real = sum(v for (truth, _), v in t.items() if truth == "missing"); ok = t["present", "present"]
        said_ok = sum(v for (_, said), v in t.items() if said == "present"); worn = sum(v for (truth, _), v in t.items() if truth == "present")
        out[i] = {"missing": {**prf(tp, fp, real - tp), "tp": tp, "fp": fp, "fn": real - tp, "precision_95": wilson(tp, tp + fp), "recall_95": wilson(tp, real)},
                  "present": prf(ok, said_ok - ok, worn - ok),
                  "confusion": {k: {s: t[k, s] for s in (*SAID, "not found")} for k in TRUTH},
                  "uncertain_share": round(sum(v for (_, s), v in t.items() if s == "uncertain") / max(1, sum(t.values())), 3)}
    return out


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--new", type=Path, required=True); a.add_argument("--old", type=Path, required=True); a.add_argument("--datasets", type=Path, required=True)
    a.add_argument("--out", type=Path, required=True); a.add_argument("--split", default="test"); a.add_argument("--quick", action="store_true")
    a = a.parse_args()
    det, ck = Detector(), Checker(a.new / "checker.onnx")
    cards = {"old": (old_rule, json.loads((a.old / "ppe.json").read_text())), "new": (new_rule, json.loads((a.new / "ppe.json").read_text()))}
    report = {"old": cards["old"][1]["version"], "new": cards["new"][1]["version"], "split": a.split, "sets": {}}
    base = seen(det, ck, a.datasets / "construction-ppe", a.split, a.new / "seen")
    for d, items, rows in (("construction-ppe, second reading", ITEMS, second_reading(base, a.split)), ("construction-ppe, first labels", ITEMS, base),
                           ("vg-eval", ("helmet", "vest"), seen(det, ck, a.datasets / "vg-eval", a.split, a.new / "seen"))):
        print("==", d); entry = report["sets"][d] = {"pictures": len(rows), "people": sum(len(r["people"]) for r in rows)}
        for k, (rule, card) in cards.items():
            examples = [] if k == "new" else None
            entry[k] = measure(rows, rule, card, items, examples)
            if examples:
                entry["errors"] = examples
            for i in items:
                m, c = entry[k][i]["missing"], entry[k][i]
                print(f"{d[:8]:8s} {k} {i:8s} missing P={m['precision']} {m['precision_95']} R={m['recall']} F1={m['f1']} tp/fp/fn={m['tp']}/{m['fp']}/{m['fn']} | present P={c['present']['precision']} R={c['present']['recall']} | uncertain {c['uncertain_share']}")
            print("        ", entry[k]["not labelled"])
    if not a.quick:
        report["conditions"] = {}
        for n, (name, change) in enumerate(conditions().items()):
            if name == "normal":
                continue
            rows = second_reading(seen(det, ck, a.datasets / "construction-ppe", a.split, a.new / "seen", change, f"-c{n}"), a.split)
            report["conditions"][name] = {k: {i: {x: v for x, v in measure(rows, rule, card, ITEMS)[i]["missing"].items() if x in ("precision", "recall", "f1", "tp", "fp", "fn")} for i in ITEMS} for k, (rule, card) in cards.items()}
            print(name, {k: {i: (v["precision"], v["recall"]) for i, v in t.items()} for k, t in report["conditions"][name].items()})
        from PIL import Image
        from backend.app.services.vision.detector import Box
        im = Image.new("RGB", (1280, 720), (90, 110, 120)); times = {}
        for n in (0, 1, 4, 8):
            t = []
            for _ in range(15):
                s = time.perf_counter(); det.detect(im); ck.look(im, [Box("Person", .9, 100, 50, 400, 700)] * n); t.append((time.perf_counter() - s) * 1000)
            times[f"{n} people"] = round(float(np.median(t)), 1)
        report["latency_ms_cpu"] = times; print(times)
    a.out.parent.mkdir(parents=True, exist_ok=True); a.out.write_text(json.dumps(report, indent=1))
