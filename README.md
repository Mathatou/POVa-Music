# POVa-Music

A real-time musical instrument controlled by hand gestures, captured with a webcam.
MediaPipe tracks both hands: the vertical position of the pitch hand selects one of
12 notes (one octave), and the other hand will control the volume.
See [ProjectProposal.md](ProjectProposal.md) for the full project description.

## Setup

The setup scripts create a virtual environment in `.venv` and install the Python
dependencies from `requirements.txt`.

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

## Audio

`audio.py` synthesizes the sound in real time: an open pitch hand plays a single note,
a fist plays a major chord (root, major third, fifth) on that note. The vertical position
of the volume hand sets the volume (loud at the top); with no pitch hand, the sound stops.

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

Fist / open-hand accuracy on HaGRID (the images are not included in the repository):

```bash
.venv/bin/python evaluate_gestures.py --images <hagrid_folder> --annotations <hagrid_folder>/ann_train_val --limit 300
```

The script writes `evaluation/results.csv` and the misclassified crops in
`evaluation/errors/`. Results:
[GESTURE_ACCURACY_EVALUATION.md](documentation/GESTURE_ACCURACY_EVALUATION.md).

## Project structure

| File | Role |
|---|---|
| `main.py` | Camera loop and keyboard controls |
| `tracking.py` | MediaPipe hand tracking, `Hand` and `Hands` data classes |
| `gestures.py` | Fist detection, raised-finger count, thumb up / down |
| `zones.py` | Maps a vertical position to a zone (0 at the bottom) |
| `notes.py` | Note names and zone-to-frequency conversion (with octave shift) |
| `octave.py` | Octave shift controlled by thumb up / down |
| `audio.py` | Real-time audio engine (`numpy` synthesis, `sounddevice` output, note or chord) |
| `display.py` | Debug overlay |
| `measurements.py` | Latency statistics and CSV export |
| `evaluate_gestures.py` | Fist / open-hand accuracy evaluation on HaGRID |
| `config.py` | Settings (hand roles, number of zones, model path, debug mode) |

Documentation is in [documentation/](documentation/).