import time
from dataclasses import dataclass
from typing import Optional

import mediapipe as mp

from config import PITCH_HAND, VOLUME_HAND
from gestures import get_thumb_direction, is_hand_closed
from model import get_model_path

MIDDLE_FINGER_MCP_INDEX = 9


@dataclass
class Hand:
    """
    A hand with its middle finger base coordinates and its shape.

    Attributes:
        x (float): x-coordinate of the middle finger base, normalized between 0 and 1.
        y (float): y-coordinate of the middle finger base, normalized between 0 and 1.
        is_fist (bool): Whether the hand is closed into a fist.
        how_many_fingers_up (int): Number of raised fingers (0 to 5).
        thumb_direction (int): 1 for a thumb up, -1 for a thumb down, 0 otherwise.
    """
    x: float
    y: float
    is_fist: bool
    how_many_fingers_up: int
    thumb_direction: int


@dataclass
class Hands:
    """
    The detected hands for pitch and volume control.

    Attributes:
        pitch (Optional[Hand]): The pitch hand, or None if not detected.
        volume (Optional[Hand]): The volume hand, or None if not detected.
    """
    pitch: Optional[Hand]
    volume: Optional[Hand]


class HandTracker:
    """
    Track hands in a video stream with MediaPipe's HandLandmarker (live stream mode).

    Results arrive asynchronously in ``on_result``; ``get_hands`` turns the latest
    result into a ``Hands`` object. The tracker also records the detection latency
    of every frame in ``measurements``.
    """

    def __init__(self):
        options = mp.tasks.vision.HandLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=get_model_path()),
            running_mode=mp.tasks.vision.RunningMode.LIVE_STREAM,
            num_hands=2,
            result_callback=self.on_result,
        )
        self.landmarker = mp.tasks.vision.HandLandmarker.create_from_options(options)
        self.latest_result = None
        self.aspect = 1.0  # width / height of the camera image
        self.measurements = []
        self.nb_frames = 0
        self.time_start = 0.0  # set when the first frame is sent, in ms
        self._last_ts = -1

    def on_result(self, result, output_image: mp.Image, timestamp_ms: float):
        """Store the latest detection result and record its latency."""
        self.latest_result = result
        duration = time.monotonic() * 1000 - timestamp_ms
        self.measurements.append(duration)

    def detect(self, mp_image):
        """
        Send an image to the landmarker. The result arrives later in ``on_result``.

        Args:
            mp_image (mp.Image): The input image in MediaPipe format.
        """
        self.aspect = mp_image.width / mp_image.height
        # MediaPipe expects milliseconds and strictly increasing timestamps.
        # Same clock as on_result (time.monotonic), so the latency is correct.
        ts = time.monotonic_ns() // 1_000_000
        if ts <= self._last_ts:
            ts = self._last_ts + 1
        self._last_ts = ts
        if self.nb_frames == 0:
            self.time_start = time.monotonic() * 1000
        self.landmarker.detect_async(mp_image, ts)
        self.nb_frames += 1

    def get_hands(self):
        """
        Build the pitch and volume hands from the latest detection result.

        Returns:
            Hands: The pitch and volume hands; each is None if not detected.
        """
        result = self.latest_result
        if result is None or not result.hand_landmarks:
            return Hands(pitch=None, volume=None)

        pitch_hand = None
        volume_hand = None
        for idx, hand_landmarks in enumerate(result.hand_landmarks):
            hand_label = result.handedness[idx][0].category_name
            middle_finger_base = hand_landmarks[MIDDLE_FINGER_MCP_INDEX]
            is_fist, fingers_up = is_hand_closed(hand_landmarks, self.aspect)
            hand = Hand(
                x=middle_finger_base.x,
                y=middle_finger_base.y,
                is_fist=is_fist,
                how_many_fingers_up=fingers_up,
                thumb_direction=get_thumb_direction(hand_landmarks, self.aspect),
            )
            if hand_label == PITCH_HAND:
                pitch_hand = hand
            elif hand_label == VOLUME_HAND:
                volume_hand = hand
        return Hands(pitch=pitch_hand, volume=volume_hand)

    def close(self):
        self.landmarker.close()
