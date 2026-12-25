"""Đọc, ghi WAV mono 16-bit và cắt khoảng lặng."""

import io
import wave

import numpy as np

RATE = 16000


def read_wav(source):
    """Trả về mẫu âm thanh trong khoảng [-1, 1). Chỉ nhận 16 kHz, mono, 16-bit."""
    with wave.open(source if hasattr(source, "read") else str(source), "rb") as wav:
        shape = (wav.getframerate(), wav.getnchannels(), wav.getsampwidth())
        frames = wav.readframes(wav.getnframes())
    if shape != (RATE, 1, 2):
        raise ValueError(f"cần 16000 Hz, mono, 16-bit; file là {shape[0]} Hz, {shape[1]} kênh, {8 * shape[2]}-bit")
    return np.frombuffer(frames[: len(frames) // 2 * 2], dtype="<i2") / 32768.0


def wav_bytes(samples):
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(RATE)
        wav.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())
    return buffer.getvalue()


def frame_levels(x, frame=RATE // 100):
    """Mức năng lượng (dB) của từng khung 10 ms."""
    count = len(x) // frame
    if count == 0:
        return np.array([])
    blocks = x[: count * frame].reshape(count, frame)
    return 10 * np.log10(np.mean(blocks**2, axis=1) + 1e-10)


def _band_levels(x, hop=RATE // 100, size=512, low=200, high=4000):
    """Mức năng lượng (dB) mỗi 10 ms, chỉ tính dải tần của tiếng nói để bớt ảnh hưởng của tiếng ù."""
    count = len(x) // hop
    if count == 0:
        return np.array([])
    padded = np.pad(x, size // 2)
    starts = np.arange(count) * hop + hop // 2
    frames = padded[starts[:, None] + np.arange(size)] * np.hanning(size)
    power = np.abs(np.fft.rfft(frames)) ** 2
    freqs = np.fft.rfftfreq(size, 1 / RATE)
    return 10 * np.log10(power[:, (freqs >= low) & (freqs <= high)].mean(axis=1) + 1e-10)


def _runs(active, max_gap):
    """Tách các khung 10 ms thành từng đoạn, mỗi đoạn không có khoảng trống quá max_gap giây."""
    return np.split(active, np.flatnonzero(np.diff(active) > max_gap * 100) + 1)


def speech_range(x, max_gap=0.12, margin=0.03):
    """Vị trí đầu và cuối của đoạn có tiếng nói, hoặc None nếu chỉ có im lặng.

    Tiếng động ngắn đứng riêng, như tiếng gõ phím, bị bỏ. Các đoạn còn lại cách nhau dưới
    max_gap giây được nối lại, rồi lấy đoạn mạnh nhất.
    """
    frame = RATE // 100
    levels = _band_levels(x, frame)
    if len(levels) == 0 or np.abs(x).max() < 0.01:
        return None
    noise, peak = np.percentile(levels, 10), levels.max()
    # Không vượt quá peak - 15, phòng khi tiếng nói chiếm gần hết file nên noise bị đo quá cao
    threshold = min(max(noise + max(10, 0.4 * (peak - noise)), peak - 40), peak - 15)
    active = np.flatnonzero(levels > threshold)
    if len(active) == 0:
        return None
    bursts = _runs(active, 0.12)
    active = np.concatenate([b for b in bursts if len(b) >= 6] or bursts)
    runs = _runs(active, max_gap)
    best = max(runs, key=lambda run: np.sum(10 ** (levels[run] / 10)))
    pad = int(margin * RATE)
    return max(0, best[0] * frame - pad), min(len(x), (best[-1] + 1) * frame + pad)


def trim(x, max_gap=0.12):
    span = speech_range(x, max_gap)
    return x[span[0] : span[1]] if span else x[:0]
