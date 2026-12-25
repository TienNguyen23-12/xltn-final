import array
import sys
import tempfile
import unittest
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import check_data  # noqa: E402


def write_wav(path, level=8000, rate=16000, seconds=1.0):
    samples = array.array("h", [level, -level] * int(rate * seconds / 2))
    if sys.byteorder == "big":
        samples.byteswap()
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(samples.tobytes())


class CheckWav(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "a.wav"

    def tearDown(self):
        self.tmp.cleanup()

    def test_good_file(self):
        write_wav(self.path)
        self.assertIsNone(check_data.check_wav(self.path))

    def test_problems(self):
        self.assertEqual(check_data.check_wav(self.path), "thiếu file")
        write_wav(self.path, rate=8000)
        self.assertIn("sai định dạng", check_data.check_wav(self.path))
        write_wav(self.path, seconds=0.1)
        self.assertEqual(check_data.check_wav(self.path), "quá ngắn")
        write_wav(self.path, level=10)
        self.assertEqual(check_data.check_wav(self.path), "quá nhỏ hoặc im lặng")
        write_wav(self.path, level=32767)
        self.assertEqual(check_data.check_wav(self.path), "bị vỡ tiếng")


class CheckLists(unittest.TestCase):
    def test_project_lists_are_consistent(self):
        ids, errors = check_data.check_lists(ROOT / "digit_vn" / "etc")
        self.assertEqual(errors, [])
        expected = {f"{x:02d}_{y:02d}" for x in range(10) for y in range(100)}
        self.assertEqual(set(ids), expected)

    def test_wrong_word_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            etc = Path(tmp)
            (etc / "digit_vn.dic").write_text("khoong KH OONG\nmootj M OOTJ\n", encoding="utf-8")
            for part, file_id, word in (("train", "00_00", "mootj"), ("test", "01_00", "mootj")):
                (etc / f"digit_vn_{part}.fileids").write_text(file_id + "\n", encoding="utf-8")
                (etc / f"digit_vn_{part}.transcription").write_text(
                    f"<s> {word} </s> ({file_id})\n", encoding="utf-8")
            _, errors = check_data.check_lists(etc)
            self.assertEqual(len(errors), 1)
            self.assertIn("00_00", errors[0])


if __name__ == "__main__":
    unittest.main()
