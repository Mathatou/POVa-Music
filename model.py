"""
Download the MediaPipe hand model (7.5 MB) the first time it is needed.

It is called by the application and the evaluation scripts. To download it in advance:
    python model.py
"""
import hashlib
import sys
import urllib.request
from pathlib import Path

from config import TASK_MODEL_PATH

URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
# Checksum of the version used in our evaluation
SHA256 = "fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1"


def get_model_path():
    """Return the path of the hand model, after downloading it if it is missing."""
    path = Path(TASK_MODEL_PATH)
    if not path.exists():
        print("Downloading the MediaPipe hand model (7.5 MB)...")
        try:
            with urllib.request.urlopen(URL, timeout=60) as response:
                data = response.read()
        except OSError as e:
            sys.exit(f"Download failed: {e}\nDownload it by hand from\n  {URL}\nand save it as {path.resolve()}")
        if hashlib.sha256(data).hexdigest() != SHA256:
            sys.exit("The downloaded hand model is not the expected file. Please try again.")
        # Written under another name first, so an interrupted write is never used
        tmp = path.with_suffix(".part")
        tmp.write_bytes(data)
        tmp.replace(path)
    return str(path)


if __name__ == "__main__":
    print(f"Hand model ready: {get_model_path()}")
