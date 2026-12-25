"""Tìm ranh giới từng từ trong các câu đọc liền.

Câu đã biết trước nội dung, nên chỉ cần ghép tạm các từ đọc rời theo đúng thứ tự rồi
căn câu ghép đó với câu thật bằng quy hoạch động (DTW).
"""

from pathlib import Path

import numpy as np

from .lpc import analyse, synthesise
from .units import ENDS_WITH_U, FINALS, SENTENCE_AMOUNTS, SONORANT_INITIALS, UNITS
from .vn_numbers import announcement_units
from .wavio import RATE, frame_levels, read_wav, speech_range

HOP = RATE // 200  # 5 ms
SIZE = 400
MAX_PAUSE = 0.8    # có người nghỉ khá lâu sau "đã nhận"
MIN_SNR = 15       # tiếng nói phải lớn hơn nền chừng này dB, nếu không thì chữ nghe không rõ
MIN_WORD = 0.08    # từ ngắn hơn 80 ms coi như không được đọc


def _mel(freq):
    return 2595 * np.log10(1 + freq / 700)


_EDGES = np.linspace(_mel(100), _mel(7000), 26)
CENTRES = 700 * (10 ** (_EDGES[1:-1] / 2595) - 1)  # tần số giữa của từng dải (Hz)


def spectrum_levels(x):
    """Log năng lượng theo 24 dải mel, mỗi 5 ms một khung."""
    count = len(x) // HOP
    padded = np.pad(x, SIZE // 2)
    frames = padded[np.arange(count)[:, None] * HOP + np.arange(SIZE)] * np.hanning(SIZE)
    power = np.abs(np.fft.rfft(frames, 512)) ** 2

    distance = np.abs(_mel(np.fft.rfftfreq(512, 1 / RATE)) - _EDGES[1:-1, None])
    bank = np.maximum(0, 1 - distance / (_EDGES[1] - _EDGES[0]))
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
    start, stop = speech_range(sentence, max_gap=MAX_PAUSE)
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


def refine_cuts(sentence, bounds, units):
    """Dời vạch cắt ở hai kiểu ranh giới mà chỗ âm nhỏ nhất không phải là ranh giới thật.

    - Nguyên âm rồi tới m, n, l, ngh: chỗ nhỏ nhất nằm giữa phụ âm, làm "hai" trong "hai mươi"
      nghe thành "hai m-". Cắt lúc miệng vừa khép, tức là lúc dải 1,5-4,5 kHz tụt mạnh nhất.
      Âm u cuối "sáu", "triệu" tắt dần và chỉ mạnh ở dưới 1,4 kHz, nên chờ dải này tắt gần hết.
    - Trước "sáu": chỗ nhỏ nhất nằm giữa âm s và nguyên âm. Cắt lúc tiếng xì (trên 4,5 kHz) bắt đầu.
    """
    levels = spectrum_levels(sentence)
    formants = levels[:, (CENTRES > 1400) & (CENTRES < 4700)].mean(axis=1)
    rounded = levels[:, (CENTRES > 450) & (CENTRES < 1400)].mean(axis=1)
    hiss = levels[:, CENTRES > 4500].mean(axis=1)
    result = list(bounds)
    for i in range(1, len(units)):
        old, first = bounds[i] // HOP, result[i - 1] // HOP + 10
        if units[i - 1] in ENDS_WITH_U and units[i] in SONORANT_INITIALS:
            near = np.arange(max(first, old - 20), min(old + 8, len(levels)))
            floor = near[int(rounded[near].argmin())]
            before = np.arange(max(first, floor - 40), floor + 1)
            limit = rounded[floor] + 0.3 * (rounded[before].max() - rounded[floor])
            result[i] = int(before[rounded[before] >= limit][-1] + 1) * HOP
        elif units[i - 1] in FINALS["nguyen_am"] and units[i] in SONORANT_INITIALS:
            near = range(max(first, old - 20, 4), min(old + 13, len(levels) - 4))
            drops = [formants[t - 4 : t].mean() - formants[t : t + 4].mean() for t in near]
            if drops and max(drops) > 0:
                result[i] = near[int(np.argmax(drops))] * HOP
        elif units[i] == "saus":
            near = np.arange(max(first, old - 40), min(old + 20, len(levels)))
            peak = near[int(hiss[near].argmax())]
            before = np.arange(max(first, peak - 40), peak + 1)
            limit = hiss[before].min() + 0.3 * (hiss[peak] - hiss[before].min())
            quiet = before[hiss[before] < limit]
            if len(quiet):
                result[i] = int(quiet[-1] + 1) * HOP
    return result


def _snr(x, start, stop):
    """Tiếng nói lớn hơn nền bao nhiêu dB."""
    levels = frame_levels(x)
    frame = RATE // 100
    return np.percentile(levels[start // frame : stop // frame], 90) - np.percentile(levels, 8)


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
        span = speech_range(x, max_gap=MAX_PAUSE)
        isolated = sum(len(words[u]) * unit_pace.get(u, 1.0) for u in units)
        pace = (span[1] - span[0]) / isolated if span else 0
        if not 0.4 <= pace <= 1.5:
            result["loi"][name] = "độ dài không khớp nội dung"
            del sentences[name]
        elif _snr(x, *span) < MIN_SNR:
            result["loi"][name] = "nền quá ồn, chữ nghe không rõ"
            del sentences[name]
        else:
            paces.append(pace)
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
            result["cau"][name] = refine_cuts(x, bounds, units)
    return result
