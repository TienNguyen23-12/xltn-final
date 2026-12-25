import tempfile
import unittest
from pathlib import Path

import numpy as np

from loa.align import refine_cuts
from loa.concat import Chunk, join
from loa.lpc import analyse, synthesise
from loa.pitch import track_pitch
from loa.selection import Token, target_cost
from loa.speaker import Speaker, _drop_bad_cuts, _equaliser, _group_sessions, _skip_pause
from loa.units import SENTENCE_AMOUNTS
from loa.vn_numbers import announcement_units
from loa.wavio import RATE, read_wav, speech_range, wav_bytes
from tests.helpers import recording, vowel, write_fake_sentence, write_fake_voice


def chunk(x, start, stop):
    return Chunk(analyse(x, RATE), x, start, stop)


def jump(x, position, half=0.01):
    """Chênh lệch độ lớn (dB) giữa hai bên một vị trí."""
    n = int(half * RATE)
    left, right = x[position - 3 * n : position - n], x[position + n : position + 3 * n]
    return abs(10 * np.log10(np.mean(right**2) / np.mean(left**2)))


class JoinTest(unittest.TestCase):
    def test_cut_and_rejoin_is_inaudible(self):
        """Cắt một âm làm đôi rồi nối lại thì phải ra gần đúng âm ban đầu."""
        x = vowel(150)
        a = chunk(x, 0, 3000)
        data, scale = join([a, Chunk(a.data, x, 3000, len(x))])
        y = synthesise(data, "phan_du", f0_scale=scale)
        self.assertEqual(len(y), len(x))
        self.assertGreater(np.corrcoef(x, y)[0, 1], 0.95)

    def test_level_meets(self):
        loud, soft = vowel(150), 0.5 * vowel(150)
        self.assertAlmostEqual(jump(np.concatenate([loud[:3200], soft[3200:]]), 3200), 6, delta=0.5)
        data, scale = join([chunk(loud, 0, 3200), chunk(soft, 3200, 6400)])
        self.assertLess(jump(synthesise(data, "phan_du", f0_scale=scale), 3200), 2.5)

    def test_pitch_meets(self):
        """Hai bên lệch 2,2 bán cung, sau khi nối thì pitch phải trượt dần chứ không nhảy."""
        data, scale = join([chunk(vowel(150), 0, 3200), chunk(vowel(170), 3200, 6400)])
        f0 = track_pitch(synthesise(data, "phan_du", f0_scale=scale), RATE, 80)[30:50]
        self.assertTrue((f0 > 0).all())
        self.assertLess(np.abs(12 * np.diff(np.log2(f0))).max(), 1.0)


class CutTest(unittest.TestCase):
    def test_nasal_is_not_left_on_previous_word(self):
        """Nguyên âm khép lại thành âm mũi lúc 0,2 s; vạch cắt đặt giữa âm mũi phải được dời về đó."""
        hum = np.convolve(vowel(150), np.hanning(40) / 20, mode="same")
        x = np.concatenate([vowel(150)[:3200], 0.15 * hum[3200:4800], vowel(150)[4800:]])
        self.assertAlmostEqual(refine_cuts(x, [0, 4000, 6400], ["hai", "muwowi"])[1] / RATE, 0.2, delta=0.02)
        # Trước phụ âm khác thì giữ nguyên
        self.assertEqual(refine_cuts(x, [0, 4000, 6400], ["hai", "trawm"])[1], 4000)

    def test_s_stays_with_its_word(self):
        """Âm s từ 0,2 đến 0,3 s; vạch cắt đặt sau nó phải được dời về trước nó."""
        hiss = np.diff(np.random.default_rng(1).standard_normal(1601)) * 0.05
        x = np.concatenate([vowel(150)[:3200], hiss, vowel(150)[:4000]])
        self.assertAlmostEqual(refine_cuts(x, [0, 4800, 8800], ["muwowi", "saus"])[1] / RATE, 0.2, delta=0.02)

    def test_key_click_is_not_speech(self):
        x = recording(vowel(150), silence=0.6)
        x[1600:1900] = 0.3  # tiếng gõ phím lúc 0,1 s
        self.assertAlmostEqual(speech_range(x, max_gap=0.8)[0] / RATE, 0.58, delta=0.04)

    def test_bad_cut_is_dropped_with_neighbours(self):
        good = [Token("nghinf", f"cau_{n}", 2, 0, 4000, "ba", "ddoongf") for n in range(4)]
        units = ["ddax_nhaanj", "ba", "nghinf", "ddoongf"]
        bad = [Token(u, "cau_9", i, 0, 1000 if u == "nghinf" else 4000, None, None) for i, u in enumerate(units)]
        self.assertEqual([t.unit for t in _drop_bad_cuts(good + bad) if t.source == "cau_9"], ["ddax_nhaanj"])

    def test_rerecorded_sentence_joins_the_right_session(self):
        """Câu 3 được thu lại ở buổi sau nên âm sắc giống các câu 19 trở đi."""
        old, new = np.zeros(24), np.linspace(-2, 2, 24)
        spectra = {f"cau_{n:02d}": old for n in range(1, 11)} | {f"cau_{n}": new for n in range(19, 29)}
        spectra["cau_03"] = new
        groups = _group_sessions(spectra)
        self.assertEqual((groups["cau_02"], groups["cau_03"], groups["cau_19"]), (0, 1, 1))

    def test_pause_before_word_is_skipped(self):
        x = recording(vowel(150), silence=0.2)
        x[800:900] += 0.02  # tiếng động lẻ lúc 0,05 s
        self.assertAlmostEqual(_skip_pause(x, 0, len(x)) / RATE, 0.17, delta=0.03)

    def test_equaliser_follows_gains(self):
        flat = _equaliser(np.zeros(24))
        self.assertAlmostEqual(np.abs(np.fft.rfft(flat, 1024))[100], 1, delta=0.01)
        louder = _equaliser(np.full(24, 6.0))
        self.assertAlmostEqual(20 * np.log10(np.abs(np.fft.rfft(louder, 1024))[100]), 6, delta=0.1)

    def test_blurred_nasals_are_avoided(self):
        """ "nghìn" thu sau "năm" còn dính âm m, nên không hợp để đặt sau "hai"."""
        after_m = Token("nghinf", "cau_06", 4, 0, 1, "nawm", "ddoongf")
        after_vowel = Token("nghinf", "cau_04", 3, 0, 1, "muwowi", "ddoongf")
        self.assertGreater(target_cost(after_m, "hai", "ddoongf"), target_cost(after_vowel, "hai", "ddoongf") + 1)
        self.assertEqual(target_cost(after_m, "nawm", "ddoongf"), 0)


class SentenceBankTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.data = Path(cls.folder.name)
        write_fake_voice(cls.data / "tu", takes=1)
        for number in (3, 8):
            write_fake_sentence(cls.data / "cau", number, announcement_units(SENTENCE_AMOUNTS[number - 1]))
        write_fake_sentence(cls.data / "cau", 4, announcement_units(SENTENCE_AMOUNTS[3]))
        noisy = cls.data / "cau" / "cau_04.wav"
        x = read_wav(noisy)
        noisy.write_bytes(wav_bytes(x + 0.06 * np.random.default_rng(1).standard_normal(len(x))))
        short = [u for u in announcement_units(SENTENCE_AMOUNTS[11]) if u != "lawm"]
        write_fake_sentence(cls.data / "cau", 12, short)
        cls.speaker = Speaker(cls.data)

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def test_boundaries(self):
        bounds = np.array(self.speaker.alignment()["cau"]["cau_08"]) / RATE
        expected = 0.3 + 0.2 * np.arange(len(bounds))
        self.assertLess(np.abs(bounds - expected)[1:-1].max(), 0.04)

    def test_sentence_with_missing_word_is_rejected(self):
        self.assertIn("cau_12", self.speaker.alignment()["loi"])
        self.assertNotIn("cau_12", {t.source for t in self.speaker.tokens})

    def test_noisy_sentence_is_rejected(self):
        self.assertIn("ồn", self.speaker.alignment()["loi"]["cau_04"])

    def test_recorded_sentence_is_used_whole(self):
        tokens = self.speaker.choose(announcement_units(SENTENCE_AMOUNTS[7]))
        self.assertEqual([t.source for t in tokens], ["cau_08"] * len(tokens))
        self.assertEqual([t.index for t in tokens], list(range(len(tokens))))

    def test_isolated_words_fill_the_gaps(self):
        tokens = self.speaker.choose(announcement_units(26_000))  # "sáu" chỉ có bản đọc rời
        self.assertEqual([t.unit for t in tokens if t.isolated], ["saus"])

    def test_excluded_sentence_is_not_used(self):
        speaker = Speaker(self.data, exclude=["cau_08"])
        self.assertNotIn("cau_08", {t.source for t in speaker.tokens})

    def test_alignment_is_cached_until_recordings_change(self):
        cache = self.data / "ranh_gioi.json"
        self.speaker.alignment()
        before = cache.stat().st_mtime_ns
        Speaker(self.data).alignment()
        self.assertEqual(cache.stat().st_mtime_ns, before)


if __name__ == "__main__":
    unittest.main()
