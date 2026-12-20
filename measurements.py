import csv
import os

import numpy as np


MEASURES_DIR = "measures"


def _next_available_filename(filename):
    """Return filename, or filename_1, filename_2... if it already exists."""
    base, extension = os.path.splitext(filename)
    candidate = filename
    counter = 0
    while os.path.exists(candidate):
        counter += 1
        candidate = f"{base}_{counter}{extension}"
    return candidate


def write_data_to_csv(data, filename):
    """Write a list of {'duration_ms': value} rows to a new CSV file."""
    filename = _next_available_filename(filename)
    with open(filename, 'w', newline='') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=['duration_ms'])
        writer.writeheader()
        writer.writerows(data)


def statistics(data, nb_frames, duration):
    """
    Calculate and save basic statistics for a list of latencies.

    Args:
        data (list): Latencies in milliseconds.
        nb_frames (int): The number of frames sent.
        duration (float): The total measurement duration in seconds.
    """
    if not data:
        print("No data provided for statistics.")
        return

    filename = _next_available_filename(os.path.join(MEASURES_DIR, 'hand_landmarker_statistics.txt'))
    mean = np.mean(data)
    median = np.median(data)
    min_val = np.min(data)
    max_val = np.max(data)
    percentile_95 = np.percentile(data, 95)
    with open(filename, 'w') as f:
        f.write("Statistics:\n")
        f.write(f"Mean: {mean:.2f} ms\n")
        f.write(f"Median: {median:.2f} ms\n")
        f.write(f"Min: {min_val:.2f} ms\n")
        f.write(f"Max: {max_val:.2f} ms\n")
        f.write(f"95th Percentile: {percentile_95:.2f} ms\n")
        f.write(f"Number of Frames sent: {nb_frames}\n")
        f.write(f"Number of Frames received: {len(data)}\n")
        f.write(f"Number of Frames lost: {nb_frames - len(data)}\n")
        f.write(f"Total Duration: {duration:.2f} s\n")
        f.write(f"Average FPS: {nb_frames / duration:.2f} fps\n")


def delete_measurement_files():
    """Delete all files in the 'measures' directory."""
    measures_dir = MEASURES_DIR
    if os.path.exists(measures_dir):
        for filename in os.listdir(measures_dir):
            file_path = os.path.join(measures_dir, filename)
            try:
                if os.path.isfile(file_path):
                    os.unlink(file_path)
                    print(f"Deleted file: {file_path}")
            except Exception as e:
                print(f"Error deleting file {file_path}: {e}")
