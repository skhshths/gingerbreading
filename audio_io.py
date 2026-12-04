"""Microphone recording and speaker playback (USB audio via sounddevice)."""
import io
import wave

import numpy as np
import sounddevice as sd


def list_devices():
    print(sd.query_devices())


def find_device(name, kind):
    """Return the index of the first device whose name contains `name`.
    kind is "input" or "output". None means system default."""
    if name is None:
        return None
    for i, dev in enumerate(sd.query_devices()):
        if name.lower() in dev["name"].lower() and dev[f"max_{kind}_channels"] > 0:
            return i
    raise RuntimeError(
        f"No {kind} device matching {name!r}. Run: python santa.py --list-devices"
    )


class Recorder:
    """Records mono audio between start() and stop(), at the mic's native rate.
    Cheap USB mics often only support one sample rate, so we never force one."""

    def __init__(self, device=None, gain=1.0):
        self.device = device
        self.gain = gain
        self.rate = int(sd.query_devices(device, "input")["default_samplerate"])
        self._chunks = []
        self._stream = None

    def _callback(self, indata, frames, time_info, status):
        if status:
            print(f"[mic] {status}")
        self._chunks.append(indata.copy())

    def start(self):
        self._chunks = []
        self._stream = sd.InputStream(
            device=self.device, samplerate=self.rate, channels=1,
            dtype="float32", callback=self._callback,
        )
        self._stream.start()

    def stop(self):
        """Stop recording; return a 1-D float32 array in the range -1..1."""
        self._stream.stop()
        self._stream.close()
        self._stream = None
        if not self._chunks:
            return np.zeros(0, dtype=np.float32)
        audio = np.concatenate(self._chunks).flatten()
        return np.clip(audio * self.gain, -1.0, 1.0)


def resample(audio, src_rate, dst_rate):
    """Simple linear-interpolation resampler; good enough for speech."""
    if src_rate == dst_rate or len(audio) == 0:
        return audio
    n_out = int(round(len(audio) * dst_rate / src_rate))
    x_old = np.arange(len(audio))
    x_new = np.linspace(0, len(audio) - 1, n_out)
    return np.interp(x_new, x_old, audio).astype(np.float32)


def play(audio, rate, device=None):
    """Play mono float32 audio and block until finished.
    Converts to the speaker's native rate and copies to both channels."""
    info = sd.query_devices(device, "output")
    out_rate = int(info["default_samplerate"])
    audio = resample(audio, rate, out_rate)
    if info["max_output_channels"] >= 2:
        audio = np.column_stack([audio, audio])  # mono -> left + right
    sd.play(audio, out_rate, device=device)
    sd.wait()


def to_wav_bytes(audio, rate):
    """float32 mono -> 16-bit WAV file in memory (what speech-to-text APIs want)."""
    pcm = (np.clip(audio, -1, 1) * 32767).astype(np.int16)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm.tobytes())
    return buf.getvalue()


def pcm16_to_float(data):
    """Raw 16-bit little-endian PCM bytes -> float32 array."""
    return np.frombuffer(data, dtype="<i2").astype(np.float32) / 32768.0
