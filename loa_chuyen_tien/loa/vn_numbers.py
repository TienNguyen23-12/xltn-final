"""Đổi số nguyên thành cách đọc tiếng Việt."""

from .units import WORD_TO_ID

DIGITS = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
SCALES = ["tỷ", "triệu", "nghìn", ""]
MAX_AMOUNT = 999_999_999_999


def _read_group(value, leading):
    """Đọc một nhóm 3 chữ số. Nhóm đứng đầu thì bỏ "không trăm"."""
    hundreds, tens, ones = value // 100, value // 10 % 10, value % 10
    words = []
    if hundreds or not leading:
        words += [DIGITS[hundreds], "trăm"]

    if tens == 0:
        if ones:
            if words:
                words.append("linh")
            words.append(DIGITS[ones])
    elif tens == 1:
        words.append("mười")
        if ones:
            words.append("lăm" if ones == 5 else DIGITS[ones])
    else:
        words += [DIGITS[tens], "mươi"]
        if ones:
            words.append({1: "mốt", 4: "tư", 5: "lăm"}.get(ones, DIGITS[ones]))
    return words


def read_number(n):
    """250000 -> ["hai", "trăm", "năm", "mươi", "nghìn"]"""
    if not 0 <= n <= MAX_AMOUNT:
        raise ValueError(f"Chỉ đọc được số từ 0 đến {MAX_AMOUNT:,}")
    if n == 0:
        return ["không"]
    words = []
    for index, scale in enumerate(SCALES):
        group = n // 1000 ** (3 - index) % 1000
        if group == 0:
            continue
        words += _read_group(group, leading=not words)
        if scale:
            words.append(scale)
    return words


def announcement_words(amount):
    """Câu thông báo đầy đủ, chia theo từng đơn vị giọng đọc."""
    return ["đã nhận", *read_number(amount), "đồng"]


def announcement_text(amount):
    return " ".join(announcement_words(amount))


def announcement_units(amount):
    return [WORD_TO_ID[word] for word in announcement_words(amount)]
