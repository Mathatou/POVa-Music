import cv2 as cv

from config import NUM_ZONES
from notes import NOTE_NAMES, note_name

FONT = cv.FONT_HERSHEY_SIMPLEX
WHITE = (255, 255, 255)
GREEN = (0, 255, 0)
YELLOW = (0, 255, 255)
# BGR colors (OpenCV order): (open hand, fist)
PITCH_COLORS = ((0, 255, 0), (255, 120, 255))
VOLUME_COLORS = ((255, 0, 0), (255, 0, 255))


def _draw_zone_lines(frame):
    """Draw horizontal lines that divide the frame into NUM_ZONES zones."""
    height, width = frame.shape[:2]
    for i in range(1, NUM_ZONES):
        y = int(i * height / NUM_ZONES)
        cv.line(frame, (0, y), (width, y), WHITE, 1)


def _draw_zone_labels(frame):
    """Write the note name at the left of each zone (zone 0 is at the bottom)."""
    height = frame.shape[0]
    for zone in range(NUM_ZONES):
        row = NUM_ZONES - 1 - zone  # row 0 = top of the screen
        y = int((row + 0.5) * height / NUM_ZONES)
        cv.putText(frame, NOTE_NAMES[zone], (10, y + 6), FONT, 0.6, WHITE, 1)


def _draw_hand(frame, hand, colors):
    """Draw a hand marker on the flipped frame, colored by hand state."""
    height, width = frame.shape[:2]
    x = width - 1 - int(hand.x * width)  # hand.x comes from the unflipped image
    y = int(hand.y * height)
    color = colors[1] if hand.is_fist else colors[0]
    cv.circle(frame, (x, y), 8, color, -1)


THUMB_LABELS = {1: " thumb up", -1: " thumb down", 0: ""}


def _hand_text(name, zone, hand):
    """Build the debug label for a hand and its current zone."""
    state = "fist" if hand.is_fist else "open"
    thumb = THUMB_LABELS[hand.thumb_direction]
    return f"{name} zone: {zone} ({state}) fingers up: {hand.how_many_fingers_up}{thumb}"


def draw_current_note(frame, pitch_zone, octave_shift=0):
    """Show the note currently played, with its octave, in large text at the top right."""
    width = frame.shape[1]
    text = note_name(pitch_zone, octave_shift) if pitch_zone is not None else "-"
    (text_w, _), _ = cv.getTextSize(text, FONT, 2, 3)
    cv.putText(frame, text, (width - text_w - 20, 60), FONT, 2, YELLOW, 3)

def draw_mode(frame, minor):
    """Show the current mode at the top right, under the note."""
    width = frame.shape[1]
    text = "minor" if minor else "major"
    (text_w, _), _ = cv.getTextSize(text, FONT, 0.8, 2)
    cv.putText(frame, text, (width - text_w - 20, 95), FONT, 0.8, YELLOW, 2)
    
def draw_overlay(frame, hands, pitch_zone, volume_zone):
    """
    Draw the complete debug overlay on an already flipped frame.

    ``pitch_zone`` and ``volume_zone`` may be ``None`` when the corresponding
    hand is not detected.
    """
    _draw_zone_lines(frame)
    _draw_zone_labels(frame)

    lines = ["Press 'q' to quit", "Press 'd' to toggle debug mode"]
    if hands.pitch:
        _draw_hand(frame, hands.pitch, PITCH_COLORS)
        lines.append(_hand_text("Pitch", pitch_zone, hands.pitch))
    if hands.volume:
        _draw_hand(frame, hands.volume, VOLUME_COLORS)
        lines.append(_hand_text("Volume", volume_zone, hands.volume))

    for i, line in enumerate(lines):
        cv.putText(frame, line, (50, 25 + i * 25), FONT, 0.6, GREEN, 2)
