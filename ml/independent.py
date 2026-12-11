"""
Compare checkers on real pictures that no model was trained or calibrated on.

  vg-ppe test half      about 600 site photos with several people; helmet and vest from the set's own labels,
                        gloves and protective eyewear of 240 people from labels/vg-gloves-eyewear.json
  construction-ppe      the 53 test pictures that do not repeat a training scene (second reading)
  construction-ppe-2026 validation part: computer-generated, so reported on its own and never used for the decision

  python ml/independent.py --datasets ../datasets --cards ml/candidates/ppe-5 ml/candidates/ppe-6 --cache runs/independent --out ml/reports/independent.json
"""
import argparse
import json
import pickle
from collections import Counter
from pathlib import Path

from common import ROOT, match
from compare import measure, new_rule
from mixed_cases import mixed, pictures
from second_look import second_reading
from workers import construction, edition_2026
from backend.app.services.vision.checker import ITEMS, Checker
from backend.app.services.vision.detector import Detector, iou
from backend.app.services.vision.ppe import people as kept

REPEATS = set(json.loads((ROOT / "ml/labels/construction-ppe-test-repeats.json").read_text())["same_session"])
HANDS_EYES = json.loads((ROOT / "ml/labels/vg-gloves-eyewear.json").read_text())["labels"]


def vg(root):
    for name, image, who in pictures(root, "test"):
        yield name, image, [(p, s | HANDS_EYES.get(name, {}).get(str(k), {})) for k, (p, s) in enumerate(who)]


SETS = {"site photos (vg-ppe test half)": vg,
        "construction-ppe without repeats": lambda root: ((n, im, w) for n, im, _, w in construction(root / "construction-ppe", "test") if n not in REPEATS),
        "generated (2026 edition, val)": lambda root: ((n, im, w) for n, im, _, w in edition_2026(root / "construction-ppe-2026", "val"))}


def several_people(rows, rule, card):
    """Counting, and whether each answer lands on the right person, in pictures with two or more labelled people."""
    t = Counter()
    for r in rows:
        if len(r["people"]) < 2:
            continue
        workers = rule(r, card); t["pictures"] += 1; t["people"] += len(r["people"])
        owner = {id(m): k for k, (p, _) in enumerate(r["people"]) for m in [match([w.box for w in workers], p)] if m is not None}
        t["found"] += len({k for k in owner.values()})
        t["double"] += sum(any(iou(a.box, b.box) > .6 for b in workers[:n]) for n, a in enumerate(workers))
        t["count error"] += abs(len(workers) - len(r["people"]))
        for i in ITEMS:
            states = {s.get(i) for _, s in r["people"]}
            if not {"present", "missing"} <= states:
                continue  # only pictures where people differ can show a mix-up
            for w in workers:
                truth = r["people"][owner[id(w.box)]][1].get(i) if id(w.box) in owner else None
                if truth in ("present", "missing"):
                    said = w.ppe[i]["state"]
                    t[f"{i} right"] += said == truth; t[f"{i} wrong"] += said not in (truth, "uncertain"); t[f"{i} uncertain"] += said == "uncertain"
    return dict(t)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--datasets", type=Path, required=True); a.add_argument("--cards", type=Path, nargs="+", required=True)
    a.add_argument("--cache", type=Path, required=True); a.add_argument("--out", type=Path, required=True)
    a = a.parse_args()
    a.cache.mkdir(parents=True, exist_ok=True); det, report = Detector(), {}
    for title, load in SETS.items():
        tag = title.split()[0] + title.split()[-1].strip(")"); f = a.cache / f"{tag}-boxes.pkl"
        if f.exists():
            base = pickle.loads(f.read_bytes())
        else:
            base = [{"name": n, "size": im.size, "boxes": det.detect(im), "people": w} for n, im, w in load(a.datasets)]
            f.write_bytes(pickle.dumps(base))
        for c in a.cards:
            card = json.loads((c / "ppe.json").read_text()); looks = a.cache / f"{tag}-{c.name}.pkl"
            if not looks.exists():
                ck, out = Checker(c / "checker.onnx"), []
                for (_, im, _), r in zip(load(a.datasets), base):
                    k = [k for k, b in enumerate(r["boxes"]) if b.label == "Person" and b.score >= .25 and b.h >= 24]
                    out.append(dict(zip(k, ck.look(im, [r["boxes"][j] for j in k]))))
                looks.write_bytes(pickle.dumps(out))
            rows = [r | {"looks": x} for r, x in zip(base, pickle.loads(looks.read_bytes()))]
            if title.startswith("construction-ppe"):
                rows = second_reading(rows, "test")
            m = measure(rows, new_rule, card, ITEMS); s = several_people(rows, new_rule, card); both = Counter()
            for r in rows:
                said = new_rule(r, card)
                for p, st in r["people"]:
                    if mixed(st):
                        i = "helmet" if st["vest"] == "present" else "vest"; b = match([w.box for w in said], p)
                        both[f"no {i}", next((w.ppe[i]["state"] for w in said if w.box is b), "not found")] += 1
            report.setdefault(title, {"pictures": len(rows), "people": sum(len(r["people"]) for r in rows)})[card["version"]] = m | {"several people": s, "one item only": {" / ".join(k): v for k, v in both.items()}}
            print(f"\n== {title} | {card['version']} | {len(rows)} pictures")
            for i in ITEMS:
                x, p = m[i]["missing"], m[i]["present"]
                print(f"  {i:8s} missing P {x['precision']} {x['precision_95']} R {x['recall']} {x['recall_95']} F1 {x['f1']} ({x['tp']}/{x['fp']}/{x['fn']}) | present P {p['precision']} R {p['recall']} | uncertain {m[i]['uncertain_share']} | worn called missing {m[i]['confusion']['present']['missing']}")
            print("  several people", s, "\n  only one worn", dict(both))
    a.out.write_text(json.dumps(report, indent=1))
