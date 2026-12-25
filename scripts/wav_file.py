import wave
from pathlib import Path

import numpy as np

SAMPLE_RATE = 16000
CHANNELS = 1
SAMPLE_WIDTH = 2
FULL_SCALE = 32768


class WavError(Exception):
    pass


class WavFile:
    def __init__(self, path):
        self._path = Path(path)

    def read(self):
        if not self._path.is_file():
            raise WavError("thiếu file")
        try:
            with wave.open(str(self._path), "rb") as wav:
                layout = wav.getframerate(), wav.getnchannels(), wav.getsampwidth()
                frames = wav.readframes(wav.getnframes())
        except (wave.Error, EOFError) as error:
            raise WavError(f"không đọc được ({error})") from error
        self._require_supported(*layout)
        return np.frombuffer(frames, dtype="<i2", count=len(frames) // SAMPLE_WIDTH) / FULL_SCALE

    def write(self, samples):
        pcm = np.clip(np.round(samples * FULL_SCALE), -FULL_SCALE, FULL_SCALE - 1).astype("<i2")
        with wave.open(str(self._path), "wb") as wav:
            wav.setnchannels(CHANNELS)
            wav.setsampwidth(SAMPLE_WIDTH)
            wav.setframerate(SAMPLE_RATE)
            wav.writeframes(pcm.tobytes())

    @staticmethod
    def _require_supported(rate, channels, width):
        if (rate, channels, width) != (SAMPLE_RATE, CHANNELS, SAMPLE_WIDTH):
            raise WavError(
                f"sai định dạng: {rate} Hz, {channels} kênh, {8 * width}-bit"
                f" (cần {SAMPLE_RATE} Hz, mono, 16-bit)"
            )
