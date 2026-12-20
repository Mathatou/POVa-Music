import math

# MediaPipe hand landmark indices
WRIST_INDEX = 0
THUMB_IP_INDEX = 3
THUMB_TIP_INDEX = 4
INDEX_MCP_INDEX = 5
MIDDLE_MCP_INDEX = 9
FINGER_TIP_INDICES = [4, 8, 12, 16, 20]

# A finger is raised when its tip is farther from the wrist than
# WRIST_THRESHOLD times the wrist-to-middle-base distance.
WRIST_THRESHOLD = 1.0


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

    for tip_index in FINGER_TIP_INDICES:
        tip = hand_landmarks[tip_index]
        if tip_index == THUMB_TIP_INDEX:
            # The thumb bends differently from the other fingers. Comparing both
            # thumb joints with the index MCP works for either hand orientation.
            index_mcp = hand_landmarks[INDEX_MCP_INDEX]
            thumb_ip = hand_landmarks[THUMB_IP_INDEX]
            if _dist_2d(tip, index_mcp) > _dist_2d(thumb_ip, index_mcp):
                fingers_up += 1
        elif _dist_2d(tip, wrist) / hand_size > WRIST_THRESHOLD:
            fingers_up += 1

    return fingers_up == 0, fingers_up
