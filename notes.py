REF_FREQUENCY = 440  # A4, in Hz
REF_NOTE_INDEX = 9   # index of A in NOTE_NAMES
NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def zone_to_frequency(zone_index: int) -> float:
    """Return the frequency (Hz) of the note for a zone (0 = C4 ... 11 = B4), with A4 = 440 Hz."""
    return REF_FREQUENCY * 2 ** ((zone_index - REF_NOTE_INDEX) / 12)
