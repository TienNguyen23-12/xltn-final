import unittest

import numpy as np
from scipy.signal import lfilter

import scripts_path
from lpc import HOP, PREEMPHASIS, LpcAnalyzer, LpcFrame, LpcSynthesizer
from pitch import PitchDetector
from wav_file import SAMPLE_RATE


def voiced_signal(frequency, seconds=0.5):
    pulses = np.zeros(int(SAMPLE_RATE * seconds))
    pulses[:: SAMPLE_RATE // frequency] = 1
    return 0.3 * lfilter([1], [1, -1.3, 0.8], pulses)


def undo_deemphasis(samples):
    return lfilter([1, -PREEMPHASIS], [1], samples)


def median_frequency(samples):
    periods = [frame.period for frame in LpcAnalyzer(PitchDetector()).analyze(samples)]
    return SAMPLE_RATE / np.median([period for period in periods if period])


class LpcAnalyzerTest(unittest.TestCase):
    def test_recovers_known_vocal_tract_filter(self):
        noise = np.random.default_rng(1).normal(0, 0.05, SAMPLE_RATE)
        samples = lfilter([1], np.polymul([1, -1.3, 0.8], [1, -0.97]), noise)
        frames = LpcAnalyzer(PitchDetector(), order=2).analyze(samples)
        average = np.mean([frame.coefficients for frame in frames], axis=0)
        np.testing.assert_allclose(average, [1.3, -0.8], atol=0.05)

    def test_one_frame_per_hop(self):
        frames = LpcAnalyzer(PitchDetector()).analyze(np.zeros(10 * HOP + 5))
        self.assertEqual(len(frames), 10)

    def test_isolated_pitch_mistake_is_smoothed(self):
        class StumblingDetector:
            periods = iter([100, 100, 100, 50, 100, 100, 100])

            def find_period(self, frame):
                return next(self.periods)

        frames = LpcAnalyzer(StumblingDetector()).analyze(np.zeros(7 * HOP))
        self.assertEqual([frame.period for frame in frames][1:-1], [100] * 5)


class LpcSynthesizerTest(unittest.TestCase):
    def setUp(self):
        self.original = voiced_signal(125)
        self.frames = LpcAnalyzer(PitchDetector()).analyze(self.original)

    def test_keeps_length_pitch_and_loudness(self):
        rebuilt = LpcSynthesizer().synthesize(self.frames)
        self.assertEqual(len(rebuilt), len(self.original))
        self.assertAlmostEqual(median_frequency(rebuilt), 125, delta=3)
        self.assertAlmostEqual(rebuilt.std() / self.original.std(), 1, delta=0.3)

    def test_pitch_scale_changes_pitch_but_not_length(self):
        for scale in (0.8, 1.5):
            with self.subTest(scale=scale):
                rebuilt = LpcSynthesizer(pitch_scale=scale).synthesize(self.frames)
                self.assertEqual(len(rebuilt), len(self.original))
                self.assertAlmostEqual(median_frequency(rebuilt), 125 * scale, delta=5)

    def test_pulse_on_frame_boundary_moves_to_next_frame(self):
        frames = [LpcFrame(np.zeros(2), gain=1.0, period=period) for period in (138, 140, 140)]
        source = undo_deemphasis(LpcSynthesizer(pitch_scale=1.3).synthesize(frames))
        np.testing.assert_allclose(np.flatnonzero(source > 1), [0, 106, 212, 320, 427], atol=1)

    def test_unvoiced_frames_become_noise(self):
        frames = [LpcFrame(np.zeros(2), gain=0.1, period=0)] * 50
        source = undo_deemphasis(LpcSynthesizer().synthesize(frames))
        self.assertEqual(PitchDetector().find_period(source[:480]), 0)
        self.assertAlmostEqual(source.std(), 0.1, delta=0.01)


if __name__ == "__main__":
    unittest.main()
