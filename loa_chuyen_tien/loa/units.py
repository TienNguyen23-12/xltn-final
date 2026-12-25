"""22 đơn vị giọng đọc và các câu mẫu cần thu âm.

Tên file dùng kiểu gõ Telex để không trùng nhau: "một" là mootj, "mốt" là moots.
"""

UNITS = {
    "khoong": "không",
    "mootj": "một",
    "hai": "hai",
    "ba": "ba",
    "boons": "bốn",
    "nawm": "năm",
    "saus": "sáu",
    "bayr": "bảy",
    "tams": "tám",
    "chins": "chín",
    "moots": "mốt",
    "tuw": "tư",
    "lawm": "lăm",
    "muwowif": "mười",
    "muwowi": "mươi",
    "trawm": "trăm",
    "linh": "linh",
    "nghinf": "nghìn",
    "trieeuj": "triệu",
    "tyr": "tỷ",
    "ddoongf": "đồng",
    "ddax_nhaanj": "đã nhận",
}

WORD_TO_ID = {word: unit_id for unit_id, word in UNITS.items()}

TAKES = 5  # số lần đọc mỗi đơn vị

# Câu đọc liền, là nguồn chính để lấy từ và cụm từ. Mỗi đơn vị xuất hiện ít nhất 2 lần.
SENTENCE_AMOUNTS = [
    10_000,
    15_000,
    21_000,
    50_000,
    64_000,
    105_000,
    144_000,
    250_000,
    399_000,
    731_000,
    808_000,
    975_000,
    1_000_000,
    2_060_000,
    3_070_000,
    12_345_000,
    1_200_000_000,
    8_000_000_000,
]
