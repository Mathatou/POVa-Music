import os
import time

import cv2 as cv
import mediapipe as mp

from audio import AudioEngine
from config import DEBUG_MODE
from display import draw_current_note, draw_mode, draw_overlay
from notes import zone_to_frequency
from octave import OctaveControl
from measurements import MEASURES_DIR, delete_measurement_files, statistics, write_data_to_csv
from tracking import HandTracker
from zones import get_zone_index


def render_camera():
    """
    Capture video from the camera, detect hands, and display the video with hand landmarks.

    The HandTracker detects hands in real time. In debug mode, the overlay shows the
    zones, the hands and the current note. Keys: 'q' quits, 'd' toggles debug mode,
    'x' deletes the measurement files.
    """
    debug = DEBUG_MODE
    measure_mode = False  # set to True by hand to save latency measurements on exit
    cap = cv.VideoCapture(0)
    if not cap.isOpened():
        print("Cannot open camera")
        return

    tracker = HandTracker()
    octave = OctaveControl()
    engine = AudioEngine()
    engine.start()

    volume = 0.5
    minor = False
    prev_volume_fingers = None   # finger count of the volume hand on the previous frame
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("Can't receive frame (stream end?). Exiting ...")
                break

            # MediaPipe expects RGB, OpenCV captures BGR.
            rgb_frame = cv.cvtColor(frame, cv.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
            tracker.detect(mp_image)
            hands = tracker.get_hands()

            volume_fingers = hands.volume.how_many_fingers_up if hands.volume else None
            if volume_fingers == 2 and prev_volume_fingers != 2:   # gesture just started
                minor = not minor
                engine.set_minor(minor)
                print(f"Mode: {'minor' if minor else 'major'}")
            prev_volume_fingers = volume_fingers

            pitch_zone = get_zone_index(hands.pitch.y) if hands.pitch else None
            volume_zone = get_zone_index(hands.volume.y) if hands.volume else None

            # Thumb up / down of the volume hand shifts the octave by one step
            octave_shift = octave.update(hands.volume.thumb_direction if hands.volume else 0)

            # Audio: pitch hand -> note (or chord if fist), volume hand -> amplitude (top = loud)
            if hands.pitch is not None:
                engine.set_frequency(zone_to_frequency(pitch_zone))
                engine.set_notes(hands.pitch.how_many_fingers_up)
                if hands.volume is not None and not hands.volume.is_fist:
                    volume = 1 - hands.volume.y   # only updated while the volume hand is open
                engine.set_volume(volume)
            else:
                engine.silence()

            frame = cv.flip(frame, 1)  # mirror view for the user
            if debug:
                draw_overlay(frame, hands, pitch_zone, volume_zone)
                draw_current_note(frame, pitch_zone, octave_shift)
                draw_mode(frame, minor)
            cv.imshow("MusicGen", frame)

            key = cv.waitKey(1)
            if key == ord("q"):
                break
            if key == ord("d"):
                debug = not debug
                print(f"Debug mode: {debug}")
            if key == ord("x"):
                delete_measurement_files()
                measure_mode = False
                print("All files in measures folder deleted and none will be added.")
    finally:
        engine.stop()
        cap.release()
        if measure_mode:
            duration_s = (time.monotonic() * 1000 - tracker.time_start) / 1000
            print(f"Total duration: {duration_s:.2f} s")
            print(f"Number of frames: {tracker.nb_frames}")
            os.makedirs(MEASURES_DIR, exist_ok=True)
            write_data_to_csv(
                [{"duration_ms": d} for d in tracker.measurements],
                os.path.join(MEASURES_DIR, "hand_landmarker_durations.csv"),
            )
            statistics(tracker.measurements, tracker.nb_frames, duration_s)
        tracker.close()
        cv.destroyAllWindows()


def main():
    render_camera()


if __name__ == "__main__":
    main()
