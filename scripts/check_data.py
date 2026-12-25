#!/usr/bin/env python3
"""Kiểm tra danh sách train/test và các file ghi âm trước khi huấn luyện.

    python3 scripts/check_data.py            # kiểm tra cả danh sách và wav
    python3 scripts/check_data.py --no-wav   # chỉ kiểm tra danh sách
"""
import argparse
import array
import re
import sys
import wave
from pathlib import Path

RATE = 16000
MIN_SECONDS = 0.3
MIN_PEAK = 0.05
CLIP_PEAK = 0.99

LINE = re.compile(r"^<s>\s+(.+?)\s+</s>\s+\((\S+)\)$")


def read_lines(path):
    return [s.strip() for s in path.read_text(encoding="utf-8").splitlines() if s.strip()]


def load_words(dic_path):
    """Các từ theo thứ tự trong từ điển: từ thứ i là chữ số i. Bỏ qua biến thể 'tu(2)'."""
    words = []
    for line in read_lines(dic_path):
        word = line.split()[0]
        if not re.search(r"\(\d+\)$", word):
            words.append(word)
    return words


def check_lists(etc, name="digit_vn"):
    """Trả về (danh sách id, danh sách lỗi)."""
    errors = []
    words = load_words(etc / f"{name}.dic")
    all_ids = []
    seen = {}
    for part in ("train", "test"):
        ids = read_lines(etc / f"{name}_{part}.fileids")
        transcripts = {}
        for line in read_lines(etc / f"{name}_{part}.transcription"):
            match = LINE.match(line)
            if not match:
                errors.append(f"{part}: dòng transcription sai định dạng: {line}")
                continue
            transcripts[match.group(2)] = match.group(1)
        for file_id in ids:
            if file_id in seen:
                errors.append(f"{file_id}: xuất hiện ở cả {seen[file_id]} và {part}")
                continue
            seen[file_id] = part
            all_ids.append(file_id)
            if file_id not in transcripts:
                errors.append(f"{part}: {file_id} không có transcription")
                continue
            digit = re.match(r"^(\d\d)_", file_id)
            if not digit or int(digit.group(1)) >= len(words):
                errors.append(f"{part}: tên {file_id} không bắt đầu bằng mã chữ số")
                continue
            expected = words[int(digit.group(1))]
            spoken = re.sub(r"\(\d+\)$", "", transcripts[file_id])
            if spoken != expected:
                errors.append(f"{part}: {file_id} ghi '{spoken}', đúng ra là '{expected}'")
        for extra in sorted(set(transcripts) - set(ids)):
            errors.append(f"{part}: {extra} có transcription nhưng không có trong fileids")
    return all_ids, errors


def check_wav(path):
    """Trả về lời báo lỗi, hoặc None nếu file dùng được."""
    if not path.is_file():
        return "thiếu file"
    try:
        with wave.open(str(path), "rb") as wav:
            rate, channels, width = wav.getframerate(), wav.getnchannels(), wav.getsampwidth()
            frames = wav.readframes(wav.getnframes())
    except (wave.Error, EOFError) as err:
        return f"không đọc được ({err})"
    if (rate, channels, width) != (RATE, 1, 2):
        return f"sai định dạng: {rate} Hz, {channels} kênh, {8 * width}-bit (cần 16000 Hz, mono, 16-bit)"
    samples = array.array("h", frames[: len(frames) // 2 * 2])
    if sys.byteorder == "big":
        samples.byteswap()
    if len(samples) < RATE * MIN_SECONDS:
        return "quá ngắn"
    peak = max(map(abs, samples)) / 32768
    if peak < MIN_PEAK:
        return "quá nhỏ hoặc im lặng"
    if peak >= CLIP_PEAK:
        return "bị vỡ tiếng"
    return None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--db", type=Path, default=Path(__file__).resolve().parent.parent / "digit_vn")
    parser.add_argument("--no-wav", action="store_true", help="chỉ kiểm tra danh sách")
    args = parser.parse_args(argv)

    ids, errors = check_lists(args.db / "etc", "digit_vn")
    warnings = []
    if not args.no_wav:
        for file_id in ids:
            problem = check_wav(args.db / "wav" / f"{file_id}.wav")
            if problem is None:
                continue
            # Tiếng vỡ hoặc nhỏ vẫn train được; thiếu file và sai định dạng thì không
            soft = problem in ("quá nhỏ hoặc im lặng", "bị vỡ tiếng")
            (warnings if soft else errors).append(f"{file_id}.wav: {problem}")

    for label, items in (("CẢNH BÁO", warnings), ("LỖI", errors)):
        for item in items[:20]:
            print(f"{label}: {item}")
        if len(items) > 20:
            print(f"{label}: ... và {len(items) - 20} mục nữa")
    print(f"{len(ids)} mục, {len(errors)} lỗi, {len(warnings)} cảnh báo")
    return 1 if errors else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    sys.exit(main())
