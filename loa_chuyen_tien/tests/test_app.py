import http.client
import io
import json
import shutil
import tempfile
import threading
import unittest
from pathlib import Path

import numpy as np

from loa import listening_test
from loa.lpc import MODES
from loa.server import make_server
from loa.speaker import MissingUnits, Speaker
from loa.units import SENTENCE_AMOUNTS, TAKES, UNITS
from loa.vn_numbers import announcement_units
from loa.voice import DATA, choose_take, inspect, load_takes, recording_path
from loa.wavio import RATE, read_wav, wav_bytes
from tests.helpers import recording, vowel, write_fake_voice


class AppTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = Path(tempfile.mkdtemp())
        write_fake_voice(cls.data / "tu")
        shutil.copy(DATA / "mau_thong_bao.json", cls.data)
        cls.speaker = Speaker(cls.data)
        cls.server = make_server(cls.speaker, "127.0.0.1", 0)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        shutil.rmtree(cls.data)

    def request(self, method, path, body=None, kind="text/plain"):
        connection = http.client.HTTPConnection(*self.server.server_address, timeout=20)
        body = body.encode() if isinstance(body, str) else body
        connection.request(method, path, body, {"Content-Type": kind} if body else {})
        response = connection.getresponse()
        data = response.read()
        connection.close()
        return response.status, response.getheader("Content-Type"), data

    # --- Ghép câu ---

    def test_all_sentences_can_be_spoken(self):
        for amount in SENTENCE_AMOUNTS:
            x = self.speaker.say_amount(amount)
            self.assertTrue(np.isfinite(x).all())
            self.assertAlmostEqual(np.abs(x).max(), 0.9, places=3)
            self.assertLess(len(x) / RATE, 0.35 * len(announcement_units(amount)) + 0.4)

    def test_missing_units_are_named(self):
        with tempfile.TemporaryDirectory() as empty:
            with self.assertRaisesRegex(MissingUnits, "đã nhận, năm, nghìn, đồng"):
                Speaker(Path(empty)).say_amount(5_000)

    # --- Chọn bản thu ---

    def test_choose_take(self):
        takes = load_takes(self.data / "tu")["mootj"]
        self.assertEqual(choose_take(takes, preferred=2).number, 2)
        takes[0].problems.append("ồn")
        self.assertEqual(choose_take(takes).number, 2)

    def test_inspect_finds_problems(self):
        self.assertEqual(inspect(recording(vowel()))[1], [])
        self.assertIn("quá nhỏ", inspect(recording(0.05 * vowel()))[1])
        self.assertIn("bị vỡ tiếng", inspect(np.clip(recording(4 * vowel()), -1, 1))[1])
        self.assertIn("bị cắt đầu hoặc cuối", inspect(recording(vowel())[7000:])[1])
        self.assertEqual(inspect(np.zeros(RATE))[1], ["không có tiếng nói"])

    def test_recording_names(self):
        self.assertEqual(recording_path("mootj_03", self.data), self.data / "tu" / "mootj_03.wav")
        for name in ("../x_01", "mootj_3", "abc_01", "mootj_00", "cau_00", "cau_99", "", "mootj_01.wav"):
            self.assertIsNone(recording_path(name, self.data), name)

    # --- Máy chủ ---

    def test_incoming_money_returns_wav(self):
        for body, kind in (("GD: +50,000VND", "text/plain"), (json.dumps({"text": "GD: +50,000VND"}), "application/json")):
            status, content_type, data = self.request("POST", "/noi", body, kind)
            self.assertEqual((status, content_type), (200, "audio/wav"))
            self.assertGreater(len(read_wav(io.BytesIO(data))), RATE)

    def test_modes_differ(self):
        sounds = {self.request("GET", f"/noi?so_tien=50000&kieu={mode}")[2] for mode in MODES}
        self.assertEqual(len(sounds), 2)

    def test_outgoing_money_is_silent(self):
        self.assertEqual(self.request("POST", "/noi", "GD: -50,000VND")[0], 204)
        status, _, data = self.request("POST", "/noi?im_lang=1", "GD: -50,000VND")
        self.assertEqual(status, 200)
        self.assertEqual(np.abs(read_wav(io.BytesIO(data))).max(), 0)

    def test_analysis(self):
        _, _, data = self.request("POST", "/api/phan-tich", "GD: +50,000VND")
        result = json.loads(data)
        self.assertEqual((result["so_tien"], result["cau"]), (50_000, "đã nhận năm mươi nghìn đồng"))

    def test_bad_requests(self):
        self.assertEqual(self.request("POST", "/noi")[0], 400)
        self.assertEqual(self.request("POST", "/noi", "x" * 10_001)[0], 413)
        self.assertEqual(self.request("POST", "/noi", "[1]", "application/json")[0], 400)
        self.assertEqual(self.request("GET", "/noi?so_tien=abc")[0], 400)
        self.assertEqual(self.request("GET", "/noi?so_tien=5&kieu=x")[0], 400)
        self.assertEqual(self.request("GET", "/khong-co")[0], 404)

    def test_recording_page(self):
        items = json.loads(self.request("GET", "/api/thu-am")[2])
        self.assertEqual(len(items), len(UNITS) * TAKES + len(SENTENCE_AMOUNTS))
        wav = wav_bytes(recording(vowel()))
        self.assertEqual(self.request("POST", "/api/luu?ten=mootj_05", wav, "text/plain")[0], 415)
        self.assertEqual(self.request("POST", "/api/luu?ten=..%2Fx_01", wav, "audio/wav")[0], 400)
        self.assertEqual(self.request("POST", "/api/luu?ten=mootj_05", b"hong", "audio/wav")[0], 400)
        status, _, data = self.request("POST", "/api/luu?ten=mootj_05", wav, "audio/wav")
        self.assertEqual((status, json.loads(data)), (200, {"loi": []}))
        self.assertEqual(self.request("GET", "/api/file?ten=mootj_05")[2], wav)

    def test_pages_load(self):
        for path in ("/", "/thu-am"):
            self.assertIn(b"<html lang", self.request("GET", path)[2])

    # --- Bài nghe ---

    def test_listening_test(self):
        amounts = listening_test.pick_amounts(20)
        self.assertEqual(len(set(amounts)), 20)
        self.assertEqual({u for a in amounts for u in announcement_units(a)}, set(UNITS))
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            amounts = listening_test.create(self.speaker, folder, count=3)
            sheet = folder / "phieu_a.csv"
            sheet.write_text(f"bai;nghe\n1;{amounts[0]:,}\n2;{amounts[1] + 1}\n3;\n", encoding="utf-8-sig")
            self.assertEqual(listening_test.score(folder / "dap_an.csv", [sheet]), [("phieu_a.csv", 1, 3, [2, 3])])


if __name__ == "__main__":
    unittest.main()
