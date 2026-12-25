"""Nối các đoạn giọng trong miền LPC để không nghe thấy chỗ ghép.

Tại mỗi chỗ nối:
1. dời đoạn sau vài mili giây để xung thanh quản hai bên trùng nhau;
2. trộn dần phần dư của hai đoạn;
3. nội suy hệ số phản xạ, tức là cho hình dạng khoang miệng chuyển dần;
4. kéo pitch và độ lớn hai bên về gặp nhau ở giữa.
"""

from dataclasses import dataclass

import numpy as np

from .lpc import Analysis, _at, _f0_at

RESIDUAL_FADE = 0.010  # nửa độ rộng vùng trộn phần dư (giây)
FILTER_FADE = 0.025    # nửa độ rộng vùng nội suy bộ lọc
MATCH_SPAN = 0.080     # pitch và độ lớn được chỉnh dần trong khoảng này
MAX_PITCH_STEP = 4.0   # bán cung
MAX_LEVEL_STEP = 8.0   # dB
SILENCE_DB = -45.0


@dataclass
class Chunk:
    """Một đoạn liền trong nguồn, từ start đến stop (mẫu)."""

    data: Analysis
    audio: np.ndarray
    start: int
    stop: int
    pitch: float = 1.0  # hệ số nâng hay hạ giọng của cả đoạn


def level_at(audio, position, rate, half=0.012):
    half = int(half * rate)
    part = audio[max(0, position - half) : position + half]
    return 10 * np.log10(np.mean(part**2) + 1e-10) if len(part) else -100.0


def f0_near(data, position, side):
    """Pitch trung vị trong 30 ms ở một bên vị trí cắt (side = -1 hoặc +1), 0 nếu vô thanh."""
    frame = position // data.hop
    span = int(0.03 * data.rate / data.hop)
    part = data.f0[max(0, frame - span) : frame + 1] if side < 0 else data.f0[frame : frame + span + 1]
    voiced = part[part > 0]
    return float(np.median(voiced)) if len(voiced) >= 3 else 0.0


def _best_shift(a, b, rate):
    """Dời điểm bắt đầu của b để xung thanh quản hai bên trùng nhau.

    So trên đường bao phần dư chứ không trên dạng sóng: dạng sóng còn có dao động cộng
    hưởng của khoang miệng, dễ khớp nhầm và để lại hai xung sát nhau.
    """
    f0 = f0_near(a.data, a.stop, -1)
    if not f0 or not f0_near(b.data, b.start, 1):
        return 0
    half, reach = int(0.012 * rate), int(0.5 * rate / f0)
    window = np.hanning(2 * half)
    left = _pulse_envelope(a.data.residual, a.stop - half, a.stop + half) * window
    right = _pulse_envelope(b.data.residual, b.start - half - reach, b.start + half + reach)
    scores = [
        np.dot(left, right[i : i + 2 * half]) / (np.linalg.norm(right[i : i + 2 * half] * window) + 1e-9)
        for i in range(2 * reach + 1)
    ]
    return int(np.argmax(scores)) - reach


def _pulse_envelope(residual, start, stop, width=17):
    """|phần dư| làm mượt khoảng 1 ms, bỏ mức trung bình."""
    pad = width // 2
    smooth = np.convolve(np.abs(_slice(residual, start - pad, stop + pad)), np.hanning(width), mode="valid")
    return smooth - smooth.mean()


def _slice(x, start, stop):
    """Như x[start:stop] nhưng bù 0 khi vượt ra ngoài."""
    out = np.zeros(stop - start)
    low, high = max(start, 0), min(stop, len(x))
    if high > low:
        out[low - start : high - start] = x[low:high]
    return out


def _rise(n, centre, half):
    """Đi từ 0 lên 1 theo nửa chu kỳ cosin quanh centre."""
    t = np.clip((n - centre) / (2 * half) + 0.5, 0, 1)
    return 0.5 - 0.5 * np.cos(np.pi * t)


def join(chunks):
    """Ghép các Chunk thành một Analysis duy nhất.

    Trả về (Analysis, hệ số pitch cho từng khung) để đưa thẳng vào synthesise().
    """
    rate, hop = chunks[0].data.rate, chunks[0].data.hop
    starts = [chunks[0].start]
    for a, b in zip(chunks, chunks[1:]):
        starts.append(b.start + _best_shift(a, b, rate))
    lengths = [c.stop - s for c, s in zip(chunks, starts)]
    offsets = np.concatenate([[0], np.cumsum(lengths)]).astype(int)  # vị trí chỗ nối trong câu mới
    total = int(offsets[-1])
    frames = np.arange(total // hop + 1) * hop

    # Mức chỉnh ở hai bên mỗi chỗ nối: một nửa cho đoạn trước, một nửa cho đoạn sau
    pitch_steps, level_steps = [0.0], [0.0]
    for a, b, start in zip(chunks, chunks[1:], starts[1:]):
        fa, fb = f0_near(a.data, a.stop, -1), f0_near(b.data, start, 1)
        step = 12 * np.log2(fb * b.pitch / (fa * a.pitch)) if fa and fb else 0.0
        pitch_steps.append(float(np.clip(step, -MAX_PITCH_STEP, MAX_PITCH_STEP)))
        la, lb = level_at(a.audio, a.stop, rate), level_at(b.audio, start, rate)
        quiet = la < SILENCE_DB or lb < SILENCE_DB
        level_steps.append(0.0 if quiet else float(np.clip(lb - la, -MAX_LEVEL_STEP, MAX_LEVEL_STEP)))
    pitch_steps.append(0.0)
    level_steps.append(0.0)

    order = chunks[0].data.reflection.shape[1]
    residual = np.zeros(total)
    reflection = np.zeros((len(frames), order))
    log_gain = np.zeros(len(frames))
    f0 = np.zeros(len(frames))
    pitch_scale = np.ones(len(frames))
    last = len(chunks) - 1

    for i, (chunk, start) in enumerate(zip(chunks, starts)):
        data = chunk.data
        begin, end = offsets[i], offsets[i + 1]

        def weight(n, half):
            w = np.ones(len(n))
            if i > 0:
                w *= _rise(n, begin, half * rate)
            if i < last:
                w *= 1 - _rise(n, end, half * rate)
            return w

        def correction(n, steps):
            """Mỗi bên chỉnh nửa bước tại chỗ nối, rồi giảm dần về 0 khi đi vào trong đoạn."""
            span = MATCH_SPAN * rate
            head = -steps[i] / 2 * np.clip(1 - (n - begin) / span, 0, 1)
            tail = steps[i + 1] / 2 * np.clip(1 - (end - n) / span, 0, 1)
            return head + tail

        fade = int(RESIDUAL_FADE * rate)
        n = np.arange(max(0, begin - fade), min(total, end + fade))
        part = _slice(data.residual, start + n[0] - begin, start + n[-1] - begin + 1)
        residual[n] += part * weight(n, RESIDUAL_FADE) * 10 ** (correction(n, level_steps) / 20)

        w = weight(frames, FILTER_FADE)
        semitones = correction(frames, pitch_steps)
        gains = correction(frames, level_steps)
        for j in np.flatnonzero(w > 0):
            position = (start + frames[j] - begin) / hop
            reflection[j] += w[j] * _at(data.reflection, position)
            log_gain[j] += w[j] * (np.log(_at(data.gain, position) + 1e-9) + gains[j] * np.log(10) / 20)
            if begin <= frames[j] < end or (i == last and frames[j] == end):
                f0[j] = _f0_at(data.f0, position)
                pitch_scale[j] = chunk.pitch * 2 ** (semitones[j] / 12)

    return Analysis(rate, hop, total, reflection, np.exp(log_gain), f0, residual), pitch_scale
