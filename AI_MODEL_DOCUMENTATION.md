# AI model

The detector suggests possible safety violations. A person confirms or rejects each one. It is not
100% accurate, and this page shows where it fails.

## What it can report

| Finding | Status | Method |
|---|---|---|
| Missing helmet | Works | Model |
| Missing high-visibility vest | Works | Model |
| Missing gloves | Works, more false alarms | Model, workers at least 120 px tall |
| Missing eye protection | Works, most false alarms | Model, workers at least 120 px tall |
| Missing safety boots | **Never raises an alert** | Too few training examples (see below) |
| Person in a restricted zone | Works | Detected person standing inside a drawn area |
| Harness, guardrail, fall risk, fire, smoke, machinery, vehicles | **Not detected** | No model. People can record these by hand |

## How a finding is made

1. **Detection.** YOLO11n (640 px, ONNX Runtime, CPU) finds people, equipment and, weakly, missing equipment.
2. **Decision per worker.** A small calibrated rule for each item weighs the evidence for and against:
   equipment seen on the body, "missing" boxes, worker size, and whether the head is out of the picture. The answer is *present*, *missing* or
   *uncertain*. Uncertain is never reported as a violation.
3. **Light.** Dark frames are brightened first. Below a brightness of 38 out of 255 the app says the
   picture is too dark and reports no missing equipment.
4. **Over time.** In video and live view each worker is followed. A finding needs several frames (3 by default)
   and at least 70% agreement among recent frames.
5. **Duplicates.** The same worker and category extends the existing record instead of creating a new one.
6. **Review.** Every finding starts as "needs review". Only confirmed ones count as violations.

Code: `backend/app/services/vision/`. Thresholds and calibration: `backend/app/models/weights/ppe.json`.

## Data

Ultralytics *Construction-PPE*: 1,132 training, 143 validation and 141 test images, 11 classes.
The test images were not used to train any fine-tuned candidate or to choose any threshold. How the original
checkpoint was trained is not recorded in this repository, so whether it had seen them cannot be proven.

The dataset and the Ultralytics training library carry the AGPL-3.0 licence. Get legal advice, or an
Ultralytics commercial licence, before selling the product as closed source.

## Results on the 141 test images

"Precision" is how many alerts were right. "Recall" is how many real cases were found.
"False alarms" is the share of correctly equipped workers who were flagged.

| Missing item | Precision | Recall | F1 | False alarms | Right / wrong / missed |
|---|---|---|---|---|---|
| Helmet | 0.93 | 0.93 | 0.93 | 1.8% | 38 / 3 / 3 |
| Vest | 0.93 | 0.80 | 0.86 | 1.8% | 41 / 3 / 10 |
| Gloves | 0.74 | 0.86 | 0.80 | 12.6% | 31 / 11 / 5 |
| Eye protection | 0.76 | 0.94 | 0.84 | 19.2% | 31 / 10 / 2 |
| Boots | – | 0 | – | 0% | 0 / 0 / 9 |

These are small samples: one image more or less moves a figure by two or three points.

The rule used before this version, on the same detector and images, found 17% of missing helmets,
6% of missing gloves and 6% of missing eye protection. The gain comes from the decision step, not from a new network.

Detector alone: mAP50 0.531, mAP50-95 0.264. AP50 by class: helmet .896, vest .868, person .837, gloves .726,
boots .719, goggles .697, torso without vest .432, no helmet .246, no goggles .229, no gloves .158, no boots .030.

### Difficult conditions

Simulated by altering the test images. Not a substitute for footage from your own site.

| Condition | Helmet precision / recall | Vest precision / recall |
|---|---|---|
| Normal | .93 / .93 | .93 / .80 |
| Dust or haze | .91 / .93 | .89 / .82 |
| Rain | .81 / .81 | .91 / .77 |
| Motion blur | .74 / .83 | .95 / .77 |
| 240p camera | .70 / .73 | .92 / .65 |
| Over-exposed | .80 / .95 | .76 / .80 |
| Night with sensor noise | **.24** / .78 | **.40** / .71 |

Night results are why the app refuses to judge very dark pictures. Use lit areas or cameras with good night images.

Speed on an Apple M1 CPU: 51 to 56 ms per frame (about 18 frames a second) with nothing else running, 110 ms under load. A small cloud server is much slower.

## Training that was run

Two fine-tunings were run on 10 December 2026 with `ml/train.py`. **Neither is used.** The network in use is the original one (`ppe-1`) with the new,
calibrated decision step, which is where the measured improvement came from.

### `ppe-2`: 25 epochs on Construction-PPE only

Better on validation (mAP50 0.582 against 0.572), not on the test images: mAP50 0.512 against 0.531, missing helmet F1 0.889 against 0.927. Rejected.

### `ppe-3`: 24 epochs on four combined sources

| Source | Training pictures | Licence stated by the source |
|---|---|---|
| Construction-PPE (Ultralytics) | 1,126 | AGPL-3.0 |
| `css-398`: "Construction Site Safety", Roboflow Universe Projects | 184 | CC BY 4.0 |
| `ppes-kaxsi`: "PPEs", Roboflow, helmet labels only | 450 | CC BY 4.0 |
| `vg-ppe`: "ppe-detection-1" by vincentspace, Roboflow | 1,034 | CC BY 4.0, **but many pictures carry stock-photo watermarks, so that licence may not be valid for them** |

`ml/prepare_data.py` merged the labels and dropped pictures that also appear in a held-out set. 98 further `vg-ppe` pictures were kept as a second test set
(`vg-eval`). They are unseen by every model, but share their source with part of the training data of `ppe-3`, so they favour it.

The rule for switching was fixed before looking at the results: helmet and vest F1 must improve on average over both test sets, and neither may fall by
more than two points on either.

| Workers in normal light | In use `ppe-1` | `ppe-3` |
|---|---|---|
| **Construction-PPE, 141 pictures** | | |
| Helmet: precision / recall / F1 | .93 / .93 / **.93** | .90 / .90 / .90 |
| Helmet: right, wrong, missed, correctly passed | 38, 3, 3, 162 | 37, 4, 4, 161 |
| Vest: precision / recall / F1 | .93 / .80 / **.86** | .79 / .82 / .81 |
| Vest: right, wrong, missed, correctly passed | 41, 3, 10, 160 | 42, 11, 9, 152 |
| Gloves F1 | **.80** | .73 |
| Eye protection F1 | **.84** | .83 |
| Detector mAP50 | .531 | .541 |
| **vg-eval, 98 pictures** | | |
| Helmet: precision / recall / F1 | .91 / .91 / .91 | 1.0 / .97 / **.98** |
| Helmet: right, wrong, missed, correctly passed | 30, 3, 3, 172 | 32, 0, 1, 175 |
| Vest: precision / recall / F1 | .96 / .67 / .79 | .93 / .86 / **.89** |
| Vest: right, wrong, missed, correctly passed | 48, 2, 24, 84 | 62, 5, 10, 81 |
| Detector mAP50 | .253 | .327 |

`ppe-3` is better on average, and better for helmets in rain and motion blur. It fails the second half of the rule: on Construction-PPE helmet F1 falls by
2.5 points and vest F1 by 5.5, with 11 false vest alarms instead of 3. The licence question alone would also stop it from being shipped today.
Fitting the decision step of `ppe-1` again on both validation sets did not help either (vest F1 .84 and .81).

The difference on Construction-PPE is one helmet and eight vests, so the choice is close. `ppe-3` is the better starting point for the next round.
Reports: `ml/reports/ppe-1.json`, `ppe-1-vg.json`, `ppe-3.json`, `ppe-3-vg.json` and the same names for the others.

## Improving it with your own footage

1. **Collect** pictures from your cameras, with permission, in all light and weather.
2. **Clean** out duplicates and unusable frames.
3. **Label** people, equipment and missing equipment with the 11 class names.
4. **Check labels**: a second person reviews a sample.
5. **Balance**: at least 300 examples of each missing item, boots above all.
6. **Split by site and day**, so near-identical frames never sit in both training and test.
7. **Augment** training images only.
8. **Train**: `ml/train.py`.
9. **Calibrate** on validation, **evaluate** on test: `ml/export_and_calibrate.py`, `ml/evaluate.py`, `ml/low_light.py`.
10. **Replace** `ppe.onnx` and `ppe.json` only if the test result is better, then run the backend tests.

Reviewers' decisions are the best source of new examples. `GET /api/reports/review-feedback?project_id=…` returns every
reviewed AI finding with its verdict, score, position and picture.

```bash
pip install -r requirements-ml.txt
```

```bash
python ml/train.py --data /path/to/construction-ppe --weights backend/app/models/weights/best.pt
```

```bash
cd ml && python export_and_calibrate.py --weights ../runs/ppe-finetune/weights/best.pt --data /path/to/construction-ppe --version ppe-4 --out candidates/ppe-4
```

```bash
cd ml && python evaluate.py --model candidates/ppe-4 --data /path/to/construction-ppe --out reports/ppe-4.json
```
