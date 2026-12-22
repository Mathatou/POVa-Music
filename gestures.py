import math

# MediaPipe hand landmark indices
WRIST_INDEX = 0
THUMB_TIP_INDEX = 4
MIDDLE_MCP_INDEX = 9
FINGER_TIP_INDICES = [4, 8, 12, 16, 20]

# A finger is raised when its tip is farther from the wrist than
# WRIST_THRESHOLD times the wrist-to-middle-base distance.
WRIST_THRESHOLD = 1.0

# The thumb is raised when its tip is farther from the middle finger base than
# THUMB_THRESHOLD times the wrist-to-middle-base distance. In a fist, the thumb
# rests on the fingers, close to the middle of the hand. Value chosen on HaGRID
# images (see documentation/GESTURE_ACCURACY_EVALUATION.md).
THUMB_THRESHOLD = 0.7


def _dist_2d(a, b):
    """Distance between two landmarks in the image plane (x, y only)."""
    return math.dist((a.x, a.y), (b.x, b.y))


def is_hand_closed(hand_landmarks):
    """
    Determine whether the hand is a fist, and count its raised fingers.

    Args:
        hand_landmarks: The 21 MediaPipe landmarks of one hand.
    Returns:
        tuple[bool, int]: Whether the hand is a fist and the number of raised fingers.
    """
    fingers_up = 0
    if not hand_landmarks:
        return False, fingers_up

    wrist = hand_landmarks[WRIST_INDEX]
    hand_size = _dist_2d(hand_landmarks[MIDDLE_MCP_INDEX], wrist)
    if hand_size == 0:
        print("Warning: Distance from wrist to middle finger base is zero. Cannot determine fist status.")
        return False, fingers_up

    middle_mcp = hand_landmarks[MIDDLE_MCP_INDEX]
    for tip_index in FINGER_TIP_INDICES:
        tip = hand_landmarks[tip_index]
        if tip_index == THUMB_TIP_INDEX:
            # The thumb bends toward the palm, not toward the wrist, so it
            # needs its own reference point.
            if _dist_2d(tip, middle_mcp) / hand_size > THUMB_THRESHOLD:
                fingers_up += 1
        elif _dist_2d(tip, wrist) / hand_size > WRIST_THRESHOLD:
            fingers_up += 1

    return fingers_up == 0, fingers_up
