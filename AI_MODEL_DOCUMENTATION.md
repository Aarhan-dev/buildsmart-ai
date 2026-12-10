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
The test images were not used to train the fine-tuned candidate or to choose any threshold. How the original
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

Speed on an Apple M1 CPU: 72 to 110 ms per frame. A small cloud server is much slower.

## Training that was run

On 10 December 2026 the detector was fine-tuned for 25 epochs (`ml/train.py`), repeating images of the rare "missing" classes.
It scored higher on validation (mAP50 0.582 against 0.572) but did not win on the test images, so **it is not used**.

| Test images | In use (`ppe-1`) | Fine-tuned (`ppe-2`) |
|---|---|---|
| mAP50 | **0.531** | 0.512 |
| Missing helmet F1 | **0.927** | 0.889 |
| Missing vest F1 | 0.863 | 0.863 |
| Missing gloves F1 | 0.795 | **0.824** |
| Missing eye protection F1 | **0.838** | 0.789 |

`ppe-2` was steadier in rain, blur and low resolution. Both reports are in `ml/reports/`.

So `ppe-1` is the original network with a new, calibrated decision step. More of the same data will not help much: the
next real gain needs labelled pictures from real sites, above all of people *without* equipment.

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
cd ml && python export_and_calibrate.py --weights ../runs/ppe-finetune/weights/best.pt --data /path/to/construction-ppe --version ppe-3 --out candidates/ppe-3
```

```bash
cd ml && python evaluate.py --model candidates/ppe-3 --data /path/to/construction-ppe --out reports/ppe-3.json
```
