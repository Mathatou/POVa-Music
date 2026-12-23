REF_FREQUENCY = 440  # A4, in Hz
REF_NOTE_INDEX = 9   # index of A in NOTE_NAMES
NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


BASE_OCTAVE = 4      # octave of the zones when no shift is applied (C4 ... B4)


def zone_to_frequency(zone_index: int, octave_shift: int = 0) -> float:
    """
    Return the frequency (Hz) of the note for a zone, with A4 = 440 Hz.

    Zone 0 = C, zone 11 = B, in octave BASE_OCTAVE + octave_shift.
    """
    return REF_FREQUENCY * 2 ** ((zone_index - REF_NOTE_INDEX) / 12 + octave_shift)


def note_name(zone_index: int, octave_shift: int = 0) -> str:
    """Return the note name with its octave, e.g. 'C4' or 'A#5'."""
    return f"{NOTE_NAMES[zone_index]}{BASE_OCTAVE + octave_shift}"
