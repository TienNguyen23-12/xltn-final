"""Tách chiều giao dịch và số tiền từ nội dung thông báo ngân hàng.

Nguyên tắc: thà im lặng còn hơn đọc sai. Không chắc là tiền vào thì không đọc.
"""

import re
import unicodedata
from dataclasses import dataclass

from .vn_numbers import MAX_AMOUNT

IN, OUT, UNKNOWN = "vao", "ra", "khong_ro"


@dataclass(frozen=True)
class Transaction:
    direction: str
    amount: int | None
    reason: str

    @property
    def should_announce(self):
        return self.direction == IN and self.amount is not None


_NUMBER = r"\d{1,3}(?:[.,]\d{3})+(?:[.,]\d{2})?(?!\d)|\d+(?![.,]?\d)"
_CURRENCY = r"(?:vnd|dong|d|₫)(?![a-z0-9])"
_MONEY = re.compile(
    rf"(?:(?<!\d)(?P<sign1>[+-])|(?<![\w.,]))\s*(?P<cur1>{_CURRENCY})?\s*(?P<sign2>[+-])?\s*"
    rf"(?P<number>{_NUMBER})\s*(?P<cur2>{_CURRENCY})?"
)

# Nội dung chuyển khoản do người gửi tự gõ, không được tin số tiền nằm trong đó
_MEMO = re.compile(r"(?<![a-z])(?:nd|noi dung|loi nhan|ref|content|message)(?![a-z])\s*(?:gd|ck)?\s*[:.]?")
_BALANCE = re.compile(r"(?<![a-z])(?:so du|sdc|sd|balance|kha dung)(?![a-z])[^0-9+\-]{0,30}$")
_IGNORE = re.compile(r"(?<![a-z])(?:otp|ma xac thuc|khuyen mai|uu dai|voucher)(?![a-z])")

_IN_WORDS = (
    r"nhan duoc|da nhan|vua nhan|nhan tien|tien vao|ghi co|duoc cong|tang"
    r"|(?:da |vua )?chuyen (?:tien |khoan )?(?:cho|den|toi) ban|received|credited"
)
_OUT_WORDS = (
    r"da chuyen|vua chuyen|chuyen tien|chuyen khoan|tien ra|ghi no|giam|bi tru|da tru"
    r"|thanh toan|da rut|rut tien|debited|sent"
)
_DIRECTION = re.compile(rf"(?<![a-z])(?:(?P<vao>{_IN_WORDS})|(?P<ra>{_OUT_WORDS}))(?![a-z])")


def strip_accents(text):
    """Bỏ dấu, đổi về chữ thường: "Số dư" -> "so du"."""
    decomposed = unicodedata.normalize("NFD", text.lower())
    plain = "".join(c for c in decomposed if unicodedata.category(c) != "Mn")
    return plain.replace("đ", "d").replace("−", "-").replace("–", "-")


def _to_int(number):
    """"1.000.000", "1,000,000" và "50,000.00" đều đọc được."""
    number = re.sub(r"(?<=\d{3})[.,]\d{2}$", "", number)
    return int(re.sub(r"[.,]", "", number))


def _candidates(text):
    """Các số tiền trong văn bản, không tính số dư."""
    for match in _MONEY.finditer(text):
        sign = match["sign1"] or match["sign2"]
        currency = match["cur1"] or match["cur2"]
        grouped = re.search(r"[.,]", match["number"])
        if not currency and not (sign and grouped):
            continue  # số tài khoản, ngày giờ, số điện thoại...
        before = text[: match.start()]
        label = _BALANCE.search(before)
        if label and not sign and not _DIRECTION.search(label.group()):
            continue
        yield match, sign, before


def _parse_part(text):
    unclear = None
    for match, sign, before in _candidates(text):
        amount = _to_int(match["number"])
        if not 0 < amount <= MAX_AMOUNT:
            continue
        if sign:
            return Transaction(IN if sign == "+" else OUT, amount, f"dấu {sign} trước số tiền")
        words = list(_DIRECTION.finditer(before))
        if words:
            last = words[-1]
            return Transaction(IN if last["vao"] else OUT, amount, f"từ khóa '{last.group()}'")
        unclear = unclear or Transaction(UNKNOWN, amount, "không rõ tiền vào hay ra")
    return unclear


def parse_notification(text):
    plain = strip_accents(text)
    memo = _MEMO.search(plain)
    head = plain[: memo.start()] if memo else plain
    if _IGNORE.search(head):
        return Transaction(UNKNOWN, None, "mã xác thực hoặc quảng cáo")

    result = _parse_part(head)
    if result is None and memo:
        # Có app ghi nội dung trước số tiền: bỏ riêng dòng nội dung rồi tìm tiếp
        rest = re.split(r"[\n|]", plain[memo.end():], maxsplit=1)
        if len(rest) == 2:
            result = _parse_part(rest[1])
    return result or Transaction(UNKNOWN, None, "không thấy số tiền")
