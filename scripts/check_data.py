#!/usr/bin/env python3
import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from wav_file import SAMPLE_RATE, WavError, WavFile

DATABASE = Path(__file__).resolve().parent.parent / "digit_vn"


def read_lines(path):
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


class Lexicon:
    VARIANT = re.compile(r"\(\d+\)$")
    DIGIT_PREFIX = re.compile(r"^(\d\d)_")

    def __init__(self, dictionary_path):
        entries = [line.split()[0] for line in read_lines(dictionary_path)]
        self.words = [word for word in entries if not self.VARIANT.search(word)]

    def expected_word(self, file_id):
        prefix = self.DIGIT_PREFIX.match(file_id)
        if prefix is None or int(prefix.group(1)) >= len(self.words):
            return None
        return self.words[int(prefix.group(1))]

    def base_word(self, spoken):
        return self.VARIANT.sub("", spoken)


class ListChecker:
    PARTS = ("train", "test")
    TRANSCRIPTION = re.compile(r"^<s>\s+(.+?)\s+</s>\s+\((\S+)\)$")

    def __init__(self, etc, name="digit_vn"):
        self._etc = etc
        self._name = name
        self._lexicon = Lexicon(etc / f"{name}.dic")

    def check(self):
        errors = []
        part_of = {}
        for part in self.PARTS:
            ids = read_lines(self._etc / f"{self._name}_{part}.fileids")
            transcripts, malformed = self._read_transcripts(part)
            errors += malformed
            for file_id in ids:
                if file_id in part_of:
                    errors.append(f"{file_id}: xuất hiện ở cả {part_of[file_id]} và {part}")
                    continue
                part_of[file_id] = part
                error = self._entry_error(file_id, transcripts)
                if error:
                    errors.append(f"{part}: {error}")
            errors += [
                f"{part}: {extra} có transcription nhưng không có trong fileids"
                for extra in sorted(set(transcripts) - set(ids))
            ]
        return list(part_of), errors

    def _read_transcripts(self, part):
        transcripts, malformed = {}, []
        for line in read_lines(self._etc / f"{self._name}_{part}.transcription"):
            match = self.TRANSCRIPTION.match(line)
            if match:
                transcripts[match.group(2)] = match.group(1)
            else:
                malformed.append(f"{part}: dòng transcription sai định dạng: {line}")
        return transcripts, malformed

    def _entry_error(self, file_id, transcripts):
        if file_id not in transcripts:
            return f"{file_id} không có transcription"
        expected = self._lexicon.expected_word(file_id)
        if expected is None:
            return f"tên {file_id} không bắt đầu bằng mã chữ số"
        spoken = self._lexicon.base_word(transcripts[file_id])
        if spoken != expected:
            return f"{file_id} ghi '{spoken}', đúng ra là '{expected}'"
        return None


@dataclass(frozen=True)
class RecordingProblem:
    message: str
    blocks_training: bool


class RecordingChecker:
    MIN_SECONDS = 0.3
    MIN_PEAK = 0.05
    CLIP_PEAK = 0.99

    def __init__(self, wav_dir):
        self._wav_dir = wav_dir

    def find_problem(self, file_id):
        try:
            samples = WavFile(self._wav_dir / f"{file_id}.wav").read()
        except WavError as error:
            return RecordingProblem(str(error), blocks_training=True)
        if len(samples) < SAMPLE_RATE * self.MIN_SECONDS:
            return RecordingProblem("quá ngắn", blocks_training=True)
        peak = np.abs(samples).max()
        if peak < self.MIN_PEAK:
            return RecordingProblem("quá nhỏ hoặc im lặng", blocks_training=False)
        if peak >= self.CLIP_PEAK:
            return RecordingProblem("bị vỡ tiếng", blocks_training=False)
        return None


class DataReport:
    MAX_SHOWN = 20

    def __init__(self, ids, errors):
        self._total = len(ids)
        self._errors = list(errors)
        self._warnings = []

    @property
    def has_errors(self):
        return bool(self._errors)

    def add(self, file_id, problem):
        target = self._errors if problem.blocks_training else self._warnings
        target.append(f"{file_id}.wav: {problem.message}")

    def show(self):
        self._show_group("CẢNH BÁO", self._warnings)
        self._show_group("LỖI", self._errors)
        print(f"{self._total} mục, {len(self._errors)} lỗi, {len(self._warnings)} cảnh báo")

    def _show_group(self, label, items):
        for item in items[: self.MAX_SHOWN]:
            print(f"{label}: {item}")
        if len(items) > self.MAX_SHOWN:
            print(f"{label}: ... và {len(items) - self.MAX_SHOWN} mục nữa")


def main():
    parser = argparse.ArgumentParser(description="Kiểm tra danh sách train/test và file ghi âm")
    parser.add_argument("--db", type=Path, default=DATABASE)
    parser.add_argument("--no-wav", action="store_true", help="chỉ kiểm tra danh sách")
    args = parser.parse_args()

    ids, errors = ListChecker(args.db / "etc").check()
    report = DataReport(ids, errors)
    if not args.no_wav:
        checker = RecordingChecker(args.db / "wav")
        for file_id in ids:
            problem = checker.find_problem(file_id)
            if problem:
                report.add(file_id, problem)
    report.show()
    return 1 if report.has_errors else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    sys.exit(main())
