import unittest

import numpy as np
from scipy.signal import lfilter

import scripts_path
from pitch import PitchDetector
from wav_file import SAMPLE_RATE


class PitchDetectorTest(unittest.TestCase):
    FRAME = 480

    def setUp(self):
        self.detector = PitchDetector()

    def harmonic_frame(self, frequency):
        time = np.arange(self.FRAME) / SAMPLE_RATE
        return sum(0.3 / k * np.cos(2 * np.pi * k * frequency * time) for k in range(1, 6))

    def test_period_matches_known_frequencies(self):
        for frequency in (80, 120, 200, 320):
            with self.subTest(frequency=frequency):
                period = self.detector.find_period(self.harmonic_frame(frequency))
                self.assertAlmostEqual(SAMPLE_RATE / period, frequency, delta=0.03 * frequency)

    def test_strong_second_harmonic_does_not_hide_the_pitch(self):
        time = np.arange(self.FRAME) / SAMPLE_RATE
        vowel = 0.07 * np.cos(2 * np.pi * 180 * time) + 0.3 * np.cos(2 * np.pi * 360 * time)
        self.assertAlmostEqual(self.detector.find_period(vowel), SAMPLE_RATE / 180, delta=1)

    def test_noise_has_no_period(self):
        noise = np.random.default_rng(1).normal(0, 0.2, self.FRAME)
        self.assertEqual(self.detector.find_period(noise), 0)

    def test_ringing_consonant_has_no_period(self):
        noise = np.random.default_rng(1).normal(0, 0.05, 10 * self.FRAME)
        resonance, radius = 2 * np.pi * 1200 / SAMPLE_RATE, 0.99
        consonant = lfilter([1], [1, -2 * radius * np.cos(resonance), radius**2], noise)
        for frame in consonant.reshape(-1, self.FRAME):
            self.assertEqual(self.detector.find_period(frame), 0)

    def test_silence_has_no_period(self):
        self.assertEqual(self.detector.find_period(np.zeros(self.FRAME)), 0)

    def test_constant_offset_is_not_voice(self):
        self.assertEqual(self.detector.find_period(np.full(self.FRAME, 0.4)), 0)


if __name__ == "__main__":
    unittest.main()
