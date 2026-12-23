"""
Evaluate the raised-finger count (gestures.is_hand_closed) on HaGRID.

The number of raised fingers of the pitch hand is the number of notes played, so
this measures how often the right number of notes is heard. Same protocol as
evaluate_gestures.py: crop of the annotated hand, first --limit images per class.

Usage (from the project folder):
    python evaluate_finger_count.py --images <hagrid_folder> --annotations <hagrid_folder>/ann_train_val --limit 300

Outputs evaluation/finger_count_results.csv (one line per image) and prints the
confusion matrix.
"""
import argparse
import csv
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2 as cv
import mediapipe as mp

from evaluate_gestures import OUT_DIR, crop_gesture_hand, find_images
from gestures import is_hand_closed
from model import get_model_path

# HaGRID class -> number of raised fingers
CLASSES = {"fist": 0, "one": 1, "peace": 2, "three": 3, "four": 4, "palm": 5}
WORKERS = 6


def evaluate_class(class_name, images_dir, annotations_dir, limit):
    """Return one result row per image of a class."""
    image_paths = find_images(images_dir)
    with open(Path(annotations_dir) / f"{class_name}.json", encoding="utf-8") as f:
        annotations = json.load(f)
    options = mp.tasks.vision.HandLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=get_model_path()),
        running_mode=mp.tasks.vision.RunningMode.IMAGE,
        num_hands=1,
    )
    rows = []
    with mp.tasks.vision.HandLandmarker.create_from_options(options) as landmarker:
        for image_id, ann in annotations.items():
            if limit and len(rows) >= limit:
                break
            if image_id not in image_paths or class_name not in ann["labels"]:
                continue
            image = cv.imread(str(image_paths[image_id]))
            if image is None:
                continue
            bbox = ann["bboxes"][ann["labels"].index(class_name)]
            rgb = cv.cvtColor(crop_gesture_hand(image, bbox), cv.COLOR_BGR2RGB)
            result = landmarker.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
            counted = ""  # empty = no hand detected
            if result.hand_landmarks:
                _, counted = is_hand_closed(result.hand_landmarks[0], rgb.shape[1] / rgb.shape[0])
            rows.append({"image_id": image_id, "class": class_name,
                         "true_count": CLASSES[class_name], "counted": counted})
    return rows


def print_report(rows):
    print(f"\n{'class':>8}{'images':>8}{'detected':>10}" + "".join(f"{n:>6}" for n in range(6)) + "   exact  within 1")
    for name, true in [*CLASSES.items(), ("all", None)]:
        class_rows = [r for r in rows if true is None or r["class"] == name]
        seen = [r for r in class_rows if r["counted"] != ""]
        exact = sum(r["counted"] == r["true_count"] for r in seen)
        near = sum(abs(r["counted"] - r["true_count"]) <= 1 for r in seen)
        counts = "".join(f"{sum(r['counted'] == n for r in seen):>6}" for n in range(6))
        print(f"{name:>8}{len(class_rows):>8}{len(seen):>10}{counts}"
              f"  {100 * exact / len(seen):5.1f} %  {100 * near / len(seen):5.1f} %"
              f"   (exact over all images: {100 * exact / len(class_rows):.1f} %)")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--images", required=True, help="folder with the HaGRID images")
    parser.add_argument("--annotations", required=True, help="folder with the class JSON files")
    parser.add_argument("--limit", type=int, default=None, help="max images per class")
    args = parser.parse_args()

    get_model_path()  # download it once, before starting the workers
    with ProcessPoolExecutor(WORKERS) as pool:
        futures = [pool.submit(evaluate_class, c, args.images, args.annotations, args.limit)
                   for c in CLASSES]
        rows = [row for f in futures for row in f.result()]

    OUT_DIR.mkdir(exist_ok=True)
    with open(OUT_DIR / "finger_count_results.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print_report(rows)


if __name__ == "__main__":
    main()
