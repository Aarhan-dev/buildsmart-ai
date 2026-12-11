# PPE model: audit of `ppe-5` and data collection plan

11 December 2026. Nothing was trained, replaced or deployed for this audit.

## Verdict

**`ppe-5` is less accurate on new workplaces than its published figures suggest.** The main problem is the data, not a threshold.

1. **The test was not independent.** 88 of the 141 test pictures show the same people in the same session as a training picture. 47 of them show one single figure in a red vest on a roof.
2. **One person dominates what the model knows about worn equipment.** The same figure supplies about 298 of 439 "goggles worn" examples (68%) and 324 of 615 "gloves worn" examples (53%).
3. **"Missing" was learned from everyday photos.** 382 of 439 missing helmets come from offices, sport and studios, not from sites. The model can use the setting as a shortcut.
4. **Glasses were never learned or measured.** They were labelled "cannot be seen" in the reviewed training answers and left out of the test.

Another training run on the same pictures would not fix this.

## Accuracy on independent pictures

`ppe-5`, Construction-PPE test set, labels of the second reading. "Workplace" = independent pictures of people at work.

| Missing item | Published, all 141: precision / recall | Independent, 53 pictures | Independent workplace, 26 pictures |
|---|---|---|---|
| Helmet | .95 / .75 | .94 / .73 | 1 found of 4, no false alarm |
| Vest | 1.0 / .71 | 1.0 / .74 | 5 found of 8, no false alarm |
| Gloves | .96 / .41 | .96 / .52 | **0 found of 13** |
| Goggles | .79 / .73 | .77 / .82 | 5 found of 9, **5 false alarms** |

| Worn item, independent pictures | Recognised | Called missing | Uncertain | Person not found |
|---|---|---|---|---|
| Helmet (56) | 38 | 0 | 3 | 15 |
| Vest (32) | 28 | 0 | 0 | 4 |
| Gloves (14) | 4 | 0 | 8 | 2 |
| **Goggles (5)** | **1** | **4** | 0 | 0 |

- The workplace samples are far too small for a percentage. That is a finding in itself: **there is no adequate test set today.**
- Two of the four goggles errors are the same worker, labelled twice. So this is three people.
- The calibration pictures repeat training scenes too (68 of 143 have a very similar training picture), so the limits were set on material that was too easy.
- Other sets: `vg-eval` helmet 1.0 / .88, vest .89 / .75. Factory CCTV, one camera, helmet only: 1.0 / .83. Vest without helmet: 11 of 22 found, 8 uncertain, 1 wrongly "present", 2 not found.

## Causes

| What you see | Cause | Evidence |
|---|---|---|
| Goggles worn, called missing | Nearly all worn examples are one person with one pair. Clear and tinted glasses hardly occur | 4 of 5 wrong on independent pictures, 46 of 48 right on repeated scenes |
| Ordinary glasses confused with goggles | No label for them. The reviewed answers call them "cannot be seen" | 70 of 234 people in the test have no goggles answer, for glasses, size or blur |
| Helmet or goggles "missing" although no head is in the picture | Only 16 training people with the head out of view | Two people cut off at the neck were called "helmet missing" at 95% and 96% |
| Goggles "missing" on someone seen from behind | Views from behind were not labelled as a case of their own | `image10.jpeg` |
| Bare hands not reported | 269 of 314 bare-hand examples are everyday photos; tools and partly hidden hands are rare | 0 of 13 at work, 26 of 37 in everyday photos |
| Harness or coat taken for a vest | No look-alike class. Hi-vis coats and life jackets were left out of the test | `image796.jpg`: orange harness called a vest |
| Vest without helmet missed | 52 such people in the main training set against 989 wearing both | 11 of 22 found |
| People not found at all | The detector misses crowded, bent and partly hidden people | 15 of 56 workers with a helmet on independent pictures |

**Webcam close-ups.** 93 test people were cropped to head and shoulders. Nobody whose hands were hidden in the full picture was called "gloves missing", but a worn vest was recognised for only
11 of 27 people (the crop may hide part of it), and the person was not matched in 29 cases (part of that is the way the crop was made). Both models learned mostly from whole bodies.

## Pipeline

- **Design:** YOLO11n detector, then `checker.onnx` (body view for vest and gloves, head view for helmet and goggles), then one calibrated rule per item.
- **Same logic everywhere:** webcam, CCTV, photo and video all call `analyse()`. Only the input differs: a webcam frame is reduced to 960 px, and one photo can only give a "possible" violation.
- **Vest and helmet:** they are judged from separate views, so the design no longer ties them together. The remaining link is in the data.
- **Uncertain:** hidden hands mostly do become "uncertain". Hidden heads and faces do not always.
- **Percentages:** the shown score was calibrated on repeated scenes, so it is too confident for a new site. It should not be read as measured reliability.

## The labels were not checked by a person

The "reviewed" and "second reading" labels were made by Claude, an AI, looking at cropped pictures without seeing labels or model answers. They are more careful than the original labels,
but they are not human ground truth, and the same reader made both. Person boxes for the factory pictures came from the detector. **From now on a person labels, and a second person checks.**

## Training data of `ppe-5`

| Set | Licence | Pictures used | People |
|---|---|---|---|
| Construction-PPE, older edition | AGPL-3.0 | 1,126 | 1,725 |
| `css-398` (Roboflow) | CC BY 4.0 | 192 | 55 |
| `ppes-kaxsi` (Roboflow, factory, helmet only) | CC BY 4.0 | 245 | 477 |

| Item, all sets | Present | Missing | Cannot be seen |
|---|---|---|---|
| Helmet | 1,550 | 590 | 16 |
| Vest | 1,138 | 502 | 27 |
| Gloves (one source) | 612 | 314 | 344 |
| Goggles (one source) | 439 | 435 | 335 |

The share of the rooftop figure and of everyday photos was counted on all 1,132 Construction-PPE training pictures; 6 of them were left out of training as repeats.

## Data sources

Licences were read on the publishers' pages on 11 December 2026. Contents must still be inspected before use.

| Source | Licence | Use | Caution |
|---|---|---|---|
| **Own recordings** (below) | Yours, with consent | Training and the main test | Needs people and consent forms |
| [Construction-PPE, November 2026 edition](https://docs.ultralytics.com/datasets/detect/construction-ppe), 1,012 pictures | CC BY 4.0 | Replace the AGPL edition; real pictures only | Partly **generated** pictures and AI-made labels: sort out, label again |
| [PPE 5-Class, Mendeley](https://data.mendeley.com/datasets/8vf7z6v5sb), 2,586 pictures | CC BY 4.0 | Helmet and vest, partly hidden | Look for repeats with our sets |
| [PPE, Mendeley](https://data.mendeley.com/datasets/zkzghjvpn2), 2,286 pictures | CC BY 4.0 | Helmet and vest | Collected from GitHub, Kaggle and Roboflow: origin unclear, repeats likely |
| [Pictor-v3](https://github.com/ciber-lab/pictor-ppe), 1,472 pictures | None found | Labels vest and helmet separately | Ask the authors first |
| [CHVG](https://figshare.com/articles/dataset/CHVG_Dataset/19625166/1) | None stated | - | Ask the authors first |
| [ConstructionSite 10k](https://huggingface.co/datasets/LouisChen15/ConstructionSite) | CC BY-**NC** 4.0 | Independent test, non-commercial project only | Not for a product |
| [SH17](https://github.com/ahmadmughees/SH17dataset), 8,099 pictures | CC BY-**NC**-SA 4.0 | Glasses, gloves, face guards; non-commercial only | Stock photos, not for a product |

No openly licensed **construction CCTV video** and no set that separates **goggles, spectacles and face shields** was found. Own recordings have to fill those two gaps.
Several Roboflow goggles sets are listed as CC BY 4.0 by the search engine; their pages could not be checked.

## Collection plan

### 1. An independent test set first

Without it nobody can say whether `ppe-6` is better. At least **150 people with and 150 without** each item, from **30 or more places**, at most 5 people per scene. That gives about ±5 points on a
precision of 90%. It includes fixed-camera video from at least 3 places. It is locked away before training starts and used once per candidate.

### 2. Own recordings

10 to 15 people, 4 or more places, at least 2 days and one evening. Each person wears **every combination**, so that neither person nor place gives the answer away:

| Round | Variation |
|---|---|
| A. 16 combinations | Helmet, vest, gloves and goggles each on or off |
| B. Eyes | Clear goggles, tinted goggles, goggles over spectacles, spectacles alone, face shield, nothing |
| C. Upper body | Yellow and orange vests, hi-vis jacket, harness, plain orange shirt, dark clothes **with** a vest |
| D. Hands | Bare and gloved, holding tools, in pockets, behind the back, out of the picture; glove colours including skin tones |
| E. Views | Front, side, back; 2, 5, 10 and 20 m; webcam close-up; camera at 3 to 5 m height |
| F. Conditions | Sun, shade, dusk, dust or rain where safe, people in front of each other |

Film 20 to 30 seconds each and keep 3 to 5 clearly different frames. Remove equipment only in a safe place, never on a working site. Get written consent that names AI training, and store the files privately.

### 3. Training targets

| Item | Present | Missing, at work | Cannot be seen |
|---|---|---|---|
| Helmet | 800 | **500** (now 57 in the main set) | 300 (now 16) |
| Vest | 800 | 500 (now 85), plus 200 look-alikes | 200 |
| Gloves | 600 | **500** (now 45) | 400 |
| Goggles | **500** from 30 or more people | 500, of which 200 with ordinary spectacles | 400 |
| Vest without helmet / helmet without vest | 400 each (now 52 / 78) | | |

No person or scene supplies more than 3% of one group. The rooftop figure is cut to about 20 pictures. Everyday photos stay below a quarter of each "missing" group.

### 4. Labelling

- Per person and item: **present, missing, uncertain, not applicable**, plus the reason for uncertain (outside the picture, hidden, turned away, too small, blurred).
- Eyewear has its own field: goggles, spectacles, face shield, none. Upper body too: vest, hi-vis jacket, harness, other. Whether spectacles count as protection is a site rule and not something the model should guess.
- Rule: *missing* only if the bare head, torso, hand or eye region is visible.
- Person 1 labels. Person 2 labels all test people and 20% of the training people without seeing the first answer. Disagreements are settled together or become *uncertain*. Agreement (Cohen's kappa) is reported; below 0.8 the rules are rewritten.
- No model answers as labels. A model may only draw person boxes, which a person corrects.
- About 4,000 people at 30 to 40 seconds each is 35 to 45 hours, plus the second reader.

### 5. Split, training, decision

- Split by **place and person**, never by picture. Cameras in the test set appear nowhere else.
- Calibrate each item on its own pictures, with the mix of a real site.
- `ppe-6` replaces `ppe-5` only if, on the new test set, precision is no worse for any item, F1 is at least 5 points better for gloves and goggles, vest-without-helmet recall is better, and the 95% ranges support it.
- Report precision, recall, F1, confusion matrix, false-positive and false-negative rate, speed and memory.
- `ppe-5` stays in `ml/candidates/ppe-5`. Rolling back means restoring `checker.onnx` and `ppe.json`.

### 6. Changes worth trying that need no new model

To be measured on the new test set, not decided now: call helmet and goggles "uncertain" when no head is found in the head view, give harness and hi-vis jacket their own answer, and show "possible" or "confirmed" in place of a percentage until the score is calibrated on independent pictures.

### Order

| Step | Who | Result |
|---|---|---|
| 1. Agree on labelling rules and the glasses policy | You | One page of rules |
| 2. Labelling page with blind second reading | Claude | Runs locally, not on the live site |
| 3. Recording day, consent forms | You and 10 to 15 people | About 1,500 frames |
| 4. Inspect and label public sets | Two people | Training pool |
| 5. Lock the test set and measure `ppe-5` on it | Claude | First honest baseline |
| 6. Train, calibrate, compare | Claude | Release only if the rule in 5 is met |

## Repeating this audit

`ml/labels/construction-ppe-test-repeats.json` lists the test pictures that repeat a training scene. They were sorted by eye by Claude, so a few borderline cases may be placed wrongly.
The test errors are for guidance on what to collect. The test pictures themselves must never be moved into training.

## Independent baseline of `ppe-5` (11 December 2026)

Measured with `ml/independent.py` on 611 real site photos of vg-ppe that no network was trained on (checked for repeats against every training set).
Helmet and vest labels come from the set itself. Gloves and eyewear of 240 large people were read by Claude, an AI, from crops without any model answer: not human ground truth.

| Item | Precision of "missing" | Recall | F1 | Worn, called missing |
|---|---|---|---|---|
| Helmet (159 missing) | 1.00 | 0.72 | 0.84 | 0 |
| Vest (451 missing) | 0.94 | 0.76 | 0.84 | 21 |
| Gloves (85 missing) | 0.91 | **0.12** | 0.21 | 0 |
| Eyewear (85 missing) | 0.88 | 0.51 | 0.64 | 6 |

People found in pictures with two or more people: 1,010 of 1,129. Worn eyewear was recognised for 1 of 19 people.

A fine-tuned checker (`runs/checker-6`, from `ppe-5` with Construction-PPE 2026, CC BY 4.0, partly computer-generated) was trained for 16 epochs and stopped before
calibration and independent testing. **It is not validated and not deployed; `ppe-5` stays live.** Each detected item is now given to one person only
(`belongings()` in `ppe.py`); on the sets above that changed no precision or recall and removed two answers that went to the wrong person.
