import wave

import numpy as np


def square_wave(level=8000, rate=16000, seconds=1.0):
    return np.array([level, -level] * int(rate * seconds / 2), dtype="<i2")


def write_pcm(path, samples, rate=16000):
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(samples.tobytes())
