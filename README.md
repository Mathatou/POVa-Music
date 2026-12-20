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

## Project structure

| File | Role |
|---|---|
| `main.py` | Camera loop and keyboard controls |
| `tracking.py` | MediaPipe hand tracking, `Hand` and `Hands` data classes |
| `gestures.py` | Fist detection and raised-finger count |
| `zones.py` | Maps a vertical position to a zone (0 at the bottom) |
| `notes.py` | Note names and zone-to-frequency conversion |
| `display.py` | Debug overlay |
| `measurements.py` | Latency statistics and CSV export |
| `config.py` | Settings (hand roles, number of zones, model path, debug mode) |

Documentation is in [documentation/](documentation/).
