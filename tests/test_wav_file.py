import tempfile
import unittest
from pathlib import Path

import numpy as np

import scripts_path
from wav_samples import square_wave, write_pcm
from wav_file import WavError, WavFile


class WavFileTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "a.wav"

    def test_written_samples_are_read_back(self):
        samples = np.array([0.0, 0.5, -0.5, 0.25])
        WavFile(self.path).write(samples)
        np.testing.assert_allclose(WavFile(self.path).read(), samples, atol=1e-4)

    def test_samples_outside_range_are_clipped_not_wrapped(self):
        WavFile(self.path).write(np.array([2.0, -2.0]))
        np.testing.assert_allclose(WavFile(self.path).read(), [1.0, -1.0], atol=1e-4)

    def test_missing_file(self):
        with self.assertRaisesRegex(WavError, "thiếu file"):
            WavFile(self.path).read()

    def test_unreadable_file(self):
        self.path.write_bytes(b"not a wav")
        with self.assertRaisesRegex(WavError, "không đọc được"):
            WavFile(self.path).read()

    def test_wrong_sample_rate(self):
        write_pcm(self.path, square_wave(rate=8000), rate=8000)
        with self.assertRaisesRegex(WavError, "sai định dạng: 8000 Hz"):
            WavFile(self.path).read()


if __name__ == "__main__":
    unittest.main()
