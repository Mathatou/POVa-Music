"""
Download and prepare the HaGRID sample used by evaluate_gestures.py.

The sample is "hagrid-sample-30k-384p" (HaGRID images downscaled to 384p, about 1 GB),
published on Hugging Face by cj-mills. It is saved in hagrid/ (ignored by git).

Usage:
    python setup_hagrid.py              # download + extract (skipped if already done)
    python setup_hagrid.py --evaluate   # same, then run evaluate_gestures.py
"""
import argparse
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

URL = "https://huggingface.co/datasets/cj-mills/hagrid-sample-30k-384p/resolve/main/hagrid-sample-30k-384p.zip"
HAGRID_DIR = Path(__file__).resolve().parent / "hagrid"
ZIP_PATH = HAGRID_DIR / "hagrid-sample-30k-384p.zip"
LIMIT = 300  # images per class for the evaluation


def find_annotations():
    """Return the folder that contains fist.json and palm.json, or None."""
    for fist in HAGRID_DIR.rglob("fist.json"):
        if (fist.parent / "palm.json").exists():
            return fist.parent
    return None


def download():
    def progress(blocks, block_size, total):
        if total > 0:
            done = min(blocks * block_size, total)
            print(f"\r  {done / 1e6:7.1f} / {total / 1e6:.1f} MB ({100 * done / total:5.1f} %)", end="")

    print(f"Downloading HaGRID sample (about 1 GB) from\n  {URL}")
    tmp = ZIP_PATH.with_suffix(".part")
    urllib.request.urlretrieve(URL, tmp, reporthook=progress)
    tmp.rename(ZIP_PATH)
    print()


def extract():
    print(f"Extracting to {HAGRID_DIR} ...")
    with zipfile.ZipFile(ZIP_PATH) as z:
        z.extractall(HAGRID_DIR)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--evaluate", action="store_true", help="run evaluate_gestures.py afterwards")
    parser.add_argument("--keep-zip", action="store_true", help="keep the zip after extraction")
    args = parser.parse_args()

    HAGRID_DIR.mkdir(exist_ok=True)
    annotations = find_annotations()
    if annotations:
        print(f"HaGRID already prepared ({annotations}).")
    else:
        if not ZIP_PATH.exists():
            try:
                download()
            except Exception as e:
                print(f"\nDownload failed: {e}")
                print(f"Download the zip by hand from the URL above and put it here:\n  {ZIP_PATH}")
                print("Then run this script again.")
                sys.exit(1)
        extract()
        annotations = find_annotations()
        if annotations is None:
            print("fist.json / palm.json not found after extraction.")
            sys.exit(1)
        if not args.keep_zip:
            ZIP_PATH.unlink()
        print("HaGRID ready.")

    command = [sys.executable, "evaluate_gestures.py",
               "--images", str(HAGRID_DIR), "--annotations", str(annotations), "--limit", str(LIMIT)]
    if args.evaluate:
        subprocess.run(command, check=True, cwd=Path(__file__).resolve().parent)
    else:
        print("\nTo run the evaluation:")
        print("  " + " ".join(f'"{c}"' if " " in c else c for c in command))


if __name__ == "__main__":
    main()
