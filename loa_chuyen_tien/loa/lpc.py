"""Phân tích và tổng hợp tiếng nói bằng dự đoán tuyến tính (LPC).

Mô hình nguồn - bộ lọc: tiếng nói = nguồn kích thích e[n] đi qua bộ lọc 1/A(z),
với A(z) = 1 + a1 z^-1 + ... + ap z^-p mô tả hình dạng khoang miệng.

Có hai cách tạo nguồn kích thích:
- "xung":    LPC cổ điển, dãy xung theo pitch cho âm hữu thanh, nhiễu trắng cho âm vô thanh.
- "phan_du": dùng phần dư thật e[n] = A(z) x[n], xếp lại theo pitch mới (PSOLA). Tự nhiên hơn.
"""

from dataclasses import dataclass

import numpy as np

from .pitch import track_pitch

ORDER = 18
PRE_EMPHASIS = 0.97
MODES = ("phan_du", "xung")


@dataclass
class Analysis:
    rate: int
    hop: int
    length: int
    reflection: np.ndarray  # hệ số phản xạ, (số khung, bậc)
    gain: np.ndarray        # độ lớn của phần dư trong từng khung
    f0: np.ndarray          # Hz, 0 là vô thanh
    residual: np.ndarray


def levinson(r, order):
    """Giải hệ Yule-Walker bằng Levinson-Durbin.

    r là tự tương quan của một khung, hoặc của nhiều khung (mỗi hàng một khung) để tính một lượt.
    Trả về (hệ số a với a[0] = 1, hệ số phản xạ k, năng lượng sai số).
    """
    r = np.asarray(r, dtype=float)
    a = np.zeros(r.shape[:-1] + (order + 1,))
    a[..., 0] = 1.0
    k = np.zeros(r.shape[:-1] + (order,))
    error = r[..., 0].copy()
    for i in range(order):
        usable = np.where(error > 0, error, np.inf)  # khung hỏng thì k = 0
        k[..., i] = -np.sum(a[..., : i + 1] * r[..., i + 1 : 0 : -1], axis=-1) / usable
        a[..., 1 : i + 2] += k[..., i, None] * a[..., i::-1]
        error = error * (1 - k[..., i] ** 2)
    return a, k, error


def reflection_to_lpc(k):
    """Đổi hệ số phản xạ sang hệ số a, cho một khung hoặc nhiều khung."""
    order = k.shape[-1]
    a = np.zeros(k.shape[:-1] + (order + 1,))
    a[..., 0] = 1.0
    for i in range(order):
        a[..., 1 : i + 2] += k[..., i, None] * a[..., i::-1]
    return a


def _pre_emphasis(x):
    return np.append(x[:1], x[1:] - PRE_EMPHASIS * x[:-1])


def _de_emphasis(x):
    y = np.empty(len(x))
    last = 0.0
    for i, value in enumerate(x):
        last = value + PRE_EMPHASIS * last
        y[i] = last
    return y


def analyse(x, rate, order=ORDER, window=0.025, hop=0.005):
    """Tính pitch, hệ số LPC, độ lớn và phần dư của cả đoạn tiếng nói."""
    x = np.asarray(x, dtype=float)
    hop = int(hop * rate)
    half = int(window * rate / 2)
    emphasised = _pre_emphasis(x)
    padded = np.pad(emphasised, half)
    hamming = np.hamming(2 * half)
    count = len(x) // hop + 1

    frames = padded[np.arange(count)[:, None] * hop + np.arange(2 * half)] * hamming
    r = np.stack([np.sum(frames[:, : 2 * half - m] * frames[:, m:], axis=1) for m in range(order + 1)], axis=1)
    r[:, 0] = r[:, 0] * (1 + 1e-6) + 1e-9  # giữ cho phép chia ổn định khi gần như im lặng
    a, reflection, error = levinson(r, order)
    gain = np.sqrt(np.maximum(error, 0) / np.sum(hamming**2))

    # Lọc nghịch A(z) để lấy phần dư
    history = np.concatenate([np.zeros(order), emphasised])
    residual = np.empty(len(x))
    for start in range(0, len(x), hop):
        stop = min(start + hop, len(x))
        residual[start:stop] = np.convolve(history[start : stop + order], a[start // hop], mode="valid")
    return Analysis(rate, hop, len(x), reflection, gain, track_pitch(x, rate, hop), residual)


def _at(values, position):
    """Nội suy tuyến tính giữa hai khung liền nhau."""
    position = min(max(position, 0), len(values) - 1)
    low = int(position)
    high = min(low + 1, len(values) - 1)
    return values[low] + (position - low) * (values[high] - values[low])


def _f0_at(f0, position):
    """F0 tại một vị trí; không nội suy qua ranh giới hữu thanh / vô thanh."""
    position = min(max(position, 0), len(f0) - 1)
    low, high = int(position), min(int(position) + 1, len(f0) - 1)
    if f0[low] > 0 and f0[high] > 0:
        return f0[low] + (position - low) * (f0[high] - f0[low])
    return f0[int(round(position))]


def _scale_at(f0_scale, position):
    """f0_scale là một số chung, hoặc mảng có một giá trị cho mỗi khung."""
    return f0_scale if np.isscalar(f0_scale) else _at(f0_scale, position)


def _pulse_noise_source(data, length, stretch, f0_scale, rng):
    source = np.zeros(length)
    next_pulse = 0.0
    for start in range(0, length, data.hop):
        stop = min(start + data.hop, length)
        position = start / stretch / data.hop
        gain = _at(data.gain, position)
        f0 = _f0_at(data.f0, position) * _scale_at(f0_scale, position)
        if f0 <= 0:
            source[start:stop] = gain * rng.standard_normal(stop - start)
            next_pulse = stop
            continue
        period = data.rate / f0
        next_pulse = max(next_pulse, start)
        while next_pulse < stop:
            source[int(next_pulse)] = gain * np.sqrt(period)
            next_pulse += period
    return source


def _pitch_marks(data):
    """Các mốc đặt vào đỉnh phần dư mỗi chu kỳ; âm vô thanh thì cách đều 5 ms."""
    r = data.residual
    polarity = 1.0 if np.sum(r**3) >= 0 else -1.0
    marks, position, was_voiced = [], 0, False
    while position < len(r):
        f0 = _f0_at(data.f0, position / data.hop)
        if f0 <= 0:
            marks.append(position)
            position += data.hop
            was_voiced = False
            continue
        period = data.rate / f0
        reach = 0.2 if was_voiced else 0.5
        low = max(int(position - reach * period), marks[-1] + 1 if marks else 0)
        high = min(int(position + reach * period) + 1, len(r))
        mark = low + int(np.argmax(polarity * r[low:high])) if high > low else position
        marks.append(mark)
        position = int(round(mark + period))
        was_voiced = True
    return np.array(marks)


def _residual_source(data, length, stretch, f0_scale):
    marks = _pitch_marks(data)
    source = np.zeros(length)
    if len(marks) < 2:
        return source
    out = marks[0] * stretch
    while out < length:
        i = int(np.argmin(np.abs(marks - out / stretch)))
        left = marks[i] - marks[i - 1] if i > 0 else marks[1] - marks[0]
        right = marks[i + 1] - marks[i] if i + 1 < len(marks) else left
        window = np.concatenate([
            0.5 - 0.5 * np.cos(np.pi * np.arange(left) / left),
            0.5 + 0.5 * np.cos(np.pi * np.arange(right) / right),
        ])
        at = int(round(out))
        src = np.arange(marks[i] - left, marks[i] + right)
        dst = np.arange(at - left, at + right)
        ok = (src >= 0) & (src < len(data.residual)) & (dst >= 0) & (dst < length)
        source[dst[ok]] += data.residual[src[ok]] * window[ok]
        position = marks[i] / data.hop
        out += right / _scale_at(f0_scale, position) if _f0_at(data.f0, position) > 0 else right
    return source


def _vocal_tract(source, data, stretch):
    """Cho nguồn kích thích đi qua 1/A(z), hệ số thay đổi theo thời gian."""
    order = data.reflection.shape[1]
    out = np.zeros(len(source) + order)
    for start in range(0, len(source), data.hop):
        a = reflection_to_lpc(_at(data.reflection, start / stretch / data.hop))
        feedback = a[:0:-1]
        for n in range(start, min(start + data.hop, len(source))):
            out[n + order] = source[n] - feedback.dot(out[n : n + order])
    return out[order:]


def synthesise(data, mode="phan_du", stretch=1.0, f0_scale=1.0, seed=0):
    """Tạo lại tiếng nói. stretch < 1 là nói nhanh hơn, f0_scale > 1 là giọng cao hơn.

    f0_scale có thể là mảng, mỗi khung một giá trị, để chỉ chỉnh pitch ở vài chỗ.
    """
    if mode not in MODES:
        raise ValueError(f"mode phải là một trong {MODES}")
    length = int(round(data.length * stretch))
    if mode == "xung":
        source = _pulse_noise_source(data, length, stretch, f0_scale, np.random.default_rng(seed))
    else:
        source = _residual_source(data, length, stretch, f0_scale)
    y = _de_emphasis(_vocal_tract(source, data, stretch))
    return y - y.mean() if length else y
