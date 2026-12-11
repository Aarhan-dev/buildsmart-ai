"""
Fit the decision layer on validation pictures: one small logistic model for "missing" and one for "present" per item,
from the second network and the detector together. Thresholds come from predictions on folds the model was not fitted on.

In these pictures most people wear everything, or nothing at all. A model fitted on them as they are says "helmet present"
whenever it cannot see the head well, because that is usually right there, and is then wrong about a bare-headed man in a
vest. So every combination of helmet and vest gets the same say when the evidence is weighed. The score shown with
"present" is the chance of being right if people with and without the item were equally common. The score shown with
"missing" is then scaled to how often it was right in these pictures, where most people do wear the item. Both are the cautious reading.

  python ml/calibrate.py --run runs/checker-2 --datasets ../datasets --version ppe-4 --out ml/candidates/ppe-4
"""
import argparse
import json
import pickle
import shutil
from datetime import date
from pathlib import Path

import numpy as np
from common import ROOT, match
from mixed_cases import pictures
from second_look import export, second_reading, seen
from backend.app.services.vision.checker import ITEMS as CHECKED, Checker
from backend.app.services.vision.detector import CARD_PATH, Detector
from backend.app.services.vision.ppe import belongings, evidence, people

PERSON = {"show": .35, "judge": .50, "overlap": .6, "contain": .85}
MIN_PX = {"helmet": 60, "vest": 60, "gloves": 110, "goggles": 110}
FLOOR = {"missing": .70, "present": .60}  # nothing is called missing or worn below this
TARGET = {"helmet": .95, "vest": .95, "gloves": .90, "goggles": .88}  # share of "missing" answers that must be right


def rows_for(sets):
    """item -> (features, truth, group, kind of person) of every labelled person the detector finds."""
    out = {i: ([], [], [], []) for i in CHECKED}
    for rows in sets:
        for r in rows:
            kept = people(r["boxes"], PERSON); theirs = belongings(r["boxes"], kept)
            for person, state in r["people"]:
                m = match(kept, person)
                if m is None or m.score < PERSON["judge"]:
                    continue
                look = r["looks"][next(k for k, b in enumerate(r["boxes"]) if b is m)]
                for i in CHECKED:
                    if state.get(i) and m.h >= MIN_PX[i]:
                        kind = (state["helmet"], state["vest"]) if i in ("helmet", "vest") and state.get("helmet") and state.get("vest") else (state[i],)
                        for column, value in zip(out[i], (evidence(theirs[next(k for k, b in enumerate(kept) if b is m)], m, i, look[i]), state[i], r["name"], kind)):
                            column.append(value)
    return out


def half_of_vg(det, ck, root: Path, cache: Path):
    f = cache / "vg-calibration.pkl"
    if not f.exists():
        rows = []
        for name, image, who in pictures(root, "calibration"):
            boxes = det.detect(image); persons = [k for k, b in enumerate(boxes) if b.label == "Person" and b.score >= .25 and b.h >= 24]
            rows.append({"name": name, "boxes": boxes, "looks": dict(zip(persons, ck.look(image, [boxes[k] for k in persons]))), "people": who})
        cache.mkdir(parents=True, exist_ok=True); f.write_bytes(pickle.dumps(rows))
    extra = json.loads((ROOT / "ml/labels/vg-gloves-eyewear.json").read_text())["calibration"]  # gloves and eyewear, read from crops
    return [r | {"people": [(p, s | extra.get(r["name"], {}).get(str(k), {})) for k, (p, s) in enumerate(r["people"])]} for r in pickle.loads(f.read_bytes())]


def even(truth, kinds, most=12.):
    """Weights: "missing" and "present" the same total, and inside each every kind of person the same (at most `most` times as much for one)."""
    truth = np.array(truth); w = np.ones(len(truth)); kinds = ["/".join(k) for k in kinds]; k = np.array(kinds)
    for s in ("missing", "present"):
        groups = [k == g for g in set(k[truth == s])]; size = max(g.sum() for g in groups)
        for g in groups:
            w[g] = min(most, size / g.sum())
        w[truth == s] /= w[truth == s].mean()  # leaves the sum at the number of people
        w[truth == s] *= sum(truth != "unseen") / 2 / sum(truth == s)
    return w * len(w) / w.sum()


def fit(X, y, w, l2=1.0, steps=60):
    """Weighted ridge logistic regression (Newton). The bias is not penalised."""
    b, reg = np.zeros(X.shape[1]), np.eye(X.shape[1]) * l2
    reg[0, 0] = 1e-6
    for _ in range(steps):
        p = 1 / (1 + np.exp(-(X @ b).clip(-30, 30)))
        step = np.linalg.solve(X.T @ (X * (w * p * (1 - p))[:, None]) + reg, X.T @ (w * (p - y)) + reg @ b)
        b -= step
        if np.abs(step).max() < 1e-6:
            break
    return b


def held_out(X, y, w, groups, folds=8):
    names = sorted(set(groups)); np.random.default_rng(0).shuffle(names); place = {n: k for k, n in enumerate(names)}
    fold = np.array([place[g] % folds for g in groups]); s = np.empty(len(y))
    for k in range(folds):
        s[fold == k] = 1 / (1 + np.exp(-(X[fold == k] @ fit(X[fold != k], y[fold != k], w[fold != k])).clip(-30, 30)))
    return s


def as_often_as_right(s, y):
    """(slope, shift) that turns balanced scores into the share that was right in the pictures as they are."""
    L = np.log(s.clip(1e-6, 1 - 1e-6) / (1 - s.clip(1e-6, 1 - 1e-6)))
    shift, slope = fit(np.stack([np.ones(len(L)), L], 1), y, np.ones(len(y)), l2=.01)
    return slope, shift


def choose(s, y, w, target, floor):
    """Lowest threshold from which on at least `target` of the answers are right."""
    best = None
    for t in np.arange(.97, floor - .001, -.01):
        hit = s >= t
        if hit.sum() >= 8 and np.average(y[hit], weights=w[hit]) >= target and y[hit].mean() >= target:
            best = t
    return best


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--run", type=Path, required=True); a.add_argument("--datasets", type=Path, required=True)
    a.add_argument("--version", required=True); a.add_argument("--out", type=Path, required=True)
    a = a.parse_args()
    if not (a.run / "checker.onnx").exists():
        export([a.run], a.run)
    det, ck = Detector(), Checker(a.run / "checker.onnx")
    data = rows_for([second_reading(seen(det, ck, a.datasets / "construction-ppe", "val", a.run / "seen"), "val"),
                     seen(det, ck, a.datasets / "vg-eval", "val", a.run / "seen"), half_of_vg(det, ck, a.datasets, a.run / "seen")])
    card = json.loads(CARD_PATH.read_text())
    checks = {}
    for i, (X, truth, g, kinds) in data.items():
        w = even(truth, kinds)
        X, truth = np.array(X, float), np.array(truth)
        miss, pres = (truth == "missing").astype(float), (truth == "present").astype(float)
        sm, sp = held_out(X, miss, w, g), held_out(X, pres, w, g)
        slope, shift = as_often_as_right(sm, miss)
        sm = 1 / (1 + np.exp(-(slope * np.log(sm.clip(1e-9, 1 - 1e-9) / (1 - sm.clip(1e-9, 1 - 1e-9))) + shift)))
        weights = fit(X, miss, w) * slope; weights[0] += shift
        tm, tp = choose(sm, miss, w, TARGET[i], FLOOR["missing"]), choose(sp, pres, w, TARGET[i], FLOOR["present"])
        said_m, said_p = (sm >= (tm or 2)), (sp >= (tp or 2)) & ~(sm >= (tm or 2))
        checks[i] = {"missing": [round(float(v), 4) for v in weights], "present": [round(float(v), 4) for v in fit(X, pres, w)],
                     "missing_threshold": round(float(tm or .97), 2), "present_threshold": round(float(tp or .97), 2), "min_person_px": MIN_PX[i], "alert": bool(tm),
                     "calibration": {"workers": len(truth), "missing": int(miss.sum()), "present": int(pres.sum()), "unseen": int((truth == "unseen").sum()),
                                     "cv_precision": round(float(miss[said_m].mean()), 3) if said_m.any() else None, "cv_recall": round(float(miss[said_m].sum() / miss.sum()), 3),
                                     "cv_present_precision": round(float(pres[said_p].mean()), 3) if said_p.any() else None, "cv_present_recall": round(float(pres[said_p].sum() / pres.sum()), 3),
                                     "cv_uncertain": round(float((~said_m & ~said_p).mean()), 3)}}
        if i in ("helmet", "vest"):  # recall for the two mixed kinds, on pictures the fold was not fitted on
            for kind in (("missing", "present"), ("present", "missing")):
                here = np.array([k == kind for k in kinds]); word = dict(zip(("helmet", "vest"), kind))[i]
                print("   ", f"helmet {kind[0]}, vest {kind[1]}:", here.sum(), "people; said missing", round(said_m[here].mean(), 2), "present", round(said_p[here].mean(), 2), f"(truth {word})")
        print(i, {k: v for k, v in checks[i].items() if "threshold" in k}, checks[i]["calibration"])
    card |= {"version": a.version, "created": str(date.today()), "architecture": "YOLO11n detector + person checker", "person": PERSON, "checks": checks, "boots_threshold": .3}
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "ppe.json").write_text(json.dumps(card, indent=1)); shutil.copy(a.run / "checker.onnx", a.out / "checker.onnx")
