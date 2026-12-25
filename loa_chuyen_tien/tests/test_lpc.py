import unittest

import numpy as np

from loa.lpc import MODES, analyse, levinson, reflection_to_lpc, synthesise
from loa.pitch import track_pitch
from loa.wavio import RATE, trim
from tests.helpers import recording, vowel


def voiced_median(x):
    f0 = track_pitch(x, RATE, 80)
    return np.median(f0[f0 > 0])


def peak_frequency(x, low, high):
    """Tần số mạnh nhất của đường bao phổ LPC trong khoảng [low, high]."""
    data = analyse(x, RATE)
    a = reflection_to_lpc(data.reflection[len(data.reflection) // 2])
    freqs = np.fft.rfftfreq(4096, 1 / RATE)
    envelope = 1 / np.abs(np.fft.rfft(a, 4096))
    inside = (freqs >= low) & (freqs <= high)
    return freqs[inside][envelope[inside].argmax()]


class LpcTest(unittest.TestCase):
    def test_levinson_solves_normal_equations(self):
        x = np.random.default_rng(0).standard_normal(400)
        r = np.array([np.dot(x[: 400 - m], x[m:]) for m in range(11)])
        a, k, error = levinson(r, 10)
        matrix = np.array([[r[abs(i - j)] for j in range(10)] for i in range(10)])
        np.testing.assert_allclose(a[1:], np.linalg.solve(matrix, -r[1:]), atol=1e-9)
        np.testing.assert_allclose(reflection_to_lpc(k), a, atol=1e-12)
        self.assertGreater(error, 0)

    def test_filter_is_stable(self):
        data = analyse(recording(vowel()), RATE)
        self.assertLess(np.abs(data.reflection).max(), 1)

    def test_pitch(self):
        for f0 in (90, 150, 240, 330):
            with self.subTest(f0):
                self.assertAlmostEqual(voiced_median(vowel(f0)), f0, delta=0.02 * f0)

    def test_noise_is_unvoiced(self):
        noise = np.random.default_rng(0).standard_normal(RATE // 2)
        self.assertLess(np.mean(track_pitch(noise, RATE, 80) > 0), 0.1)

    def test_formants_survive(self):
        x = vowel(120)
        for mode in MODES:
            y = synthesise(analyse(x, RATE), mode)
            for formant in (700, 1200, 2600):
                with self.subTest(mode=mode, formant=formant):
                    found = peak_frequency(y, formant - 200, formant + 200)
                    self.assertAlmostEqual(found, formant, delta=100)

    def test_residual_mode_reconstructs(self):
        """Không đổi pitch và tốc độ thì phải ra gần đúng âm gốc."""
        x = vowel(150)
        y = synthesise(analyse(x, RATE), "phan_du")
        self.assertGreater(np.corrcoef(x, y)[0, 1], 0.98)

    def test_pitch_and_time_scaling(self):
        x = vowel(150)
        for mode in MODES:
            with self.subTest(mode):
                y = synthesise(analyse(x, RATE), mode, stretch=0.8, f0_scale=1.2)
                self.assertAlmostEqual(len(y), 0.8 * len(x), delta=2)
                self.assertAlmostEqual(voiced_median(y), 180, delta=6)

    def test_trim(self):
        sound = vowel(seconds=0.4)
        x = recording(sound, silence=0.5)
        x[800:820] += 0.3  # tiếng gõ phím
        self.assertAlmostEqual(len(trim(x)) / RATE, 0.42, delta=0.06)
        self.assertEqual(len(trim(np.zeros(RATE))), 0)

    def test_trim_when_speech_fills_the_file(self):
        x = recording(vowel(seconds=2.0), silence=0.1)
        self.assertAlmostEqual(len(trim(x)) / RATE, 2.0, delta=0.1)


if __name__ == "__main__":
    unittest.main()
