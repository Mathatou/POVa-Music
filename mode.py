"""Major / minor mode controlled by two raised fingers of the volume hand."""

MODE_FINGERS = 2


class ModeControl:
    """
    Switch between major and minor each time the volume hand shows two fingers.

    The last confirmed finger count is remembered while the hand is not visible, so
    a hand missed for a few frames does not switch the mode a second time. To switch
    again, the hand must first show another finger count.
    """

    def __init__(self):
        self.minor = False
        self._last_fingers = None

    def update(self, fingers):
        """
        Update with the confirmed finger count of the volume hand.

        Args:
            fingers (int | None): The confirmed count, or None if there is none yet.
        Returns:
            bool: True for minor, False for major.
        """
        if fingers is not None:
            if fingers == MODE_FINGERS and self._last_fingers != MODE_FINGERS:
                self.minor = not self.minor
            self._last_fingers = fingers
        return self.minor
