# AI model

The detector suggests possible safety violations. A person confirms or rejects each one. It is not
100% accurate, and this page shows where it fails.

> **Correction, 11 December 2026.** The Construction-PPE results below look better than the model is on a new site. 88 of the 141 test pictures show
> the same people in the same session as training pictures. On independent workplace pictures it found 0 of 13 workers without gloves and called
> goggles "missing" for 4 of 5 people who wore them. The "second reading" was done by Claude (AI), not by a person.
> See [PPE_AUDIT_AND_DATA_PLAN.md](PPE_AUDIT_AND_DATA_PLAN.md).

In use since 11 December 2026: **`ppe-5`**. Live cameras, photos and videos all go through the same function (`analyse()` in
`backend/app/services/vision/monitor.py`), so the same picture gets the same answer everywhere.

## What it can report

| Finding | Status | Method |
|---|---|---|
| Missing helmet | Works | Two networks and a calibrated decision |
| Missing high-visibility vest | Works | The same |
| Missing gloves | Cautious: alerts are nearly always right, more than half of the cases are left "uncertain" or missed | The same, people at least 110 px tall |
| Missing eye protection | Works, least precise of the four | The same, people at least 110 px tall |
| Missing safety boots | **Never raises an alert** | Too few training examples |
| Person in a restricted zone | Works | Detected person standing inside a drawn area |
| Harness, guardrail, fall risk, fire, smoke, machinery, vehicles | **Not detected** | No model. People can record these by hand |

Only what the project requires (Settings of the project) can become a violation. Other items are shown as "not required".

## How a finding is made

1. **Detection.** YOLO11n (640 px, ONNX Runtime, CPU; unchanged since `ppe-1`) finds people and equipment in the whole picture. Second boxes of the same person are removed.
2. **Second look.** A smaller network (`checker.onnx`, trained for this project) sees each person enlarged, in two views, and answers *present*, *missing* or
   *cannot be seen*. Vest and gloves are judged from the whole person, helmet and goggles from the head alone.
3. **Decision.** For each item a small calibrated rule weighs both networks. "Missing" and "present" each have their own limit. Everything else is **uncertain**,
   with the reason (cannot be seen, not clear enough, too small, too dark), without a percentage, and is never reported.
4. **Light.** Dark frames are brightened first. Below a brightness of 38 out of 255 nothing is called missing.
5. **Over time.** In video and live view each person is followed. An item must be missing in several judged frames in a row (3 by default) to be **confirmed**. Until then it is **possible**. One photo can only give a possible violation.
6. **Duplicates.** One continuous incident of one person is one record. Seen again soon after, it extends that record.
7. **Review.** Every finding starts as "needs review". A person confirms it or marks it as a false positive.

Limits and weights: `backend/app/models/weights/ppe.json`.

## Why there were false alarms, and what was changed

| Cause found | Change |
|---|---|
| The rule said "missing" when the detector simply did not see the item: person turned away, cut off, far away | A network trained to answer "cannot be seen", and an uncertain state |
| Wrong labels: in the public data, bare hands in plain view were often marked as not visible, and some items were simply wrong | Training labels reviewed. Every labelled person in the validation and test pictures (473) read again, blind, without seeing labels or model answers |
| Two boxes for one person, one of them without the head | Duplicate boxes removed |
| Nearly everyone in the pictures wears a vest *and* a helmet, or neither. A first version therefore learned "vest, so helmet" and missed 84% of bare-headed people in a vest. **It was not released** | Head judged without the body; heads and bodies of different people combined during training; every combination counts the same in calibration |
| Scores assumed that most people are equipped, so unclear heads were called "present, 95%" | Calibrated for an even mix |

The public data repeats scenes between its own splits. Near-identical pictures were removed from training; real pictures from your own site remain the fairer test.

## Data

| Set | Used for | Size |
|---|---|---|
| Construction-PPE (Ultralytics, AGPL-3.0), training part, labels reviewed | Training | 1,126 pictures |
| `css-398` and `ppes-kaxsi` (Roboflow, CC BY 4.0), helmet and vest only | Training | 437 pictures |
| Construction-PPE validation, `vg-eval` validation, half of `vg-ppe` | Calibration | people without any training use |
| Construction-PPE test, second reading | Test | 141 pictures, 236 people |
| `vg-eval` test | Second test, other photographers | 98 pictures, 227 people |
| `vg-ppe`, other half: vest without helmet, helmet without vest | Test of the mixed cases | 380 people |
| `ppes-kaxsi`, frames of one factory camera | Test on CCTV | 1,363 frames |

`vg-ppe` contains stock photos with watermarks. It is used to measure and to calibrate, not to train a network. The Construction-PPE data and the Ultralytics
library carry the AGPL-3.0 licence. Get legal advice, or a commercial licence, before selling the product as closed source.

## Results on held-out pictures (many repeat a training scene, see the correction above)

"Precision": of all alerts, how many were right. "Recall": of all real cases, how many were reported. `uncertain` answers count as missed.
The figures of earlier versions of this page were measured against the original labels with another matching method; both versions below were measured again in the same way.

### Construction-PPE test, labels of the second reading

| Missing item | Before: precision / recall / F1 | Now: precision / recall / F1 | Now: right, wrong, missed | 95% range of the precision |
|---|---|---|---|---|
| Helmet | .87 / .85 / .86 | **.95** / .75 / .83 | 35, 2, 12 | .82 to .99 |
| Vest | 1.0 / .70 / .82 | **1.0** / .71 / .83 | 45, 0, 18 | .92 to 1.0 |
| Gloves | .62 / .76 / .68 | **.96** / .41 / .58 | 26, 1, 37 | .82 to .99 |
| Eye protection | .44 / .95 / .61 | **.79** / .73 / .76 | 30, 8, 11 | .64 to .89 |
| Alerts on people nobody had labelled | 57 | 10 | | |

Against the dataset's original labels, precision / recall / F1 are helmet .90 / .79 / .84, vest .86 / .75 / .80, gloves .86 / .57 / .69, goggles .76 / .74 / .75.

### What was said about each person (confusion matrix, same pictures)

| Item | Really | Said missing | Said present | Said uncertain | Person not found |
|---|---|---|---|---|---|
| Helmet | missing | 35 | 1 | 7 | 4 |
| Helmet | present | 0 | 143 | 6 | 19 |
| Helmet | cannot be seen | 2 | 0 | 1 | 7 |
| Vest | missing | 45 | 1 | 7 | 10 |
| Vest | present | 0 | 129 | 3 | 8 |
| Gloves | missing | 26 | 3 | 28 | 6 |
| Gloves | present | 0 | 64 | 16 | 3 |
| Gloves | cannot be seen | 1 | 3 | 25 | 17 |
| Eye protection | missing | 30 | 0 | 10 | 1 |
| Eye protection | present | 4 | 47 | 2 | 0 |
| Eye protection | cannot be seen | 4 | 1 | 41 | 24 |

### Other photographers (`vg-eval`)

| Missing item | Before | Now |
|---|---|---|
| Helmet | .91 / .91 / .91 | **1.0** / .88 / **.94** |
| Vest | .96 / .67 / .79 | .89 / .75 / **.81** |

Vest precision fell here: 7 wrong alerts instead of 2, for 6 more right ones.

### Vest without helmet, helmet without vest

| People | | Reported | Called uncertain | Wrongly called present | Not found |
|---|---|---|---|---|---|
| Vest, no helmet (22) | before | 14 | 0 | 6 | 2 |
| | now | 11 | 8 | **1** | 2 |
| Helmet, no vest (358) | before | 198 | 17 | 122 | 21 |
| | now | **272** | 34 | **30** | 22 |

22 people is a small sample: the true share found lies between 31% and 69%.

### CCTV frames (helmet, 1,363 frames of a camera never used in training)

| | Precision | Recall | Wrongly called present |
|---|---|---|---|
| Before | .997 (2 wrong) | .90 | 80 |
| Now | **1.0** (0 wrong) | .83 | **12** |

These are single frames some time apart. **No labelled continuous video was available, so there is no accuracy figure for video as such.** Following people,
confirming over several frames and avoiding duplicates were tested with made-up sequences and short test videos.

### Difficult conditions, simulated (precision / recall)

| Condition | Helmet before | Helmet now | Vest before | Vest now |
|---|---|---|---|---|
| Night with sensor noise | .26 / .77 | **.71** / .64 | .50 / .67 | **.82** / .67 |
| Dust or haze | .85 / .87 | .94 / .72 | 1.0 / .70 | .96 / .75 |
| Rain | .78 / .83 | .94 / .62 | .98 / .64 | 1.0 / .62 |
| Motion blur | .73 / .81 | .94 / .70 | .98 / .64 | 1.0 / .67 |
| 240p camera | .71 / .72 | 1.0 / .53 | .91 / .51 | 1.0 / .43 |
| Over-exposed | .76 / .87 | .94 / .70 | .81 / .68 | .86 / .68 |

### Typical mistakes

| Mistake | How often | Pictures (Construction-PPE test) |
|---|---|---|
| False alarm: goggles worn, called missing | 4 | `image122.jpeg`, `image180.jpg`, `image180.jpg`, `image550.jpg` |
| False alarm: eyes cannot be seen, goggles called missing | 4 | `image10.jpeg`, `image1239.jpg`, `image1239.jpg`, `image1264.jpg` |
| False alarm: head cannot be seen, helmet called missing | 2 | `image1239.jpg`, `image1239.jpg` |
| Missed: bare head called "present" | 1 | `image796.jpg` |
| Missed: no vest, called "present" | 1 | `image796.jpg` |
| Missed: bare hands called "present" | 3 | `image10.jpeg`, `image1037.jpeg`, `image287.jpg` |

No worker who wore a helmet, and none who wore a vest, was reported in these pictures. The full list is under `errors` in `ml/reports/ppe-5.json`.

### How far to trust this

- Fewer false alarms were the goal, and the price is recall: about a quarter of missing helmets and more than half of missing gloves are not reported from a single picture, most of them shown as "uncertain".
- The test pictures were looked at twice: once for a candidate that was then rejected because of the vest-and-helmet weakness, and once for `ppe-5`. The mixed cases helped to find that weakness, so half of them were set aside for calibration and only the other half is reported.
- The samples are small. One person more or less moves a figure by one to three points.
- It has not been measured on footage of your own site. Do that before relying on it, and never use it as the only safety measure.

Processor time on an Apple M1: 150 to 190 ms for a picture with two to four people, on one thread. A small cloud server needs several seconds. The tracker follows that pace, so people are still recognised from one picture to the next. Peak memory of the API with both networks: about 340 MB.

## Training that was run

### `ppe-5`: the second network (in use)

`ml/train_checker.py`, 11 December 2026: the backbone of the original detector, 26 epochs on 2,257 people, the epoch with the best validation result kept.
While training, pictures are mirrored, rotated, blurred, darkened, shrunk and compressed as a poor camera would, and heads and bodies of different people are combined.
Five trainings were compared on validation pictures. Averaging two networks gained less than one point and would have doubled time and memory.

| Candidate | Result |
|---|---|
| `checker-1`, `checker-2` (whole person) | Precise, but missed bare heads above a vest. Rejected (`ppe-4`) |
| `checker-3` (heads exchanged in the picture) | Worse in that case (3% found). Rejected |
| **`checker-4` (separate view of the head)** | **In use as `ppe-5`** |
| `checker-5` (same, other random start) | Equal. Not needed |

### Earlier: fine-tuning the detector

Two fine-tunings were run on 10 December 2026 with `ml/train.py`. **Neither is used.** Their figures below were measured with the older method.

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
8. **Train** the second network: `ml/train_checker.py`. (The detector: `ml/train.py`.)
9. **Calibrate** on validation, **evaluate** on test: `ml/calibrate.py`, `ml/mixed_cases.py`, `ml/compare.py`, `ml/video_test.py`.
10. **Replace** `checker.onnx` and `ppe.json` only if the test result is better, then run the backend tests.

Reviewers' decisions are the best source of new examples. `GET /api/reports/review-feedback?project_id=…` returns every
reviewed AI finding with its verdict, score, position and picture.

```bash
pip install -r requirements-ml.txt
```

```bash
PYTHONPATH=ml:. python ml/train_checker.py --datasets ../datasets --out runs/checker-6 --epochs 26
```

```bash
PYTHONPATH=ml:. python ml/calibrate.py --run runs/checker-6 --datasets ../datasets --version ppe-6 --out ml/candidates/ppe-6
```

```bash
PYTHONPATH=ml:. python ml/compare.py --new ml/candidates/ppe-6 --old ml/candidates/ppe-5 --datasets ../datasets --split val --quick --out val.json
```
