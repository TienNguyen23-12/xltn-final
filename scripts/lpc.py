from dataclasses import dataclass

import numpy as np
from scipy.linalg import solve_toeplitz
from scipy.signal import correlate, lfilter, medfilt

from wav_file import SAMPLE_RATE

HOP = SAMPLE_RATE // 100
FRAME_LENGTH = 3 * HOP
PREEMPHASIS = 0.97


@dataclass(frozen=True)
class LpcFrame:
    coefficients: np.ndarray
    gain: float
    period: int


class LpcAnalyzer:
    PITCH_SMOOTHING = 5
    STABILITY_FLOOR = 1e-9
    STABILITY_MARGIN = 1.0001
    WINDOW = np.hamming(FRAME_LENGTH)

    def __init__(self, pitch_detector, order=18):
        self._pitch_detector = pitch_detector
        self._order = order

    def analyze(self, samples):
        emphasized = lfilter([1, -PREEMPHASIS], [1], samples)
        periods = [self._pitch_detector.find_period(frame) for frame in self._split(samples)]
        smoothed = medfilt(np.array(periods, dtype=float), self.PITCH_SMOOTHING)
        return [
            LpcFrame(*self._vocal_tract(frame), int(period))
            for frame, period in zip(self._split(emphasized), smoothed)
        ]

    def _split(self, samples):
        margin = (FRAME_LENGTH - HOP) // 2
        padded = np.pad(samples, (margin, FRAME_LENGTH))
        starts = range(0, len(samples) - HOP + 1, HOP)
        return [padded[start : start + FRAME_LENGTH] for start in starts]

    def _vocal_tract(self, frame):
        windowed = frame * self.WINDOW
        correlation = correlate(windowed, windowed)[FRAME_LENGTH - 1 :][: self._order + 1]
        correlation[0] = correlation[0] * self.STABILITY_MARGIN + self.STABILITY_FLOOR
        coefficients = solve_toeplitz(correlation[:-1], correlation[1:])
        residual_energy = correlation[0] - coefficients @ correlation[1:]
        gain = np.sqrt(max(residual_energy, 0) / np.sum(self.WINDOW**2))
        return coefficients, gain


class LpcSynthesizer:
    NOISE_SEED = 0

    def __init__(self, pitch_scale=1.0):
        self._pitch_scale = pitch_scale

    def synthesize(self, frames):
        noise = np.random.default_rng(self.NOISE_SEED)
        memory = np.zeros(len(frames[0].coefficients))
        next_pulse = 0.0
        segments = []
        for frame in frames:
            if frame.period:
                source, next_pulse = self._pulses(frame.period / self._pitch_scale, next_pulse)
            else:
                source, next_pulse = noise.standard_normal(HOP), 0.0
            vocal_tract = np.concatenate(([1], -frame.coefficients))
            segment, memory = lfilter([1], vocal_tract, frame.gain * source, zi=memory)
            segments.append(segment)
        return lfilter([1], [1, -PREEMPHASIS], np.concatenate(segments))

    @staticmethod
    def _pulses(period, first_pulse):
        candidates = first_pulse + period * np.arange(HOP)
        positions = candidates[candidates < HOP]
        source = np.zeros(HOP)
        source[positions.astype(int)] = np.sqrt(period)
        return source, candidates[len(positions)] - HOP
