"""Tạo câu thông báo từ các bản thu.

Ưu tiên lấy từ ngay trong câu đọc liền, vì ở đó các từ đã lướt vào nhau tự nhiên. Từ nào
không có trong câu đọc liền mới dùng bản đọc rời.
"""

import json
from functools import lru_cache
from pathlib import Path

import numpy as np

from .align import align_sentences, spectrum_levels
from .concat import Chunk, f0_near, join, level_at
from .lpc import analyse, synthesise
from .selection import Edge, Token, are_adjacent, select
from .units import SENTENCE_AMOUNTS, UNITS
from .vn_numbers import announcement_units
from .voice import DATA, load_voice, normalise
from .wavio import RATE, read_wav, wav_bytes

DEFAULT_PACE = 0.7  # từ đọc rời dài hơn trong câu, nên rút ngắn lại
UNIT_PACE = {       # so với nhịp chung: dưới 1 là đọc lướt, trên 1 là đọc chậm
    "ddax_nhaanj": 1.5,
    "muwowi": 0.6,
    "nghinf": 0.8,
    "trawm": 1.1,
    "ddoongf": 1.1,
}
PEAK = 0.9
CACHE_FILE = "ranh_gioi.json"


class MissingUnits(Exception):
    def __init__(self, units):
        self.units = units
        super().__init__("Chưa thu âm: " + ", ".join(UNITS[u] for u in units))


class Speaker:
    def __init__(self, data=DATA, exclude=()):
        """exclude: tên các câu không được dùng, để đánh giá trên câu chưa thấy."""
        self.data = Path(data)
        self.exclude = set(exclude)
        self.reload()

    def reload(self):
        """Bỏ giọng đang giữ; lần đọc kế tiếp sẽ nạp lại file ghi âm mới nhất."""
        self._voice = None
        self._tokens = None
        self.sources = {}  # tên nguồn -> (âm thanh, Analysis)
        self.edges = {}
        self.amount_wav = lru_cache(maxsize=64)(self._amount_wav)

    @property
    def voice(self):
        if self._voice is None:
            self._voice = load_voice(self.data)
        return self._voice

    @property
    def missing(self):
        have = {t.unit for t in self.tokens}
        return [u for u in UNITS if u not in have]

    # --- Kho giọng ---

    def alignment(self):
        """Ranh giới từ trong các câu đọc liền. Chỉ tính lại khi có bản thu thay đổi."""
        cache = self.data / CACHE_FILE
        stamp = sorted(
            [f"{path.name}:{path.stat().st_size}:{path.stat().st_mtime_ns}"
             for folder in ("tu", "cau") for path in (self.data / folder).glob("*.wav")]
        )
        if cache.is_file():
            saved = json.loads(cache.read_text(encoding="utf-8"))
            if saved["ban_thu"] == stamp:
                return saved
        result = align_sentences(self.data, self.voice, UNIT_PACE) | {"ban_thu": stamp}
        cache.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
        return result

    @property
    def tokens(self):
        if self._tokens is None:
            info = self.alignment()
            self.pace = info["nhip"] or DEFAULT_PACE
            tokens = []
            for name, bounds in info["cau"].items():
                if name in self.exclude:
                    continue
                units = announcement_units(SENTENCE_AMOUNTS[int(name[-2:]) - 1])
                for i, unit in enumerate(units):
                    before = units[i - 1] if i else None
                    after = units[i + 1] if i + 1 < len(units) else None
                    tokens.append(Token(unit, name, i, bounds[i], bounds[i + 1], before, after))
            for unit in self.voice:
                length = len(self._source(unit)[0])
                tokens.append(Token(unit, unit, 0, 0, length, None, None, isolated=True))
            self._tokens = tokens
        return self._tokens

    def _source(self, name):
        if name not in self.sources:
            if name in UNITS:
                stretch = self.pace * UNIT_PACE.get(name, 1.0)
                audio = synthesise(analyse(self.voice[name], RATE), "phan_du", stretch)
            else:
                audio = read_wav(self.data / "cau" / f"{name}.wav")
            audio = normalise(audio)
            self.sources[name] = (audio, analyse(audio, RATE))
        return self.sources[name]

    def _edge(self, name, position):
        key = (name, position)
        if key not in self.edges:
            audio, data = self._source(name)
            around = np.pad(audio, 400)[position : position + 800]
            f0 = f0_near(data, position, -1) or f0_near(data, position, 1)
            self.edges[key] = Edge(spectrum_levels(around).mean(axis=0), level_at(audio, position, RATE), f0)
        return self.edges[key]

    # --- Tạo câu ---

    def choose(self, units):
        """Các token được chọn cho dãy đơn vị."""
        missing = [u for u in dict.fromkeys(units) if u in self.missing]
        if missing:
            raise MissingUnits(missing)
        return select(units, self.tokens, self._edge)

    def say_units(self, units, mode="phan_du"):
        chunks = []
        previous = None
        for token in self.choose(units):
            if previous is not None and are_adjacent(previous, token):
                chunks[-1].stop = token.stop
            else:
                audio, data = self._source(token.source)
                chunks.append(Chunk(data, audio, token.start, token.stop))
            previous = token
        combined, pitch_scale = join(chunks)
        x = _fade(synthesise(combined, mode, f0_scale=pitch_scale))
        x = np.concatenate([np.zeros(int(0.15 * RATE)), x, np.zeros(int(0.2 * RATE))])
        return x * PEAK / max(np.abs(x).max(), 1e-9)

    def say_amount(self, amount, mode="phan_du"):
        return self.say_units(announcement_units(amount), mode)

    def _amount_wav(self, amount, mode="phan_du"):
        return wav_bytes(self.say_amount(amount, mode))


def _fade(x, seconds=0.02):
    """Vào và ra êm ở hai đầu câu."""
    n = min(int(seconds * RATE), len(x) // 2)
    ramp = np.linspace(0, 1, n)
    x = x.copy()
    x[:n] *= ramp
    x[len(x) - n :] *= ramp[::-1]
    return x
