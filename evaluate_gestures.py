"""
Evaluate the fist / open-hand classification (gestures.is_hand_closed) on HaGRID.

Ground truth: images of class "fist" must give is_fist = True,
images of class "palm" must give is_fist = False.

Usage (from the project folder):
    python evaluate_gestures.py --images hagrid/subsample --annotations hagrid/ann_subsample

Outputs (in evaluation/):
    results.csv      one line per image (true class, prediction, detected or not)
    errors/          cropped images that were misclassified, to show in the report
and prints the confusion matrix, accuracy, precision/recall and detection rate.
"""
import argparse
import csv
import json
import os
from pathlib import Path

import cv2 as cv
import mediapipe as mp

from config import TASK_MODEL_PATH
from gestures import is_hand_closed

CLASSES = {"fist": True, "palm": False}  # class name -> expected is_fist
MARGIN = 0.25  # extra space around the HaGRID bbox, as a fraction of its size
OUT_DIR = Path("evaluation")


def find_images(images_dir):
    """Map image id (file name without extension) -> path, searching all sub-folders."""
    paths = {}
    for p in Path(images_dir).rglob("*"):
        if p.suffix.lower() in (".jpg", ".jpeg", ".png"):
            paths[p.stem] = p
    return paths


def crop_gesture_hand(image, bbox):
    """Crop the gesture hand. bbox = [x, y, w, h], normalized, top-left corner."""
    h_img, w_img = image.shape[:2]
    x, y, w, h = bbox
    x0 = int(max(0, (x - MARGIN * w) * w_img))
    y0 = int(max(0, (y - MARGIN * h) * h_img))
    x1 = int(min(w_img, (x + w + MARGIN * w) * w_img))
    y1 = int(min(h_img, (y + h + MARGIN * h) * h_img))
    return image[y0:y1, x0:x1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--images", required=True, help="folder with the HaGRID images")
    parser.add_argument("--annotations", required=True, help="folder with fist.json and palm.json")
    parser.add_argument("--limit", type=int, default=None, help="max images per class")
    args = parser.parse_args()

    image_paths = find_images(args.images)
    options = mp.tasks.vision.HandLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=TASK_MODEL_PATH),
        running_mode=mp.tasks.vision.RunningMode.IMAGE,
        num_hands=1,
    )
    landmarker = mp.tasks.vision.HandLandmarker.create_from_options(options)
    (OUT_DIR / "errors").mkdir(parents=True, exist_ok=True)

    rows = []
    for class_name, expected_fist in CLASSES.items():
        with open(Path(args.annotations) / f"{class_name}.json", encoding="utf-8") as f:
            annotations = json.load(f)
        count = 0
        for image_id, ann in annotations.items():
            if args.limit and count >= args.limit:
                break
            if image_id not in image_paths or class_name not in ann["labels"]:
                continue
            image = cv.imread(str(image_paths[image_id]))
            if image is None:
                continue
            count += 1
            # Use the bbox of the gesture hand, not the "no_gesture" one
            bbox = ann["bboxes"][ann["labels"].index(class_name)]
            crop = crop_gesture_hand(image, bbox)
            rgb = cv.cvtColor(crop, cv.COLOR_BGR2RGB)
            result = landmarker.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))

            if not result.hand_landmarks:
                rows.append({"image_id": image_id, "true": class_name, "detected": False,
                             "predicted": "", "fingers_up": ""})
                continue
            is_fist, fingers_up = is_hand_closed(result.hand_landmarks[0], crop.shape[1] / crop.shape[0])
            predicted = "fist" if is_fist else "palm"
            rows.append({"image_id": image_id, "true": class_name, "detected": True,
                         "predicted": predicted, "fingers_up": fingers_up})
            if is_fist != expected_fist:
                cv.imwrite(str(OUT_DIR / "errors" / f"{class_name}_as_{predicted}_{image_id}.jpg"), crop)
        print(f"{class_name}: {count} images processed")
    landmarker.close()

    with open(OUT_DIR / "results.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    print_report(rows)


def print_report(rows):
    total = len(rows)
    detected = [r for r in rows if r["detected"]]
    cm = {(t, p): 0 for t in CLASSES for p in CLASSES}
    for r in detected:
        cm[(r["true"], r["predicted"])] += 1
    tp, fn = cm[("fist", "fist")], cm[("fist", "palm")]
    fp, tn = cm[("palm", "fist")], cm[("palm", "palm")]
    n = len(detected)

    print("\n=== Results ===")
    print(f"Images: {total}  |  hand detected: {n} ({100 * n / total:.1f} %)  |  "
          f"not detected: {total - n}")
    for c in CLASSES:
        nd = sum(1 for r in rows if r["true"] == c and not r["detected"])
        print(f"  not detected in class {c}: {nd}")
    print("\nConfusion matrix (detected hands only)")
    print(f"{'':>12}{'pred fist':>12}{'pred palm':>12}")
    print(f"{'true fist':>12}{tp:>12}{fn:>12}")
    print(f"{'true palm':>12}{fp:>12}{tn:>12}")
    if n:
        print(f"\nAccuracy (detected hands): {100 * (tp + tn) / n:.2f} %")
    print(f"Accuracy (all images, no detection = error): {100 * (tp + tn) / total:.2f} %")
    if tp + fp:
        print(f"Fist precision: {100 * tp / (tp + fp):.2f} %")
    if tp + fn:
        print(f"Fist recall:    {100 * tp / (tp + fn):.2f} %")
    print(f"\nDetails saved in {OUT_DIR / 'results.csv'}, misclassified crops in {OUT_DIR / 'errors'}")


if __name__ == "__main__":
    main()
