# Personal report: gesture features and user test

## Scope

This report covers my part of POVa-Music: the gesture features built on top of the hand tracking (finger counting, chords, volume lock, major/minor mode, verification frames) and the informal user test that shaped them. The tracking latency is covered in the other team member's report; the audio engine and the hand tracker themselves are shared work and are only described where my features depend on them.

## Features and implementation

| Feature | Gesture | Implementation |
|---|---|---|
| Note from hand height | Pitch hand (left), height of the middle finger base | `get_zone_index(y)` splits the image into 12 bands; `zone_to_frequency` in `notes.py` gives `f = 440 * 2^((n - 9) / 12)`, C4 to B4 (261.6 to 493.9 Hz) |
| Chord size | Number of raised fingers of the pitch hand | `engine.set_notes(n)` plays the first *n* notes of a ninth chord (0 fingers = silence) |
| Volume lock | Fist on the volume hand | The volume variable is only updated while the hand is not a fist, so the last open-hand value is kept |
| Major / minor mode | Two fingers on the volume hand | Toggle on the rising edge only (previous count != 2, current count == 2); `engine.set_minor` |
| Verification frames | All finger counts | `StableValue` class in `gestures.py`, `STABLE_FRAMES = 3` in `config.py` |

### Details worth remembering

- **Finger counting.** A finger (other than the thumb) is raised if the distance tip-to-wrist divided by the distance wrist-to-middle-finger-base is above 1.0, so the test does not depend on how far the hand is from the camera. The thumb is raised if its tip is farther from the index base than its inner joint. A fist is simply zero raised fingers.
- **Chords.** One voice per note, summed and divided by the number of voices. Major 9th is `(0, 4, 7, 11, 14)` semitones above the root, minor 9th is `(0, 3, 7, 10, 14)`. Each extra finger adds the next chord tone.
- **Verification frames.** A new finger count is accepted only after being seen on 3 consecutive frames. The first count after a hand appears is accepted immediately (no delay when a hand enters the image), and the state is reset when the hand disappears. The number of notes and the mode toggle use the confirmed count; the volume follows the hand only if the raw count equals the confirmed one and is neither 0 (lock) nor 2 (mode gesture), so it stays frozen while a gesture change is pending.
- **What is not filtered.** The pitch zone has no verification frames, since this would delay every note.

## User test

**Conditions.** One user tested the application directly and freely, with no measurement. He was told no prior information other than he could make noise with his hands and control it various ways. He then was asked to explain everything he could find on functionnalities.

**Observations.**

- At first the user was very lost: it was not clear which hand does what, nor how height, finger count and the other gestures relate to the sound.
- After some time, by trial and error and without help, he worked out the whole set of gestures: pitch from height, number of notes from fingers, volume and its lock, and the mode toggle.
- He noticed that the major/minor toggle was sometimes triggered by accident (for example when moving the volume hand between shapes, which can pass through two fingers).

**What changed because of it.** The user suggested requiring a gesture to be seen on several consecutive frames before acting on it. This became the verification frames above.

## Limitations

- **One informal test.** The observations are indicative only and cannot be generalised.
- **Added delay.** 3 frames is about 100 ms at the nominal 30 FPS, but the other report measured the main loop at about 20 FPS, so in practice it is closer to 150 ms before a finger-count change takes effect.
- **Finger counting not measured.** Its accuracy (especially the thumb) has not been evaluated, and the latency measurements predate this feature, so its cost per frame is unknown.