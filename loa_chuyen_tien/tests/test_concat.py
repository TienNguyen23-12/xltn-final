import tempfile
import unittest
from pathlib import Path

import numpy as np

from loa.concat import Chunk, join
from loa.lpc import analyse, synthesise
from loa.pitch import track_pitch
from loa.speaker import Speaker
from loa.units import SENTENCE_AMOUNTS
from loa.vn_numbers import announcement_units
from loa.wavio import RATE
from tests.helpers import vowel, write_fake_sentence, write_fake_voice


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


class SentenceBankTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.data = Path(cls.folder.name)
        write_fake_voice(cls.data / "tu", takes=1)
        for number in (3, 8):
            write_fake_sentence(cls.data / "cau", number, announcement_units(SENTENCE_AMOUNTS[number - 1]))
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
