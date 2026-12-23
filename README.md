# POVa-Music

A real-time musical instrument controlled by hand gestures, captured with a webcam.
MediaPipe tracks both hands: the vertical position of the pitch hand selects one of
12 notes (one octave), its raised fingers add notes to build a chord, and the other hand
controls the volume.
See [ProjectProposal.md](ProjectProposal.md) for the full project description.

## Setup

The setup scripts create a virtual environment in `.venv` and install the Python
dependencies from `requirements.txt`. They also download the MediaPipe hand model
(`hand_landmarker.task`, 7.5 MB), which is not in the repository; if it is missing, the
application downloads it at the first start. Finally, they offer to download the HaGRID sample (about
1 GB), which is only needed for the evaluation.

### Linux and macOS

```bash
bash z_setup.sh
```

### Windows

Run `z_setup.bat` from the project directory.

To update the dependencies later, run `z_updateLibs.sh` (or `z_updateLibs.bat`).

## Usage

```bash
.venv/bin/python main.py
```

| Key | Action |
|---|---|
| `q` | Quit |
| `d` | Toggle the debug overlay (zones, hands, current note) |
| `x` | Delete the files in `measures/` |

## Gestures

| Hand | Gesture | Effect |
|---|---|---|
| Pitch | Height | Note, from C (bottom) to B (top) |
| Pitch | 1 to 5 raised fingers | Number of notes: root, third, fifth, seventh, ninth |
| Pitch | Fist | Silence |
| Volume | Height | Volume (loud at the top) |
| Volume | Fist | Locks the volume at its last value |
| Volume | Two fingers | Switches between major and minor |
| Volume | Thumb up / down | One octave up / down |

A new finger count is accepted after 3 identical frames (`STABLE_FRAMES` in `config.py`).
To switch the mode again, the volume hand must first show another finger count.
With no pitch hand, the sound stops; with no volume hand, the last volume is kept.

## Audio

`audio.py` synthesizes the sound in real time.

A **thumb up** with the volume hand shifts the notes one octave up, a **thumb down** one
octave down (hold the gesture about 0.25 s; one shift per gesture, between -2 and +2 octaves).
The current note and its octave are shown at the top right in debug mode.

To test the audio alone (plays a scale and a chord, prints the audio latency):

```bash
.venv/bin/python audio.py        # Windows: WASAPI host API (low latency)
.venv/bin/python audio.py mme    # Windows: default MME host API, for comparison
```

On Windows, the engine uses WASAPI, which gives a much lower output latency than
the default MME host API (23.5 ms against 104.5 ms on our test machine).

## Evaluation

The gesture evaluations use HaGRID images, which are not included in the repository.
`setup_hagrid.py` downloads a sample to `hagrid/`:

```bash
.venv/bin/python setup_hagrid.py
```

Fist / open-hand accuracy:

```bash
.venv/bin/python evaluate_gestures.py --images <hagrid_folder> --annotations <hagrid_folder>/ann_train_val --limit 300
```

The script writes `evaluation/results.csv` and the misclassified crops in
`evaluation/errors/`. Results:
[GESTURE_ACCURACY_EVALUATION.md](documentation/GESTURE_ACCURACY_EVALUATION.md).

Raised-finger count (0 to 5), written to `evaluation/finger_count_results.csv`:

```bash
.venv/bin/python evaluate_finger_count.py --images <hagrid_folder> --annotations <hagrid_folder>/ann_train_val --limit 300
```

Sound synthesis (pitch, response time, continuity), without camera or sound card:

```bash
.venv/bin/python evaluate_audio.py
```

## Project structure

| File | Role |
|---|---|
| `main.py` | Camera loop and keyboard controls |
| `tracking.py` | MediaPipe hand tracking, `Hand` and `Hands` data classes |
| `gestures.py` | Fist detection, raised-finger count, thumb up / down |
| `model.py` | Downloads the MediaPipe hand model if it is missing |
| `zones.py` | Maps a vertical position to a zone (0 at the bottom) |
| `notes.py` | Note names and zone-to-frequency conversion (with octave shift) |
| `octave.py` | Octave shift controlled by thumb up / down |
| `mode.py` | Major / minor mode controlled by two fingers |
| `audio.py` | Real-time audio engine (`numpy` synthesis, `sounddevice` output, note or chord) |
| `display.py` | Debug overlay |
| `measurements.py` | Latency statistics and CSV export |
| `evaluate_gestures.py` | Fist / open-hand accuracy evaluation on HaGRID |
| `evaluate_finger_count.py` | Raised-finger count evaluation on HaGRID |
| `evaluate_audio.py` | Offline evaluation of the sound synthesis |
| `setup_hagrid.py` | Downloads the HaGRID sample |
| `config.py` | Settings (hand roles, number of zones, model path, debug mode) |

Documentation is in [documentation/](documentation/), the report in [report/](report/) and
the poster in [poster/](poster/).