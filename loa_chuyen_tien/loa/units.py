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

# Âm đầu và âm cuối, xếp theo nhóm có ảnh hưởng gần giống nhau lên âm bên cạnh.
# Âm mũi chia theo chỗ khép miệng: "hai" trong "hai mươi" khác "hai" trong "hai nghìn".
INITIALS = {
    "m": {"mootj", "moots", "muwowif", "muwowi"},
    "n_l": {"nawm", "lawm", "linh"},
    "ngh": {"nghinf"},
    "bat_huu_thanh": {"ba", "boons", "bayr", "ddoongf", "ddax_nhaanj"},
    "vo_thanh": {"khoong", "hai", "saus", "tams", "chins", "tuw", "trawm", "trieeuj", "tyr"},
}
FINALS = {
    "m": {"nawm", "tams", "lawm", "trawm"},
    "n": {"boons", "chins", "nghinf"},
    "ng_nh": {"khoong", "linh", "ddoongf"},
    "nguyen_am": {"hai", "ba", "saus", "bayr", "tuw", "muwowif", "muwowi", "trieeuj", "tyr"},
    "tac": {"mootj", "moots"},
    "nghi": {"ddax_nhaanj"},  # sau "đã nhận" người đọc luôn nghỉ một chút
}
ENDS_WITH_U = {"saus", "trieeuj"}
SONORANT_INITIALS = INITIALS["m"] | INITIALS["n_l"] | INITIALS["ngh"]
NASAL_FINALS = FINALS["m"] | FINALS["n"] | FINALS["ng_nh"]

TAKES = 5  # số lần đọc mỗi đơn vị

FIRST_SESSION = 18  # các câu sau số này được thu ở buổi khác, giọng và micro có thể khác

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
    # Đợt 2, thu buổi khác: bù các cặp từ hay gặp mà 18 câu trên chưa có, như "hai nghìn", "bốn trăm"
    2_000,
    3_000,
    6_000,
    7_000,
    8_000,
    400_000,
    582_000,
    6_611_000,
    123_000,
    27_000_000,
    28_000_000,
    9_114_000,
    26_000,
    4_213_000,
    5_416_000,
    15_500_000,
]
