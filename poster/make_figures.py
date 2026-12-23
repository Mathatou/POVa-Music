"""Draw the poster figures. Usage (from the poster folder): python make_figures.py

hand_landmarks.json holds real MediaPipe landmarks of one HaGRID image per gesture
(wrist at the origin, unit = wrist-to-middle-base distance).
"""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle

HERE = Path(__file__).parent
IMG = HERE / "img"
HANDS = json.loads((HERE / "hand_landmarks.json").read_text())
INK, GREY, BLUE, ORANGE, AQUA, VIOLET = "#191919", "#666666", "#257de0", "#f47230", "#00b894", "#6a4ce2"
BONES = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8), (5, 9), (9, 10), (10, 11),
         (11, 12), (9, 13), (13, 14), (14, 15), (15, 16), (13, 17), (0, 17), (17, 18), (18, 19), (19, 20)]
CLASSES = ["fist", "one", "peace", "three", "four", "palm"]
RAISED = {"fist": [], "one": [8], "peace": [8, 12], "three": [8, 12, 16], "four": [8, 12, 16, 20],
          "palm": [4, 8, 12, 16, 20]}
NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
plt.rcParams.update({"font.family": "serif", "font.serif": ["Garamond", "EB Garamond", "Cambria", "DejaVu Serif"],
                     "font.size": 15, "text.color": INK, "axes.labelcolor": INK, "pdf.fonttype": 42})


def draw_hand(ax, name, x0=0.0, y0=0.0, scale=1.0, flip=1, color=BLUE):
    """Draw a hand skeleton with its raised fingertips in orange (y axis pointing down)."""
    pts = [(x0 + flip * scale * x, y0 + scale * y) for x, y in HANDS[name]]
    for a, b in BONES:
        ax.plot(*zip(pts[a], pts[b]), color=color, lw=2.4, solid_capstyle="round", zorder=3)
    ax.scatter(*zip(*pts), s=16, color=color, zorder=4)
    if RAISED[name]:
        ax.scatter(*zip(*[pts[i] for i in RAISED[name]]), s=75, color=ORANGE, edgecolor="white", lw=1.2, zorder=5)
    return pts


def save(fig, name):
    fig.savefig(IMG / f"{name}.pdf", bbox_inches="tight", pad_inches=0.03, transparent=True)
    plt.close(fig)


def gestures():
    fig, axes = plt.subplots(1, 6, figsize=(13, 3.5))
    played = ["silence", "C", "C E", "C E G", "C E G B", "C E G B D"]
    for n, (ax, name) in enumerate(zip(axes, CLASSES)):
        xs = [-x for x, _ in HANDS[name]]
        draw_hand(ax, name, x0=-(min(xs) + max(xs)) / 2, flip=-1)
        ax.set(xlim=(-1.15, 1.15), ylim=(0.15, -2.25), aspect="equal")
        ax.axis("off")
        ax.set_title(f"{n} finger{'s' if n != 1 else ''}", fontsize=19, pad=4)
        ax.text(0, 0.42, played[n], ha="center", va="center", fontsize=20, weight="bold")
    save(fig, "gestures")


def playing():
    """Schematic of the mirrored camera image: pitch (left) hand on the left, volume (right) hand on the right."""
    fig, ax = plt.subplots(figsize=(6.6, 3.9))
    ax.set(xlim=(0, 16), ylim=(9, 0), aspect="equal")
    ax.axis("off")
    ax.add_patch(Rectangle((0, 0), 16, 9, fc="#f4f7fb", ec=GREY, lw=1))
    pitch = draw_hand(ax, "three", 4.6, 5.9, 1.75, -1)[9]
    volume = draw_hand(ax, "palm", 11.4, 7.6, 1.75, 1, GREY)[9]
    zone = 11 - int(pitch[1] / 9 * 12)
    ax.add_patch(Rectangle((0, (11 - zone) * 0.75), 16, 0.75, fc="#cce3fd", zorder=1))
    for i in range(1, 12):
        ax.plot([0, 16], [i * 0.75] * 2, color="#c9ced6", lw=0.7, zorder=2)
    for z in range(12):
        ax.text(0.25, (11.5 - z) * 0.75, NOTES[z], va="center", fontsize=12,
                weight="bold" if z == zone else "normal")
    ax.scatter(*pitch, s=130, facecolor="none", edgecolor=ORANGE, lw=2.5, zorder=6)
    ax.scatter(*volume, s=130, facecolor="none", edgecolor=ORANGE, lw=2.5, zorder=6)
    ax.annotate("", (15.2, 0.4), (15.2, 8.6), arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.8), zorder=6)
    ax.text(14.85, 1.13, "louder", ha="right", va="center", fontsize=14)
    ax.text(11.4, 8.4, "right hand: volume", ha="center", va="center", fontsize=16, weight="bold")
    ax.text(4.6, 8.4, "left hand: pitch", ha="center", va="center", fontsize=16, weight="bold")
    save(fig, "playing")


def confusion():
    rows = list(csv.DictReader(open(HERE.parent / "evaluation" / "finger_count_results.csv", encoding="utf-8")))
    table = [[sum(r["class"] == c and r["counted"] == str(n) for r in rows) for n in range(6)] for c in CLASSES]
    share = [[100 * v / sum(line) for v in line] for line in table]
    fig, ax = plt.subplots(figsize=(5.4, 4.7))
    ramp = LinearSegmentedColormap.from_list("blue", ["#ffffff", "#cce3fd", "#84b9f3", "#338ced", "#1757ac", "#0e3d7e"])
    ax.imshow(share, cmap=ramp, vmin=0, vmax=100)
    for i, line in enumerate(share):
        for j, v in enumerate(line):
            if table[i][j]:
                ax.text(j, i, f"{v:.0f}" if v >= 1 else "<1", ha="center", va="center", fontsize=17,
                        color="white" if v > 50 else INK, weight="bold" if i == j else "normal")
    ax.set_xticks(range(6)), ax.set_yticks(range(6))
    ax.set_xticks([k - 0.5 for k in range(1, 6)], minor=True)
    ax.set_yticks([k - 0.5 for k in range(1, 6)], minor=True)
    ax.grid(which="minor", color="white", lw=2)
    ax.tick_params(which="both", length=0, labelsize=16)
    ax.spines[:].set_visible(False)
    ax.set_xlabel("Fingers counted", fontsize=17)
    ax.set_ylabel("Fingers really raised", fontsize=17)
    save(fig, "confusion")


def latency():
    steps = [("Wait for image", BLUE), ("Tracking", ORANGE), ("Filter", AQUA), ("Audio", VIOLET)]
    changes = [("Note", [25, 50, 0, 29]), ("Finger\ncount", [25, 50, 100, 29]), ("Octave", [25, 50, 200, 29])]
    fig, ax = plt.subplots(figsize=(5.6, 3.0))
    for y, (_, values) in enumerate(changes):
        left = 0
        for (label, color), v in zip(steps, values):
            ax.barh(y, v, left=left, height=0.52, color=color, edgecolor="white", lw=2, label=label if y == 1 else None)
            left += v
        ax.text(left + 5, y, f"{5 * round(left / 5)} ms", va="center", fontsize=17, weight="bold")
    ax.axvline(10, color=INK, lw=1.4, ls=(0, (4, 3)))
    ax.text(13, -0.5, "10 ms: recommended", fontsize=13, va="center")
    ax.set_yticks(range(3), [c[0] for c in changes], fontsize=17)
    ax.set(xlim=(0, 365), ylim=(2.45, -0.75))
    ax.set_xticks([0, 100, 200, 300])
    ax.tick_params(length=0, labelsize=14)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color("#c9ced6")
    ax.legend(ncols=4, loc="upper center", bbox_to_anchor=(0.44, -0.12), frameon=False, fontsize=13.5,
              handlelength=0.9, handletextpad=0.4, columnspacing=1.0)
    save(fig, "latency")


if __name__ == "__main__":
    IMG.mkdir(exist_ok=True)
    gestures(), playing(), confusion(), latency()
