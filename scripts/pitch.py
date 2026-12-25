import numpy as np
from scipy.signal import correlate, find_peaks

from wav_file import SAMPLE_RATE


class PitchDetector:
    SHORTEST_PERIOD = SAMPLE_RATE // 350
    LONGEST_PERIOD = SAMPLE_RATE // 70
    VOICED_SIMILARITY = 0.45
    SILENCE_RMS = 0.0015
    OCTAVE_TOLERANCE = 0.85

    def find_period(self, frame):
        centered = frame - frame.mean()
        if centered.std() < self.SILENCE_RMS:
            return 0
        similarity = self._similarity_by_lag(centered)
        lags, _ = find_peaks(similarity[: self.LONGEST_PERIOD + 1], height=self.VOICED_SIMILARITY)
        pitch_lags = lags[lags >= self.SHORTEST_PERIOD]
        if len(pitch_lags) == 0:
            return 0
        strongest = similarity[pitch_lags].max()
        if similarity[lags].max() > strongest:
            return 0
        return int(pitch_lags[similarity[pitch_lags] >= self.OCTAVE_TOLERANCE * strongest][0])

    @staticmethod
    def _similarity_by_lag(centered):
        size = len(centered)
        correlation = correlate(centered, centered)[size - 1 :]
        overlap = 1 - np.arange(size) / size
        return correlation / (correlation[0] * overlap)
