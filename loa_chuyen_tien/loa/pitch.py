"""Tìm cao độ (pitch, F0) bằng tự tương quan chuẩn hóa."""

import numpy as np

F0_MIN, F0_MAX = 70.0, 400.0


def frame_f0(frame, rate, threshold=0.5):
    """F0 của một khung (Hz), hoặc 0 nếu là âm vô thanh."""
    frame = frame - frame.mean()
    n = len(frame)
    low, high = int(rate / F0_MAX), min(int(rate / F0_MIN), n - 2)

    # r[k] = sum x[i] x[i+k], chia cho năng lượng của hai đoạn chồng nhau
    spectrum = np.fft.rfft(frame, 2 * n)
    r = np.fft.irfft(np.abs(spectrum) ** 2)[: high + 2]
    energy = np.concatenate([[0], np.cumsum(frame**2)])
    lags = np.arange(high + 2)
    scale = np.sqrt(energy[n - lags] * (energy[n] - energy[lags]))
    r = r / (scale + 1e-9)

    inside = r[low : high + 1]
    highest = inside.max()
    if highest < threshold:
        return 0.0
    # Chọn đỉnh sớm nhất gần bằng đỉnh cao nhất để không nhầm sang nửa cao độ
    is_peak = (inside >= 0.9 * highest) & (inside >= r[low - 1 : high]) & (inside >= r[low + 1 : high + 2])
    lag = low + int(is_peak.argmax() if is_peak.any() else inside.argmax())

    a, b, c = r[lag - 1], r[lag], r[lag + 1]
    curve = a - 2 * b + c
    shift = 0.5 * (a - c) / curve if curve < 0 else 0.0
    return rate / (lag + float(np.clip(shift, -0.5, 0.5)))


def track_pitch(x, rate, hop, window=0.04):
    """F0 cho từng khung, cách nhau hop mẫu."""
    half = int(window * rate / 2)
    padded = np.pad(x, half)
    count = len(x) // hop + 1
    frames = [padded[i * hop : i * hop + 2 * half] for i in range(count)]
    level = np.array([np.sqrt(np.mean(f**2)) for f in frames])
    loud = level > 0.03 * level.max()
    f0 = np.array([frame_f0(f, rate) if ok else 0.0 for f, ok in zip(frames, loud)])
    return _smooth(f0)


def _smooth(f0):
    """Lọc trung vị 5 khung để bỏ các giá trị nhảy lẻ."""
    padded = np.pad(f0, 2, mode="edge")
    return np.array([np.median(padded[i : i + 5]) for i in range(len(f0))])
