"""
Evaluate the synthesis of audio.AudioEngine offline (no sound card, no camera).

Usage (from the project folder):
    python evaluate_audio.py

Prints the pitch error over all playable notes, the time needed to reach a new
pitch or volume, the largest waveform step when the number of notes changes, and the
computation time of a block.
"""
import threading
import time

import numpy as np

from audio import BLOCK_SIZE, MAJOR_INTERVALS, AudioEngine
from config import NUM_ZONES
from notes import zone_to_frequency
from octave import MAX_OCTAVE_SHIFT, MIN_OCTAVE_SHIFT

SAMPLE_RATE = 48000
BLOCK_MS = 1000 * BLOCK_SIZE / SAMPLE_RATE


def make_engine(freq=440.0, volume=1.0, notes=1):
    """Build an engine without opening an audio stream."""
    engine = object.__new__(AudioEngine)
    engine._lock = threading.Lock()
    engine.sample_rate, engine.block_size = SAMPLE_RATE, BLOCK_SIZE
    engine._freq = engine._target_freq = freq
    engine._volume = engine._target_volume = volume
    engine._num_notes, engine._minor = notes, False
    engine._phases = np.zeros(len(MAJOR_INTERVALS))
    engine._gains = (np.arange(len(MAJOR_INTERVALS)) < notes).astype(float)
    return engine


def cents(freq, reference):
    return abs(1200 * np.log2(freq / reference))


def measure_frequency(signal):
    """Frequency of the spectral peak, refined by parabolic interpolation."""
    n = 1 << 19
    spectrum = np.abs(np.fft.rfft(signal * np.hanning(len(signal)), n))
    k = spectrum.argmax()
    a, b, c = np.log(spectrum[k - 1:k + 2])
    return (k + 0.5 * (a - c) / (a - 2 * b + c)) * SAMPLE_RATE / n


def pitch_error():
    errors = []
    for shift in range(MIN_OCTAVE_SHIFT, MAX_OCTAVE_SHIFT + 1):
        for zone in range(NUM_ZONES):
            freq = zone_to_frequency(zone, shift)
            engine = make_engine(freq)
            signal = np.concatenate([engine.render_block(BLOCK_SIZE) for _ in range(375)])
            errors.append(cents(measure_frequency(signal), freq))
    print(f"Pitch error over {len(errors)} notes: max {max(errors):.4f} cents")


def response_times():
    engine, blocks = make_engine(volume=0.0), 0
    engine.set_volume(1.0)
    while engine._volume < 0.9:
        engine.render_block(BLOCK_SIZE)
        blocks += 1
    print(f"Volume 0 -> 90 % of the target: {blocks * BLOCK_MS:.0f} ms")

    low, high = zone_to_frequency(0), zone_to_frequency(NUM_ZONES - 1)
    engine, blocks = make_engine(low), 0
    engine.set_frequency(high)
    while cents(engine._freq, high) > 5:
        engine.render_block(BLOCK_SIZE)
        blocks += 1
    print(f"Pitch C4 -> B4, within 5 cents: {blocks * BLOCK_MS:.0f} ms")


def waveform_jumps(trials=200):
    """Largest step between two samples when the number of notes changes (full volume)."""
    for before, after in [(1, 1), (3, 4), (1, 5), (1, 0), (5, 1)]:
        worst = 0.0
        for trial in range(trials):
            engine = make_engine(zone_to_frequency(0), notes=before)
            for _ in range(5 + trial):
                last = engine.render_block(BLOCK_SIZE)
            engine.set_notes(after)
            # 10 blocks (53 ms) contain the whole change
            signal = np.concatenate([last[-1:]] + [engine.render_block(BLOCK_SIZE) for _ in range(10)])
            worst = max(worst, np.abs(np.diff(signal)).max())
        print(f"Jump {before} -> {after} notes: {worst:.2f}")


def render_time(blocks=3000):
    engine, times = make_engine(notes=5), []
    for _ in range(blocks):
        start = time.perf_counter()
        engine.render_block(BLOCK_SIZE)
        times.append(1000 * (time.perf_counter() - start))
    print(f"Block of 5 notes: mean {np.mean(times):.2f} ms, 99th percentile "
          f"{np.percentile(times, 99):.2f} ms (available: {BLOCK_MS:.2f} ms)")


if __name__ == "__main__":
    pitch_error()
    response_times()
    waveform_jumps()
    render_time()
