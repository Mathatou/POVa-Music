"""Octave shift controlled by a thumb up / thumb down of the volume hand."""
from gestures import NO_THUMB_DIRECTION

MIN_OCTAVE_SHIFT = -2
MAX_OCTAVE_SHIFT = 2
# Number of consecutive frames the gesture must be held before the shift
# (about 0.25 s at 20 FPS). Avoids shifts caused by a single wrong detection.
STABLE_FRAMES = 5


class OctaveControl:
    """
    Shift the octave by one step for each thumb up (+1) or thumb down (-1).

    A gesture shifts the octave only once: the thumb must leave the up / down
    position before it can shift again. The shift stays between
    MIN_OCTAVE_SHIFT and MAX_OCTAVE_SHIFT.
    """

    def __init__(self):
        self.shift = 0
        self._direction = NO_THUMB_DIRECTION
        self._frames = 0
        self._done = False  # the current gesture already shifted the octave

    def update(self, direction):
        """
        Update with the thumb direction of the current frame.

        Args:
            direction (int): 1 (thumb up), -1 (thumb down) or 0.
        Returns:
            int: The current octave shift.
        """
        if direction != self._direction:
            self._direction = direction
            self._frames = 0
            self._done = False
        if direction == NO_THUMB_DIRECTION or self._done:
            return self.shift

        self._frames += 1
        if self._frames >= STABLE_FRAMES:
            self.shift = max(MIN_OCTAVE_SHIFT, min(MAX_OCTAVE_SHIFT, self.shift + direction))
            self._done = True
        return self.shift
