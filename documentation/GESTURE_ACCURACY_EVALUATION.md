# Accuracy evaluation: fist vs. open hand

This document evaluates how well the project tells a **fist** (chord) from an **open hand** (single note), as planned in the evaluation plan of [ProjectProposal.md](../ProjectProposal.md). It evaluates the existing code (`gestures.is_hand_closed`) without modifying it.

## Measurement conditions

- **Date:** 2026-12-21
- **Script:** [`evaluate_gestures.py`](../evaluate_gestures.py)
- **Code evaluated:** `is_hand_closed()` from `gestures.py`, as currently in the repository (fist detection + raised-finger count, after the merge of Hadrien's branch)
- **Hand model:** `hand_landmarker.task` (the same file as the application), run in MediaPipe `IMAGE` mode with `num_hands=1`
- **Machine:** Windows laptop (Rayan)
- **Dataset:** HaGRID, sample version `hagrid-sample-30k-384p` (Hugging Face, `cj-mills/hagrid-sample-30k-384p`). The images are HaGRID images **downscaled to 384p**. The original download links of the official HaGRID subsample did not work.
- **Classes and ground truth:**
  - `fist` → expected `is_fist = True`
  - `palm` → expected `is_fist = False`
- **Sample size:** 300 images per class (600 in total), the first 300 of each annotation file (`ann_train_val/fist.json`, `ann_train_val/palm.json`)

### Method

For each image:

1. The gesture hand is cropped using its HaGRID bounding box, with a margin of 25 % of the box size on each side. The second hand of the image (label `no_gesture`) is ignored.
2. The crop is passed to the MediaPipe hand landmarker.
3. If a hand is found, its 21 landmarks are passed to `is_hand_closed()`, and the prediction is compared with the class.
4. If no hand is found, the image is counted as **not detected**.

### Definitions

- **Accuracy (detected hands):** correct predictions / images where a hand was detected. It measures the fist rule alone.
- **Accuracy (all images):** correct predictions / all images, a non-detection counting as an error. It measures the whole system, as the user would experience it.
- **Fist precision:** among the hands predicted as fist, the share that really are fists.
- **Fist recall:** among the real fists that were detected, the share predicted as fist.

## Results

### Hand detection

| Class | Images | Hand detected | Not detected | Detection rate |
|---|---|---|---|---|
| fist | 300 | 167 | 133 | 55.7 % |
| palm | 300 | 272 | 28 | 90.7 % |
| **Total** | **600** | **439** | **161** | **73.2 %** |

### Confusion matrix (detected hands only)

| | Predicted fist | Predicted palm |
|---|---|---|
| **True fist** | 62 | 105 |
| **True palm** | 0 | 272 |

### Metrics

| Metric | Value |
|---|---|
| Accuracy (detected hands) | 76.08 % (334 / 439) |
| Accuracy (all images) | 55.67 % (334 / 600) |
| Fist precision | 100.00 % (62 / 62) |
| Fist recall | 37.13 % (62 / 167) |
| Palm precision | 72.15 % (272 / 377) |
| Palm recall | 100.00 % (272 / 272) |

Seen from the user, over all images of each class:

| Gesture shown | Correct sound produced |
|---|---|
| Open hand → single note | 90.7 % (272 / 300) |
| Fist → chord | 20.7 % (62 / 300) |

The per-image details are in `evaluation/results.csv`, and the misclassified crops in `evaluation/errors/` (not included in the repository).

## Analysis

### The open hand works, the fist does not

The open hand is never mistaken for a fist (0 false alarms), so a player who wants a single note gets it whenever the hand is detected. The fist is the weak point, for two reasons that add up.

### 1. MediaPipe often does not find a fist

44 % of the fists are not detected at all, against 9 % of the open hands. A fist has no spread fingers, so it has a less distinctive shape, and in 384p images the hand is only a few dozen pixels wide.

### 2. The fist rule counts a raised finger too easily

When a fist is detected, it is classified as an open hand in 105 cases out of 167 (63 %). `is_hand_closed()` returns `is_fist = True` only when **no** finger at all is counted as raised, so a single finger counted by mistake is enough to turn a fist into an open hand.

The most likely suspect is the **thumb**, which uses a different rule from the other fingers (thumb tip compared with the thumb joint, relative to the index base). In a fist, the thumb often rests on the side of or across the fingers, which this rule can count as raised. The second possible cause is the `WRIST_THRESHOLD` of 1.0 for the other fingers.

Number of raised fingers counted on the 105 fists predicted as open hands (column `fingers_up` of `evaluation/results.csv`):

| Fingers counted as raised | Fists | Share |
|---|---|---|
| 1 | 67 | 63.8 % |
| 2 | 29 | 27.6 % |
| 3 | 4 | 3.8 % |
| 4 | 1 | 1.0 % |
| 5 | 4 | 3.8 % |

- **Most errors (64 %) come from a single finger counted by mistake.** This points to one finger whose rule is too permissive, most likely the thumb. The script records only the number of fingers, not which one, so this remains a strong hypothesis rather than a proof.
- **2 fingers (28 %)** can be the thumb plus one other finger, which would also involve the `WRIST_THRESHOLD` of 1.0.
- **3 to 5 fingers (9 %)** on a fist suggest that the landmarks themselves were badly placed by MediaPipe (for example a blurred or partly hidden hand), rather than a problem in the rule.

Fixing the single-finger case alone would turn up to 67 of the 105 errors into correct predictions, which would raise the fist recall from 37 % to up to 77 % on detected hands. To confirm which finger is responsible, the evaluation can record, for each hand, which finger was counted as raised.

### 3. Fix of the thumb rule (2026-12-22)

Recording which finger was counted as raised confirmed the hypothesis: on the 105 fists predicted as open hands, the **thumb** was counted in 98 cases (alone in 61, with the index in 28).

**New rule:** the thumb is raised when its tip is farther from the middle finger base (landmark 9) than `THUMB_THRESHOLD = 0.7` times the wrist-to-middle-base distance. In a fist, the thumb rests on the fingers, close to the middle of the hand; when it is raised, it moves away from it. The old rule (thumb tip farther from the index base than the thumb joint) was true for most fists.

**Choice of the threshold:** several rules and thresholds were compared on **other images** of the same dataset (HaGRID images 300 and after of each annotation file: 838 detected fists, 1363 detected palms), so as not to tune the rule on the test images. The `like` class (thumbs up) was used to check that a really raised thumb is still counted. 0.7 is the best compromise: higher values recognize slightly more fists, but miss more raised thumbs.

**Results with the new rule**, on the same 600 test images as above (same detections, only `is_hand_closed()` changed):

| | Old rule | New rule |
|---|---|---|
| True fist → predicted fist | 62 / 167 | **114 / 167** |
| True palm → predicted fist | 0 / 272 | 0 / 272 |
| Fist recall (detected hands) | 37.1 % | **68.3 %** |
| Accuracy (detected hands) | 76.1 % | **87.9 %** |
| Accuracy (all images) | 55.7 % | **64.3 %** |
| Fist → chord, seen from the user | 20.7 % | **38.0 %** |
| Thumbs up (`like`) with the thumb counted as raised | 99.6 % | 91.1 % |

The open hand is still never mistaken for a fist. `evaluation/results.csv` now contains the results of the new rule.

**Remaining errors:** on the 53 fists still predicted as open hands, the thumb alone is counted in 9 cases, and the **index alone in 31 cases**. The next cause to study is therefore the `WRIST_THRESHOLD` of 1.0 for the index. The non-detections by MediaPipe (44 % of the fists) are unchanged, since they do not depend on the rule.

### 4. Fix of the long finger rule and of the aspect ratio (2026-12-23)

Two changes in `gestures.py`. The numbers above describe the earlier versions.

**New rule for the four long fingers:** a finger is raised when its tip is farther from the wrist than `FINGER_THRESHOLD = 1.15` times the distance from its own middle joint to the wrist. It replaces the fixed `WRIST_THRESHOLD`.

**Aspect ratio:** MediaPipe divides x by the image width and y by the image height, so distances were distorted when the image was not square. x is now multiplied by width / height, in the application (camera image) and in the evaluation (crop).

**Choice of the threshold:** on images 300 to 1099 of each class, without the people who appear in the test images. Results hardly change between 1.1 and 1.2, so the middle value was kept. `THUMB_THRESHOLD` (0.7) and `THUMB_DIRECTION_THRESHOLD` (0.9) are unchanged.

**Results on the test images** (first 300 per class, detected hands only):

| | Before | Old rule + aspect ratio | New rule + aspect ratio |
|---|---|---|---|
| Fist recall | 68.3 % (114 / 167) | 70.1 % (117 / 167) | **88.6 %** (148 / 167) |
| Palm predicted as fist | 0 / 272 | 0 / 272 | 0 / 272 |
| Exact finger count, 6 classes | 84.5 % (1202 / 1423) | 89.2 % (1269 / 1423) | **94.0 %** (1338 / 1423) |
| Palm counted as 5 fingers | **99.3 %** (270 / 272) | 96.7 % (263 / 272) | 96.3 % (262 / 272) |
| Thumb up / down recognized | 95.3 % / 90.2 % | - | **97.4 % / 94.6 %** |
| Thumb gestures also counted as 2 fingers | 40 / 374 | 67 / 374 | **5 / 374** |

**Check in webcam format:** the same crops were enlarged and placed in 1920 x 1080 images (one-off check, script not in the repository). Exact counts on detected hands:

| Class | Before | After |
|---|---|---|
| `fist` | 84.9 % (157 / 185) | **94.1 %** (174 / 185) |
| `three` | 83.6 % (184 / 220) | **89.1 %** (196 / 220) |
| `palm` | 25.0 % (65 / 260) | **96.9 %** (252 / 260) |

Before the fix, an open hand was usually counted as 4 fingers in this format, because the thumb looked folded.

`evaluation/results.csv` and `evaluation/finger_count_results.csv` now contain the results of the new rule.

### Comparison with the baseline

The project proposal uses as a reference the **99.7 %** accuracy reported on HaGRID by deep learning models (ResNet-34, graph neural networks). The two results are **not directly comparable**:

| | Reference | This project |
|---|---|---|
| Method | Neural network trained on HaGRID | Hand-written geometric rule, no training |
| Classes | 18 gestures | 2 states (fist / not fist) |
| Images | Full HD | Downscaled to 384p |
| Accuracy | 99.7 % | 76.1 % (detected hands), 55.7 % (all images) |

The gap shows the limit of a simple rule: it is fast and needs no training, but it is not robust to the variety of fists in HaGRID (orientations, distance, thumb position, lighting).

## Thumb up / thumb down (octave shift)

`get_thumb_direction()` in `gestures.py` detects a thumb up or a thumb down of the volume hand, used to shift the octave. It compares the height of the **thumb tip** (landmark 4) with the **pinky base** (landmark 17), divided by the wrist-to-middle-base distance: above `+0.9` it is a thumb up, below `-0.9` a thumb down. The pinky base is used rather than the pinky tip, because the pinky tip is high in an open hand, which gave many false detections (about 45 % of the palms with a threshold of 0.7).

The threshold was chosen on HaGRID images 300 and after of the classes `like` (thumb up), `dislike` (thumb down), `fist` and `palm`, then checked on the first 300 images of each class (same crop and MediaPipe settings as above, detected hands only):

| Class | Hands | Thumb up | Thumb down | Nothing |
|---|---|---|---|---|
| `like` (thumb up) | 190 | **95.3 %** | 0.0 % | 4.7 % |
| `dislike` (thumb down) | 184 | 0.5 % | **90.2 %** | 9.2 % |
| `fist` | 167 | 0.0 % | 0.6 % | 99.4 % |
| `palm` | 272 | 0.0 % | 0.4 % | 99.6 % |

Requiring the four other fingers to be folded (with the `WRIST_THRESHOLD` rule) was also tested, but it rejected about two thirds of the thumbs up: in this sideways pose, the folded fingers are often counted as raised.

In the application, the gesture must also be held for 5 consecutive frames (about 0.25 s) before the octave changes, which filters out the remaining isolated false detections.

## Limitations

- **Low resolution:** the 384p images make the hands much smaller than with the project's webcam (1920 x 1080), which probably increases the number of non-detections. The results are likely **pessimistic** for the detection part.
- **Non-square crops:** MediaPipe warns that it works best with square images (`Using NORM_RECT without IMAGE_DIMENSIONS is only supported for the square ROI`). The crops are not square.
- **One sample of 300 images per class**, taken in the order of the annotation files, from one run.
- **Static images:** the application works on a video stream, where MediaPipe can follow a hand from one frame to the next. Detection on single photos can be harder.
- **HaGRID gestures are not exactly the project's gestures:** a HaGRID `palm` faces the camera with fingers together, while a player may present the hand differently.


## Reproducing the evaluation

```powershell
.venv\Scripts\python.exe evaluate_gestures.py --images <hagrid_folder> --annotations <hagrid_folder>\ann_train_val --limit 300
```