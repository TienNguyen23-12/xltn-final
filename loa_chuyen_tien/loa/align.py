"""Tìm ranh giới từng từ trong các câu đọc liền.

Câu đã biết trước nội dung, nên chỉ cần ghép tạm các từ đọc rời theo đúng thứ tự rồi
căn câu ghép đó với câu thật bằng quy hoạch động (DTW).
"""

from pathlib import Path

import numpy as np

from .lpc import analyse, synthesise
from .units import SENTENCE_AMOUNTS, UNITS
from .vn_numbers import announcement_units
from .wavio import RATE, read_wav, speech_range

HOP = RATE // 200  # 5 ms
SIZE = 400
MIN_WORD = 0.08    # từ ngắn hơn 80 ms coi như không được đọc


def spectrum_levels(x):
    """Log năng lượng theo 24 dải mel, mỗi 5 ms một khung."""
    count = len(x) // HOP
    padded = np.pad(x, SIZE // 2)
    frames = padded[np.arange(count)[:, None] * HOP + np.arange(SIZE)] * np.hanning(SIZE)
    power = np.abs(np.fft.rfft(frames, 512)) ** 2

    def mel(freq):
        return 2595 * np.log10(1 + freq / 700)

    edges = np.linspace(mel(100), mel(7000), 26)
    centres, width = edges[1:-1], edges[1] - edges[0]
    bank = np.maximum(0, 1 - np.abs(mel(np.fft.rfftfreq(512, 1 / RATE)) - centres[:, None]) / width)
    levels = np.log(power @ bank.T + 1e-8)
    return np.maximum(levels, levels.max() - 9)


def _match(reference, target):
    """Với mỗi khung của câu ghép, tìm khung tương ứng trong câu thật."""
    distance = np.sqrt(((reference[:, None] - target[None]) ** 2).sum(axis=2))
    rows, cols = distance.shape
    cost = np.full((rows, cols), np.inf)
    step = np.zeros((rows, cols), dtype=np.int8)
    cost[0, 0] = distance[0, 0]
    for i in range(1, rows):
        # Đi tiếp 0, 1, 2 hoặc 3 khung trong câu thật
        options = np.full((4, cols), np.inf)
        for skip in range(4):
            options[skip, skip:] = cost[i - 1, : cols - skip] + (0.0, 0.0, 0.3, 0.8)[skip]
        step[i] = options.argmin(axis=0)
        cost[i] = options.min(axis=0) + distance[i]
    path = np.zeros(rows, dtype=int)
    path[-1] = cols - 1
    for i in range(rows - 1, 0, -1):
        path[i - 1] = path[i] - step[i, path[i]]
    return path


def find_boundaries(sentence, words):
    """Vị trí (mẫu) bắt đầu từng từ và điểm kết thúc câu.

    words: danh sách đoạn âm thanh của từng từ, đã chỉnh độ dài gần với khi nói liền.
    """
    start, stop = speech_range(sentence, max_gap=0.5)
    target = spectrum_levels(sentence[start:stop])
    reference = [spectrum_levels(word) for word in words]
    ends = np.cumsum([len(r) for r in reference])[:-1]
    stacked = np.concatenate(reference)
    path = _match(stacked - stacked.mean(axis=0), target - target.mean(axis=0))

    # Dời ranh giới tới chỗ yếu nhất gần đó: chỗ nối ở nơi âm nhỏ thì khó nghe thấy nhất
    energy = 10 * np.log10(np.exp(target).sum(axis=1))
    bounds = [0]
    for end in ends:
        guess = path[end]
        near = np.arange(max(bounds[-1] + 10, guess - 9), min(len(target), guess + 10))
        if len(near) == 0:
            near = np.array([bounds[-1] + 10])
        near = near[near < len(target)]
        score = energy[near] + 0.25 * np.abs(near - guess)
        bounds.append(int(near[score.argmin()]))
    return [int(start + b * HOP) for b in bounds] + [int(stop)]


def align_sentences(data, words, unit_pace):
    """Căn mọi câu đã thu.

    words: {đơn vị: đoạn đọc rời}. Trả về {"nhip": tốc độ nói liền so với đọc rời,
    "cau": {tên câu: ranh giới}, "loi": {tên câu: lý do không dùng}}.
    """
    result = {"nhip": None, "cau": {}, "loi": {}}
    sentences = {}
    for number, amount in enumerate(SENTENCE_AMOUNTS, start=1):
        path = Path(data) / "cau" / f"cau_{number:02d}.wav"
        units = announcement_units(amount)
        if path.is_file() and all(unit in words for unit in units):
            sentences[path.stem] = (read_wav(path), units)

    paces = []
    for name, (x, units) in list(sentences.items()):
        span = speech_range(x, max_gap=0.5)
        isolated = sum(len(words[u]) * unit_pace.get(u, 1.0) for u in units)
        pace = (span[1] - span[0]) / isolated if span else 0
        if 0.4 <= pace <= 1.5:
            paces.append(pace)
        else:
            result["loi"][name] = "độ dài không khớp nội dung"
            del sentences[name]
    if not paces:
        return result
    result["nhip"] = round(float(np.median(paces)), 3)

    shortened = {
        unit: synthesise(analyse(x, RATE), "phan_du", result["nhip"] * unit_pace.get(unit, 1.0))
        for unit, x in words.items()
    }
    for name, (x, units) in sentences.items():
        bounds = find_boundaries(x, [shortened[u] for u in units])
        lengths = np.diff(bounds) / RATE
        if lengths.min() < MIN_WORD:
            word = UNITS[units[int(lengths.argmin())]]
            result["loi"][name] = f"có vẻ đọc thiếu chữ '{word}'"
        else:
            result["cau"][name] = bounds
    return result
