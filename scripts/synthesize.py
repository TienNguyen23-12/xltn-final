#!/usr/bin/env python3
import argparse
import logging
import re
import sys
from pathlib import Path

import numpy as np
from scipy.signal import medfilt

from lpc import LpcAnalyzer, LpcSynthesizer
from pitch import PitchDetector
from wav_file import SAMPLE_RATE, WavError, WavFile

WAV_DIR = Path(__file__).resolve().parent.parent / "digit_vn" / "wav"

logger = logging.getLogger("synthesize")


class SilenceTrimmer:
    BLOCK = SAMPLE_RATE // 100
    SMOOTHING = 9
    SPEECH_RISE = 0.1
    MARGIN = 5

    def trim(self, samples):
        blocks = samples[: len(samples) // self.BLOCK * self.BLOCK].reshape(-1, self.BLOCK)
        loudness = medfilt(blocks.std(axis=1), self.SMOOTHING)
        room_noise = np.median(loudness)
        threshold = room_noise + self.SPEECH_RISE * (loudness.max() - room_noise)
        quiet = np.flatnonzero(loudness <= threshold)
        loudest = loudness.argmax()
        first = quiet[quiet < loudest].max(initial=0) - self.MARGIN
        last = quiet[quiet > loudest].min(initial=len(blocks)) + self.MARGIN
        return blocks[max(first, 0) : last].ravel()


class DigitVoice:
    TAKE = "00"

    def __init__(self, wav_dir, trimmer, analyzer):
        self._wav_dir = wav_dir
        self._trimmer = trimmer
        self._analyzer = analyzer

    def frames(self, digit):
        recording = WavFile(self._wav_dir / f"{digit:02d}_{self.TAKE}.wav").read()
        frames = self._analyzer.analyze(self._trimmer.trim(recording))
        periods = [frame.period for frame in frames if frame.period]
        pitch = SAMPLE_RATE / np.median(periods) if periods else 0
        logger.info("Số %d: %d khung, %d hữu thanh, pitch %.0f Hz", digit, len(frames), len(periods), pitch)
        return frames


class DigitSpeaker:
    PEAK = 0.8
    PAUSE = np.zeros(int(0.12 * SAMPLE_RATE))

    def __init__(self, voice, synthesizer):
        self._voice = voice
        self._synthesizer = synthesizer

    def speak(self, text):
        if not re.fullmatch("[0-9]+", text):
            raise ValueError(f"Chỉ đọc được chuỗi chữ số 0-9, nhận được: '{text}'")
        spoken = {digit: self._speak_digit(int(digit)) for digit in sorted(set(text))}
        parts = [part for digit in text for part in (spoken[digit], self.PAUSE)]
        return np.concatenate(parts[:-1])

    def _speak_digit(self, digit):
        speech = self._synthesizer.synthesize(self._voice.frames(digit))
        return self.PEAK * speech / np.abs(speech).max()


def pitch_scale(value):
    scale = float(value)
    if not 0.5 <= scale <= 2.0:
        raise argparse.ArgumentTypeError("phải nằm trong khoảng 0.5 đến 2.0")
    return scale


def main():
    parser = argparse.ArgumentParser(description="Tổng hợp chuỗi chữ số bằng pitch và hệ số LPC")
    parser.add_argument("text", help="chuỗi chữ số, ví dụ 0912")
    parser.add_argument("output", type=Path, help="file WAV kết quả")
    parser.add_argument("--pitch", type=pitch_scale, default=1.0, help="hệ số cao độ, 0.5 đến 2.0")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    speaker = DigitSpeaker(
        DigitVoice(WAV_DIR, SilenceTrimmer(), LpcAnalyzer(PitchDetector())),
        LpcSynthesizer(pitch_scale=args.pitch),
    )
    logger.info("Tổng hợp '%s', hệ số cao độ %.2f", args.text, args.pitch)
    try:
        speech = speaker.speak(args.text)
        WavFile(args.output).write(speech)
    except (ValueError, WavError, OSError) as error:
        logger.error("%s", error)
        return 1
    logger.info("Đã ghi %s (%.2f giây)", args.output, len(speech) / SAMPLE_RATE)
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    sys.exit(main())
