import json
import unittest
from collections import Counter
from pathlib import Path

from loa.notification import IN, OUT, UNKNOWN, parse_notification
from loa.units import SENTENCE_AMOUNTS, UNITS
from loa.vn_numbers import MAX_AMOUNT, announcement_text, announcement_units, read_number

SAMPLES = Path(__file__).resolve().parent.parent / "data" / "mau_thong_bao.json"


class NumberTest(unittest.TestCase):
    def test_known_readings(self):
        cases = {
            0: "không",
            5: "năm",
            10: "mười",
            15: "mười lăm",
            21: "hai mươi mốt",
            24: "hai mươi tư",
            55: "năm mươi lăm",
            100: "một trăm",
            104: "một trăm linh bốn",
            111: "một trăm mười một",
            1_005: "một nghìn không trăm linh năm",
            20_000: "hai mươi nghìn",
            250_000: "hai trăm năm mươi nghìn",
            1_050_000: "một triệu không trăm năm mươi nghìn",
            1_000_050: "một triệu không trăm năm mươi",
            3_000_000_000: "ba tỷ",
        }
        for number, expected in cases.items():
            with self.subTest(number):
                self.assertEqual(" ".join(read_number(number)), expected)

    def test_readings_are_unique(self):
        """Hai số tiền khác nhau không bao giờ đọc giống nhau."""
        numbers = [*range(0, 20_000), *range(0, 5_000_000, 1_000)]
        self.assertEqual(len({" ".join(read_number(n)) for n in set(numbers)}), len(set(numbers)))

    def test_every_word_has_a_recording_unit(self):
        for n in [*range(1, 2_000), MAX_AMOUNT, 987_654_321_015]:
            self.assertTrue(set(announcement_units(n)) <= set(UNITS))

    def test_out_of_range(self):
        for n in (-1, MAX_AMOUNT + 1):
            with self.assertRaises(ValueError):
                read_number(n)

    def test_sentences_cover_units_twice(self):
        count = Counter(u for amount in SENTENCE_AMOUNTS for u in announcement_units(amount))
        self.assertEqual({u: count[u] for u in UNITS if count[u] < 2}, {})

    def test_announcement(self):
        self.assertEqual(announcement_text(50_000), "đã nhận năm mươi nghìn đồng")


class NotificationTest(unittest.TestCase):
    def test_samples(self):
        for sample in json.loads(SAMPLES.read_text(encoding="utf-8")):
            with self.subTest(sample["ten"]):
                result = parse_notification(sample["text"])
                self.assertEqual((result.direction, result.amount), (sample["huong"], sample["so_tien"]))

    def test_only_incoming_is_announced(self):
        self.assertTrue(parse_notification("+50,000 VND").should_announce)
        self.assertFalse(parse_notification("-50,000 VND").should_announce)
        self.assertFalse(parse_notification("Giao dịch 50.000đ").should_announce)

    def test_directions(self):
        self.assertEqual(parse_notification("Bạn đã nhận 1.000đ").direction, IN)
        self.assertEqual(parse_notification("Tài khoản bị trừ 1.000đ").direction, OUT)
        self.assertEqual(parse_notification("Số dư: 1.000.000đ").direction, UNKNOWN)
        self.assertEqual(parse_notification("").direction, UNKNOWN)
        self.assertEqual(parse_notification("GD+50,000VND").direction, IN)
        self.assertEqual(parse_notification("GD-50,000VND").direction, OUT)

    def test_decomposed_unicode(self):
        """iPhone có thể gửi dấu tiếng Việt ở dạng tách rời."""
        import unicodedata

        text = unicodedata.normalize("NFD", "Bạn vừa nhận được 24.000đ")
        self.assertEqual(parse_notification(text).amount, 24_000)


if __name__ == "__main__":
    unittest.main()
