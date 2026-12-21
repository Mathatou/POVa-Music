"""Real-time audio engine: synthesizes a note or a chord and streams it with sounddevice."""
import threading

import numpy as np
import sounddevice as sd

SAMPLE_RATE = 44100
BLOCK_SIZE = 256          # samples per callback (~5.8 ms at 44.1 kHz)
MAJOR_CHORD = (0, 4, 7)   # semitones above the root: root, major third, fifth
SMOOTHING = 0.15          # fraction of the gap closed per block (avoids clicks)
USE_WASAPI = True         # Windows only: much lower latency than the default MME host API


def find_output_device(use_wasapi=USE_WASAPI):
    """Return the default output device of WASAPI (Windows) if available, else None (system default)."""
    if not use_wasapi:
        return None
    for api in sd.query_hostapis():
        if "WASAPI" in api["name"] and api["default_output_device"] >= 0:
            return api["default_output_device"]
    return None


class AudioEngine:
    def __init__(self, sample_rate=None, block_size=BLOCK_SIZE, use_wasapi=USE_WASAPI):
        device = find_output_device(use_wasapi)
        # WASAPI (shared mode) only accepts the device's own sample rate
        if sample_rate is None:
            sample_rate = sd.query_devices(device, "output")["default_samplerate"]
        self.sample_rate = sample_rate
        self.block_size = block_size
        self._lock = threading.Lock()
        # Targets set by the main loop
        self._target_freq = 440.0
        self._target_volume = 0.0
        self._chord = False
        # Current values used by the audio thread (smoothed toward the targets)
        self._freq = 440.0
        self._volume = 0.0
        self._phases = np.zeros(len(MAJOR_CHORD))  # one phase per voice
        self.stream = sd.OutputStream(
            device=device,
            samplerate=sample_rate,
            blocksize=block_size,
            channels=1,
            dtype="float32",
            latency="low",
            callback=self._callback,
        )

    # --- API called by main.py ---------------------------------------------
    def describe(self):
        """Host API, device, and latencies (ms), for the latency report."""
        dev = sd.query_devices(self.stream.device)
        api = sd.query_hostapis(dev["hostapi"])["name"]
        block_ms = 1000 * self.block_size / self.sample_rate
        return {
            "host_api": api,
            "device": dev["name"],
            "sample_rate": self.sample_rate,
            "block_ms": block_ms,
            "output_latency_ms": 1000 * self.stream.latency,
        }

    def start(self):
        self.stream.start()

    def stop(self):
        self.stream.stop()
        self.stream.close()

    def set_frequency(self, hz):
        with self._lock:
            self._target_freq = float(hz)

    def set_volume(self, volume):
        """volume between 0 (silent) and 1 (max)."""
        with self._lock:
            self._target_volume = float(np.clip(volume, 0.0, 1.0))

    def set_chord(self, chord):
        with self._lock:
            self._chord = bool(chord)

    def silence(self):
        self.set_volume(0.0)

    # --- Audio thread -------------------------------------------------------
    def render_block(self, frames):
        """Generate `frames` samples. Separated from the callback so it can be tested without a sound card."""
        with self._lock:
            target_freq, target_volume, chord = self._target_freq, self._target_volume, self._chord

        # Linear ramp inside the block from the old value to the new one
        new_freq = self._freq + (target_freq - self._freq) * SMOOTHING * 4
        new_volume = self._volume + (target_volume - self._volume) * SMOOTHING
        freqs_root = np.linspace(self._freq, new_freq, frames, endpoint=False)
        volumes = np.linspace(self._volume, new_volume, frames, endpoint=False)
        self._freq, self._volume = new_freq, new_volume

        intervals = MAJOR_CHORD if chord else MAJOR_CHORD[:1]
        out = np.zeros(frames)
        for i, semitones in enumerate(intervals):
            freqs = freqs_root * 2 ** (semitones / 12)
            # Phase accumulation keeps the wave continuous between blocks
            phase = self._phases[i] + np.cumsum(2 * np.pi * freqs / self.sample_rate)
            out += np.sin(phase)
            self._phases[i] = phase[-1] % (2 * np.pi)
        out /= len(intervals)  # keep the chord in [-1, 1]
        return (out * volumes).astype(np.float32)

    def _callback(self, outdata, frames, time_info, status):
        if status:
            print(status)
        outdata[:, 0] = self.render_block(frames)


if __name__ == "__main__":
    # Quick test without the camera: plays a C major scale, then a chord.
    # Run "python audio.py mme" to compare with the default Windows host API.
    import sys
    import time
    from notes import zone_to_frequency

    engine = AudioEngine(use_wasapi="mme" not in sys.argv)
    engine.start()
    engine.set_volume(0.5)
    for key, value in engine.describe().items():
        print(f"{key}: {value:.1f}" if isinstance(value, float) else f"{key}: {value}")
    for zone in [0, 2, 4, 5, 7, 9, 11]:
        engine.set_frequency(zone_to_frequency(zone))
        time.sleep(0.4)
    engine.set_frequency(zone_to_frequency(0))
    engine.set_chord(True)
    time.sleep(1.5)
    engine.silence()
    time.sleep(0.3)
    engine.stop()
