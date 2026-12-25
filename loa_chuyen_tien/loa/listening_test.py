"""Bài nghe thử: người nghe ghi lại số tiền nghe được, máy tính tỉ lệ đúng."""

import csv
import random
import re
from pathlib import Path

from .units import UNITS
from .vn_numbers import announcement_units


def pick_amounts(count, seed=0):
    """Chọn ngẫu nhiên nhưng cố phủ hết các từ."""
    rng = random.Random(seed)
    ranges = [(1_000, 999)] * 6 + [(1_000, 99_999)] * 3 + [(1_000_000, 9_999)]  # số nhỏ hay gặp hơn
    pool = list(dict.fromkeys(rng.randint(1, top) * step for step, top in ranges * 40))
    chosen, missing = [], set(UNITS)
    while len(chosen) < count and pool:
        best = max(pool, key=lambda amount: len(missing & set(announcement_units(amount)))) if missing else pool[0]
        pool.remove(best)
        chosen.append(best)
        missing -= set(announcement_units(best))
    rng.shuffle(chosen)
    return chosen


def create(speaker, folder, count=20, mode="phan_du"):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    amounts = pick_amounts(count)
    for i, amount in enumerate(amounts, start=1):
        (folder / f"bai_{i:02d}.wav").write_bytes(speaker.amount_wav(amount, mode))
    _write(folder / "dap_an.csv", ["bai", "so_tien"], [[i, a] for i, a in enumerate(amounts, 1)])
    _write(folder / "phieu_nghe.csv", ["bai", "so_tien_nghe_duoc"], [[i, ""] for i in range(1, count + 1)])
    return amounts


def score(answer_file, sheet_files):
    """Trả về [(tên phiếu, số câu đúng, tổng số câu, các câu sai)]."""
    answers = _read(answer_file)
    results = []
    for sheet in sheet_files:
        heard = _read(sheet)
        wrong = [n for n, amount in answers.items() if heard.get(n) != amount]
        results.append((Path(sheet).name, len(answers) - len(wrong), len(answers), wrong))
    return results


def _write(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as file:
        csv.writer(file).writerows([header, *rows])


def _read(path):
    """Excel tiếng Việt lưu CSV bằng dấu chấm phẩy, nên nhận cả hai kiểu."""
    result = {}
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines()[1:]:
        cells = re.split(r"[;,]", line, maxsplit=1)
        if cells[0].strip().isdigit():
            digits = re.sub(r"\D", "", cells[1]) if len(cells) > 1 else ""
            result[int(cells[0])] = int(digits) if digits else None
    return result
