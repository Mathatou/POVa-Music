import math

# MediaPipe hand landmark indices
WRIST_INDEX = 0
THUMB_TIP_INDEX = 4
MIDDLE_MCP_INDEX = 9
PINKY_MCP_INDEX = 17
# (tip, middle joint) of the index, middle, ring and little fingers
LONG_FINGERS = [(8, 6), (12, 10), (16, 14), (20, 18)]

# A long finger is raised when its tip is farther from the wrist than
# FINGER_THRESHOLD times the distance from its own middle joint to the wrist.
# A folded finger brings its tip back below this joint. Value chosen on HaGRID
# images (see documentation/GESTURE_ACCURACY_EVALUATION.md).
FINGER_THRESHOLD = 1.15

# The thumb is raised when its tip is farther from the middle finger base than
# THUMB_THRESHOLD times the wrist-to-middle-base distance. In a fist, the thumb
# rests on the fingers, close to the middle of the hand. Value chosen on HaGRID
# images (see documentation/GESTURE_ACCURACY_EVALUATION.md).
THUMB_THRESHOLD = 0.7

# Thumb up / down: the thumb tip is above (or below) the pinky base by more than
# THUMB_DIRECTION_THRESHOLD times the wrist-to-middle-base distance.
# The pinky base is used rather than the pinky tip, which is high in an open hand.
# Value chosen on HaGRID images (see documentation/GESTURE_ACCURACY_EVALUATION.md).
THUMB_DIRECTION_THRESHOLD = 0.9
THUMB_UP = 1
THUMB_DOWN = -1
NO_THUMB_DIRECTION = 0

class StableValue:
    """
    Accept a new value only after it has been observed for `frames` consecutive frames.

    With accept_first=True, the first value after a reset is accepted immediately.
    With accept_first=False, it must be confirmed too, and the value is None until then.
    """

    def __init__(self, frames=3, accept_first=True):
        self.frames = frames
        self.accept_first = accept_first
        self.reset()

    def reset(self):
        self.value = None
        self._candidate = None
        self._count = 0
        return None

    def update(self, raw):
        if self.value is None and self.accept_first:
            self.value = raw
        elif raw == self.value:
            self._candidate, self._count = None, 0
        elif raw == self._candidate:
            self._count += 1
            if self._count >= self.frames:
                self.value = raw
                self._candidate, self._count = None, 0
        else:
            self._candidate, self._count = raw, 1
        return self.value

def _dist_2d(a, b, aspect):
    """
    Distance between two landmarks in the image plane, in image heights.

    MediaPipe divides x by the image width and y by the image height, so x is
    multiplied by the aspect ratio (width / height) to get the same unit.
    """
    return math.hypot((a.x - b.x) * aspect, a.y - b.y)


def is_hand_closed(hand_landmarks, aspect=1.0):
    """
    Determine whether the hand is a fist, and count its raised fingers.

    Args:
        hand_landmarks: The 21 MediaPipe landmarks of one hand.
        aspect (float): Width / height of the image given to MediaPipe.
    Returns:
        tuple[bool, int]: Whether the hand is a fist and the number of raised fingers.
    """
    fingers_up = 0
    if not hand_landmarks:
        return False, fingers_up

    wrist = hand_landmarks[WRIST_INDEX]
    middle_mcp = hand_landmarks[MIDDLE_MCP_INDEX]
    hand_size = _dist_2d(middle_mcp, wrist, aspect)
    if hand_size == 0:
        print("Warning: Distance from wrist to middle finger base is zero. Cannot determine fist status.")
        return False, fingers_up

    # The thumb bends toward the palm, not toward the wrist, so it needs its own
    # reference point.
    if _dist_2d(hand_landmarks[THUMB_TIP_INDEX], middle_mcp, aspect) / hand_size > THUMB_THRESHOLD:
        fingers_up += 1
    for tip_index, joint_index in LONG_FINGERS:
        tip_dist = _dist_2d(hand_landmarks[tip_index], wrist, aspect)
        joint_dist = _dist_2d(hand_landmarks[joint_index], wrist, aspect)
        if tip_dist > FINGER_THRESHOLD * joint_dist:
            fingers_up += 1

    return fingers_up == 0, fingers_up


def get_thumb_direction(hand_landmarks, aspect=1.0):
    """
    Detect a thumb up or a thumb down.

    Args:
        hand_landmarks: The 21 MediaPipe landmarks of one hand.
        aspect (float): Width / height of the image given to MediaPipe.
    Returns:
        int: THUMB_UP (1), THUMB_DOWN (-1) or NO_THUMB_DIRECTION (0).
    """
    if not hand_landmarks:
        return NO_THUMB_DIRECTION
    hand_size = _dist_2d(hand_landmarks[MIDDLE_MCP_INDEX], hand_landmarks[WRIST_INDEX], aspect)
    if hand_size == 0:
        return NO_THUMB_DIRECTION

    # y grows downward in the image, so a positive value means the thumb is above.
    height = (hand_landmarks[PINKY_MCP_INDEX].y - hand_landmarks[THUMB_TIP_INDEX].y) / hand_size
    if height > THUMB_DIRECTION_THRESHOLD:
        return THUMB_UP
    if height < -THUMB_DIRECTION_THRESHOLD:
        return THUMB_DOWN
    return NO_THUMB_DIRECTION
