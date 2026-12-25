"""Âm thanh giả dùng cho kiểm thử, không phải giọng người."""

import numpy as np

from loa.units import UNITS
from loa.wavio import RATE, wav_bytes


def vowel(f0=150.0, seconds=0.4, formants=((700, 80), (1200, 90), (2600, 120))):
    """Nguyên âm giả: dãy xung đi qua các bộ cộng hưởng."""
    n = int(seconds * RATE)
    x = np.zeros(n)
    x[(np.arange(0, n * f0 / RATE) * RATE / f0).astype(int).clip(0, n - 1)] = 1.0
    for freq, width in formants:
        radius = np.exp(-np.pi * width / RATE)
        c1, c2 = 2 * radius * np.cos(2 * np.pi * freq / RATE), -(radius**2)
        y = np.zeros(n + 2)
        for i in range(n):
            y[i + 2] = x[i] + c1 * y[i + 1] + c2 * y[i]
        x = y[2:]
    fade = np.minimum(1, np.minimum(np.arange(n), np.arange(n)[::-1]) / (0.02 * RATE))
    return 0.5 * x / np.abs(x).max() * fade


def recording(sound, silence=0.3):
    rng = np.random.default_rng(1)
    pad = np.zeros(int(silence * RATE))
    x = np.concatenate([pad, sound, pad])
    return x + 1e-4 * rng.standard_normal(len(x))


def fake_word(unit, seconds=0.3):
    """Mỗi đơn vị là một nguyên âm khác nhau, để phép căn phân biệt được."""
    index = list(UNITS).index(unit)
    formants = ((300 + 100 * (index % 6), 80), (1000 + 230 * (index * 5 % 7), 90), (2900, 120))
    return vowel(140 + 2 * index, seconds, formants)


def write_fake_voice(folder, takes=2):
    folder.mkdir(parents=True, exist_ok=True)
    for unit in UNITS:
        for take in range(1, takes + 1):
            (folder / f"{unit}_{take:02d}.wav").write_bytes(wav_bytes(recording(fake_word(unit))))


def write_fake_sentence(folder, number, units, seconds=0.2):
    folder.mkdir(parents=True, exist_ok=True)
    sound = np.concatenate([fake_word(unit, seconds) for unit in units])
    (folder / f"cau_{number:02d}.wav").write_bytes(wav_bytes(recording(sound)))
