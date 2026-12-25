"""Tạo câu thông báo từ các bản thu.

Ưu tiên lấy từ ngay trong câu đọc liền, vì ở đó các từ đã lướt vào nhau tự nhiên. Từ nào
không có trong câu đọc liền mới dùng bản đọc rời.
"""

import json
from functools import lru_cache
from pathlib import Path

import numpy as np

from .align import CENTRES, align_sentences, spectrum_levels
from .concat import Chunk, f0_near, join, level_at
from .lpc import analyse, synthesise
from .pitch import track_pitch
from .selection import Edge, Token, are_adjacent, select
from .units import FIRST_SESSION, SENTENCE_AMOUNTS, UNITS
from .vn_numbers import announcement_units
from .voice import DATA, load_voice, normalise
from .wavio import RATE, frame_levels, read_wav, wav_bytes

DEFAULT_PACE = 0.7  # từ đọc rời dài hơn trong câu, nên rút ngắn lại
UNIT_PACE = {       # so với nhịp chung: dưới 1 là đọc lướt, trên 1 là đọc chậm
    "ddax_nhaanj": 1.5,
    "muwowi": 0.6,
    "nghinf": 0.8,
    "trawm": 1.1,
    "ddoongf": 1.1,
}
PEAK = 0.9
MIN_LENGTH = 0.5   # ngắn hơn nửa độ dài thường gặp thì coi như cắt nhầm
MAX_EQ = 9.0       # dB
CACHE_FILE = "ranh_gioi.json"
CUT_VERSION = 7  # tăng lên khi đổi cách tìm ranh giới, để bỏ kết quả đã lưu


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
        self._sessions = None
        self._session_of = {}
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
        """Ranh giới từ trong các câu đọc liền. Chỉ tính lại khi bản thu hoặc cách cắt thay đổi."""
        cache = self.data / CACHE_FILE
        stamp = sorted(
            [f"{path.name}:{path.stat().st_size}:{path.stat().st_mtime_ns}"
             for folder in ("tu", "cau") for path in (self.data / folder).glob("*.wav")]
        )
        if cache.is_file():
            saved = json.loads(cache.read_text(encoding="utf-8"))
            if saved["ban_thu"] == stamp and saved.get("cach_cat") == CUT_VERSION:
                return saved
        result = align_sentences(self.data, self.voice, UNIT_PACE)
        result |= {"ban_thu": stamp, "cach_cat": CUT_VERSION}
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
                session = self._session(name)
                audio = read_wav(self.data / "cau" / f"{name}.wav")
                for i, unit in enumerate(units):
                    before = units[i - 1] if i else None
                    after = units[i + 1] if i + 1 < len(units) else None
                    start = bounds[i]
                    if before == "ddax_nhaanj" and unit != "saus":  # âm s nhỏ, dễ bị coi là im lặng
                        start = _skip_pause(audio, start, bounds[i + 1])
                    tokens.append(Token(unit, name, i, start, bounds[i + 1], before, after, session=session))
            tokens = _drop_bad_cuts(tokens)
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
                audio = np.convolve(read_wav(self.data / "cau" / f"{name}.wav"), self.sessions[self._session(name)][1], "same")
            audio = normalise(audio)
            self.sources[name] = (audio, analyse(audio, RATE))
        return self.sources[name]

    @property
    def sessions(self):
        """Mỗi buổi thu: (pitch trung vị, bộ lọc đưa âm sắc về giống buổi đầu)."""
        if self._sessions is None:
            spectra, f0 = {}, {}
            for name, bounds in self.alignment()["cau"].items():
                x = normalise(read_wav(self.data / "cau" / f"{name}.wav")[bounds[0] : bounds[-1]])
                levels = spectrum_levels(x)
                energy = np.exp(levels).sum(axis=1)
                spectra[name] = levels[energy > np.median(energy)].mean(axis=0)
                f0[name] = track_pitch(x, RATE, RATE // 100)
            self._session_of = _group_sessions(spectra)
            groups = [[n for n in spectra if self._session_of[n] == k] for k in (0, 1)]
            pitch = []
            for names in groups:
                voiced = np.concatenate([f0[n][f0[n] > 0] for n in names] or [[]])
                pitch.append(float(np.median(voiced)) if len(voiced) else 1.0)
            flat = np.array([1.0])
            second = flat
            if groups[1]:
                first_mean, second_mean = (np.mean([spectra[n] for n in names], axis=0) for names in groups)
                second = _equaliser((first_mean - second_mean) * 10 / np.log(10))
            self._sessions = [(pitch[0], flat), (pitch[1], second)]
        return self._sessions

    def _session(self, name):
        """Buổi thu (0 hoặc 1) của một nguồn. Từ đọc rời thuộc buổi đầu."""
        return self._session_of.get(name, 0) if self.sessions else 0

    def _edge(self, name, position):
        key = (name, position)
        if key not in self.edges:
            audio, data = self._source(name)
            around = np.pad(audio, 400)[position : position + 800]
            f0 = (f0_near(data, position, -1) or f0_near(data, position, 1)) / self.sessions[self._session(name)][0]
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
        tokens = self.choose(units)
        lengths = np.bincount([t.session for t in tokens], [t.stop - t.start for t in tokens], 2)
        pitches = np.array([pitch for pitch, _ in self.sessions])
        # Câu lấy từ cả hai buổi thu thì đưa giọng về một độ cao chung
        common = np.exp(np.average(np.log(pitches), weights=lengths))
        for token in tokens:
            if previous is not None and are_adjacent(previous, token):
                chunks[-1].stop = token.stop
            else:
                audio, data = self._source(token.source)
                chunks.append(Chunk(data, audio, token.start, token.stop, common / pitches[token.session]))
            previous = token
        combined, pitch_scale = join(chunks)
        x = _fade(synthesise(combined, mode, f0_scale=pitch_scale))
        x = np.concatenate([np.zeros(int(0.15 * RATE)), x, np.zeros(int(0.2 * RATE))])
        return x * PEAK / max(np.abs(x).max(), 1e-9)

    def say_amount(self, amount, mode="phan_du"):
        return self.say_units(announcement_units(amount), mode)

    def _amount_wav(self, amount, mode="phan_du"):
        return wav_bytes(self.say_amount(amount, mode))


def _group_sessions(spectra):
    """Chia các câu theo buổi thu: {tên câu: 0 hoặc 1}.

    Bắt đầu từ số thứ tự câu, rồi xếp lại từng câu vào buổi có âm sắc gần hơn, vì có thể
    một câu của buổi đầu đã được thu lại sau này.
    """
    guess = {name: int(int(name[-2:]) > FIRST_SESSION) for name in spectra}
    groups = [[spectra[n] for n in spectra if guess[n] == k] for k in (0, 1)]
    if min(map(len, groups)) < 5:  # ít câu quá thì khác biệt là do nội dung, không phải do micro
        return dict.fromkeys(spectra, 0)
    centres = [np.mean(group, axis=0) for group in groups]
    return {n: int(np.argmin([np.sum((s - c) ** 2) for c in centres])) for n, s in spectra.items()}


def _skip_pause(audio, start, stop, margin=0.04):
    """Bỏ khoảng nghỉ sau "đã nhận" ở đầu một từ, để khi đem từ đó ghép chỗ khác không bị hở.

    Đọc nguyên cụm "đã nhận ..." thì không bị ảnh hưởng, vì say_units lấy liền cả đoạn.
    """
    levels = frame_levels(audio[start:stop])
    if len(levels) < 5:
        return start
    loud = levels > np.percentile(levels, 20) + 6
    steady = np.convolve(loud, np.ones(5), "valid") >= 5  # tiếng động lẻ không kéo dài 50 ms
    voice = int(steady.argmax()) if steady.any() else 0
    return start + max(0, int(voice * RATE / 100 - margin * RATE))


def _drop_bad_cuts(tokens):
    """Bỏ các từ ngắn bất thường, cùng hai từ cạnh nó vì chúng đã lấn sang nhau."""
    lengths = {}
    for t in tokens:
        lengths.setdefault(t.unit, []).append(t.stop - t.start)
    bad = {
        (t.source, t.index + side)
        for t in tokens if t.stop - t.start < MIN_LENGTH * np.median(lengths[t.unit])
        for side in (-1, 0, 1)
    }
    return [t for t in tokens if (t.source, t.index) not in bad]


def _equaliser(gains, taps=511):
    """Bộ lọc FIR pha tuyến tính có độ khuếch đại (dB) cho trước tại các dải mel."""
    smooth = np.convolve(np.pad(gains, 1, mode="edge"), [0.25, 0.5, 0.25], mode="valid")
    freqs = np.fft.rfftfreq(1024, 1 / RATE)
    response = 10 ** (np.interp(freqs, CENTRES, np.clip(smooth, -MAX_EQ, MAX_EQ)) / 20)
    return np.roll(np.fft.irfft(response), taps // 2)[:taps] * np.hanning(taps)


def _fade(x, seconds=0.02):
    """Vào và ra êm ở hai đầu câu."""
    n = min(int(seconds * RATE), len(x) // 2)
    ramp = np.linspace(0, 1, n)
    x = x.copy()
    x[:n] *= ramp
    x[len(x) - n :] *= ramp[::-1]
    return x
