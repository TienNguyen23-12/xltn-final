"""Nạp file ghi âm, kiểm tra chất lượng và chọn bản đọc tốt nhất cho mỗi đơn vị."""

import json
import re
import wave
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .units import SENTENCE_AMOUNTS, UNITS
from .wavio import RATE, frame_levels, read_wav, speech_range

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
TARGET_RMS = 0.1  # mọi từ được đưa về cùng độ lớn
MIN_SNR = 30      # tiếng nói phải lớn hơn nền ít nhất chừng này dB

_UNIT_FILE = re.compile(r"^([a-z_]+)_(\d\d)$")
_SENTENCE_FILE = re.compile(r"^cau_(\d\d)$")


@dataclass
class Take:
    unit: str
    number: int
    samples: np.ndarray  # đã cắt khoảng lặng
    problems: list


def recording_path(name, data=DATA):
    """Đường dẫn cho một tên file hợp lệ như "mootj_03" hay "cau_12", ngược lại None."""
    sentence = _SENTENCE_FILE.match(name)
    if sentence:
        return data / "cau" / f"{name}.wav" if 1 <= int(sentence[1]) <= len(SENTENCE_AMOUNTS) else None
    unit = _UNIT_FILE.match(name)
    if unit and unit[1] in UNITS and int(unit[2]) >= 1:
        return data / "tu" / f"{name}.wav"
    return None


def inspect(x):
    """Trả về (đoạn có tiếng, danh sách vấn đề)."""
    if len(x) and np.abs(x).max() >= 0.99:
        problems = ["bị vỡ tiếng"]
    else:
        problems = []
    span = speech_range(x)
    if span is None:
        return x[:0], ["không có tiếng nói"]
    start, stop = span
    speech = x[start:stop]
    if np.abs(speech).max() < 0.05:
        problems.append("quá nhỏ")
    if len(speech) < 0.12 * RATE:
        problems.append("quá ngắn")
    if start == 0 or stop == len(x):
        problems.append("bị cắt đầu hoặc cuối")
    levels = frame_levels(x)
    if levels.max() - np.percentile(levels, 10) < MIN_SNR:
        problems.append("nền ồn")
    return speech, problems


def load_takes(folder):
    """{đơn vị: [Take, ...]} cho mọi file trong data/tu."""
    takes = {unit: [] for unit in UNITS}
    for path in sorted(Path(folder).glob("*.wav")):
        match = _UNIT_FILE.match(path.stem)
        if not match or match[1] not in UNITS:
            continue
        try:
            speech, problems = inspect(read_wav(path))
        except (ValueError, EOFError, wave.Error) as err:
            speech, problems = np.array([]), [str(err)]
        takes[match[1]].append(Take(match[1], int(match[2]), speech, problems))
    return takes


def choose_take(takes, preferred=None):
    """Lấy bản đã chỉ định trong chon.json; nếu không thì bản không lỗi, dài gần trung vị nhất."""
    usable = [t for t in takes if len(t.samples)]
    if not usable:
        return None
    for take in usable:
        if take.number == preferred:
            return take
    middle = np.median([len(t.samples) for t in usable])
    return min(usable, key=lambda t: (len(t.problems), abs(len(t.samples) - middle)))


def load_voice(data=DATA):
    """{đơn vị: mẫu âm thanh đã chuẩn hóa}. Đơn vị chưa thu thì không có trong kết quả."""
    choice_file = Path(data) / "chon.json"
    choices = json.loads(choice_file.read_text(encoding="utf-8")) if choice_file.is_file() else {}
    voice = {}
    for unit, takes in load_takes(Path(data) / "tu").items():
        take = choose_take(takes, choices.get(unit))
        if take:
            voice[unit] = normalise(take.samples)
    return voice


def normalise(x, rms=TARGET_RMS):
    """Chỉnh độ lớn theo phần có tiếng (bỏ qua các khung yếu)."""
    levels = frame_levels(x)
    if len(levels) == 0:
        return x
    loud = levels[levels > levels.max() - 20]
    return x * rms / np.sqrt(np.mean(10 ** (loud / 10)))
