import tempfile
import unittest
from pathlib import Path

import numpy as np
from scipy.signal import lfilter

import scripts_path
from lpc import HOP, LpcAnalyzer, LpcSynthesizer
from pitch import PitchDetector
from synthesize import DigitSpeaker, DigitVoice, SilenceTrimmer
from wav_file import SAMPLE_RATE, WavError, WavFile


def spoken_digit(frequency, speech_seconds=0.4, silence_seconds=0.7):
    pulses = np.zeros(int(SAMPLE_RATE * speech_seconds))
    pulses[:: SAMPLE_RATE // frequency] = 0.3
    silence = np.zeros(int(SAMPLE_RATE * silence_seconds))
    speech = np.concatenate((silence, lfilter([1], [1, -1.3, 0.8], pulses), silence))
    room_noise = np.random.default_rng(1).normal(0, 0.12 * speech.std(), len(speech))
    return speech + room_noise


class DigitSpeakerTest(unittest.TestCase):
    FREQUENCIES = {1: 100, 2: 200}

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for digit, frequency in self.FREQUENCIES.items():
            WavFile(Path(tmp.name) / f"0{digit}_00.wav").write(spoken_digit(frequency))
        self.voice = DigitVoice(Path(tmp.name), SilenceTrimmer(), LpcAnalyzer(PitchDetector()))
        self.speaker = DigitSpeaker(self.voice, LpcSynthesizer())

    def test_room_noise_around_digit_is_removed(self):
        seconds = len(self.voice.frames(1)) * HOP / SAMPLE_RATE
        margins = 0.1
        self.assertAlmostEqual(seconds, 0.4 + margins, delta=0.05)

    def test_digits_are_spoken_in_order(self):
        speech = self.speaker.speak("21")
        periods = [frame.period for frame in LpcAnalyzer(PitchDetector()).analyze(speech)]
        half = len(periods) // 2
        for part, frequency in ((periods[:half], 200), (periods[half:], 100)):
            heard = SAMPLE_RATE / np.median([period for period in part if period])
            self.assertAlmostEqual(heard, frequency, delta=6)

    def test_speech_never_clips(self):
        self.assertAlmostEqual(np.abs(self.speaker.speak("12")).max(), DigitSpeaker.PEAK)

    def test_text_that_is_not_digits_is_rejected(self):
        for text in ("", "1a", "1 2", "-1", "²", "١"):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, "chữ số"):
                self.speaker.speak(text)

    def test_missing_recording_is_reported(self):
        with self.assertRaisesRegex(WavError, "thiếu file"):
            self.speaker.speak("3")


if __name__ == "__main__":
    unittest.main()
