import tempfile
import unittest
from pathlib import Path

import scripts_path
from wav_samples import square_wave, write_pcm
from check_data import ListChecker, RecordingChecker

ETC = Path(__file__).resolve().parent.parent / "digit_vn" / "etc"


class RecordingCheckerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.checker = RecordingChecker(Path(self.tmp.name))

    def record(self, **options):
        rate = options.get("rate", 16000)
        write_pcm(Path(self.tmp.name) / "a.wav", square_wave(**options), rate)

    def assert_problem(self, message, blocks_training):
        problem = self.checker.find_problem("a")
        self.assertIn(message, problem.message)
        self.assertEqual(problem.blocks_training, blocks_training)

    def test_good_recording(self):
        self.record()
        self.assertIsNone(self.checker.find_problem("a"))

    def test_problems_that_block_training(self):
        self.assert_problem("thiếu file", True)
        self.record(rate=8000)
        self.assert_problem("sai định dạng", True)
        self.record(seconds=0.1)
        self.assert_problem("quá ngắn", True)

    def test_problems_that_only_warn(self):
        self.record(level=10)
        self.assert_problem("quá nhỏ hoặc im lặng", False)
        self.record(level=32767)
        self.assert_problem("bị vỡ tiếng", False)


class ListCheckerTest(unittest.TestCase):
    def test_project_lists_are_consistent(self):
        ids, errors = ListChecker(ETC).check()
        self.assertEqual(errors, [])
        self.assertEqual(set(ids), {f"{x:02d}_{y:02d}" for x in range(10) for y in range(100)})

    def check_broken_lists(self, train, test):
        with tempfile.TemporaryDirectory() as tmp:
            etc = Path(tmp)
            (etc / "digit_vn.dic").write_text("khoong KH OONG\nmootj M OOTJ\n", encoding="utf-8")
            for part, (file_ids, transcription) in (("train", train), ("test", test)):
                (etc / f"digit_vn_{part}.fileids").write_text(file_ids, encoding="utf-8")
                (etc / f"digit_vn_{part}.transcription").write_text(transcription, encoding="utf-8")
            return ListChecker(etc).check()[1]

    def test_wrong_word_is_reported(self):
        errors = self.check_broken_lists(
            train=("00_00\n", "<s> mootj </s> (00_00)\n"),
            test=("01_00\n", "<s> mootj </s> (01_00)\n"),
        )
        self.assertEqual(errors, ["train: 00_00 ghi 'mootj', đúng ra là 'khoong'"])

    def test_every_kind_of_list_error_is_reported(self):
        errors = self.check_broken_lists(
            train=("00_00\n00_01\n09_00\n", "<s> khoong </s> (00_00)\nhỏng\n<s> mootj </s> (09_00)\n"),
            test=("00_00\n", "<s> khoong </s> (00_00)\n<s> mootj </s> (01_05)\n"),
        )
        self.assertCountEqual(errors, [
            "train: dòng transcription sai định dạng: hỏng",
            "train: 00_01 không có transcription",
            "train: tên 09_00 không bắt đầu bằng mã chữ số",
            "00_00: xuất hiện ở cả train và test",
            "test: 01_05 có transcription nhưng không có trong fileids",
        ])


if __name__ == "__main__":
    unittest.main()
