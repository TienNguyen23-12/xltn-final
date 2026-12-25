"""Máy chủ nhỏ trong mạng Wi-Fi: điện thoại gửi nội dung thông báo, nhận về file WAV.

    POST /noi             nội dung thông báo -> WAV (hoặc 204 nếu không phải tiền vào)
    POST /noi?im_lang=1   như trên, nhưng trả WAV im lặng thay cho 204 (dùng cho Phím tắt iPhone)
    POST /api/phan-tich   nội dung thông báo -> JSON: chiều, số tiền, câu sẽ đọc
    GET  /noi?so_tien=N   đọc thử một số tiền
    GET  /                trang demo
    GET  /thu-am          trang thu âm (chỉ mở được trên chính máy này)
"""

import io
import json
import socket
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import numpy as np

from .lpc import MODES
from .notification import parse_notification
from .speaker import MissingUnits
from .units import SENTENCE_AMOUNTS, TAKES, UNITS
from .vn_numbers import MAX_AMOUNT, announcement_text
from .voice import inspect, recording_path
from .wavio import RATE, read_wav, wav_bytes

WEB = Path(__file__).resolve().parent / "web"
MAX_TEXT = 10_000
MAX_WAV = 1_000_000
SILENCE = wav_bytes(np.zeros(RATE // 10))


class HttpError(Exception):
    def __init__(self, status, message):
        self.status = status
        super().__init__(message)


class Handler(BaseHTTPRequestHandler):
    server_version = "LoaChuyenTien"

    def do_GET(self):
        self._run({
            "/": lambda: self._page("demo.html"),
            "/thu-am": lambda: self._page("thu_am.html", local_only=True),
            "/noi": self._say_amount,
            "/api/thu-am": self._recording_list,
            "/api/mau": self._samples,
            "/api/file": self._play_recording,
        })

    def do_POST(self):
        self._run({
            "/noi": self._say_notification,
            "/api/phan-tich": self._analyse,
            "/api/luu": self._save_recording,
        })

    # --- Điện thoại và trang demo ---

    def _say_notification(self):
        result = parse_notification(self._text())
        # Chỉ in kết quả, không in nội dung thông báo vì có thông tin cá nhân
        print(f"[{self.client_address[0]}] {result.direction} {result.amount or ''} ({result.reason})")
        if not result.should_announce:
            if self.query.get("im_lang") == "1":
                return self._send(200, "audio/wav", SILENCE)
            return self._send(204)
        self._send(200, "audio/wav", self.server.speaker.amount_wav(result.amount, self._mode()))

    def _say_amount(self):
        try:
            amount = int(self.query.get("so_tien", ""))
        except ValueError:
            raise HttpError(400, "Thiếu so_tien") from None
        if not 0 < amount <= MAX_AMOUNT:
            raise HttpError(400, "Số tiền ngoài khoảng đọc được")
        self._send(200, "audio/wav", self.server.speaker.amount_wav(amount, self._mode()))

    def _analyse(self):
        result = parse_notification(self._text())
        self._json({
            "huong": result.direction,
            "so_tien": result.amount,
            "ly_do": result.reason,
            "doc": result.should_announce,
            "cau": announcement_text(result.amount) if result.should_announce else "",
        })

    def _samples(self):
        self._json(json.loads((self.server.speaker.data / "mau_thong_bao.json").read_text(encoding="utf-8")))

    # --- Trang thu âm ---

    def _recording_list(self):
        self._require_local()
        items = [
            {"ten": f"{unit}_{take:02d}", "chu": word, "giay": 2.0}
            for take in range(1, TAKES + 1)  # đọc xoay vòng để giọng không bị đều đều
            for unit, word in UNITS.items()
        ] + [
            {"ten": f"cau_{i:02d}", "chu": announcement_text(amount), "giay": 8.0}
            for i, amount in enumerate(SENTENCE_AMOUNTS, start=1)
        ]
        for item in items:
            item["xong"] = recording_path(item["ten"], self.server.speaker.data).is_file()
        self._json(items)

    def _save_recording(self):
        self._require_local()
        body = self._body(MAX_WAV)  # đọc trước rồi mới báo lỗi, cùng lý do như trong _body
        # Trang web lạ không gửi được kiểu này nếu máy chủ không cho phép
        if self.headers.get_content_type() != "audio/wav":
            raise HttpError(415, "Cần audio/wav")
        path = self._recording_path()
        try:
            _, problems = inspect(read_wav(io.BytesIO(body)))
        except (ValueError, EOFError, wave.Error) as err:
            raise HttpError(400, f"File WAV không hợp lệ: {err}") from None
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
        self.server.speaker.reload()
        self._json({"loi": problems})

    def _play_recording(self):
        self._require_local()
        path = self._recording_path()
        if not path.is_file():
            raise HttpError(404, "Chưa thu file này")
        self._send(200, "audio/wav", path.read_bytes())

    def _recording_path(self):
        path = recording_path(self.query.get("ten", ""), self.server.speaker.data)
        if path is None:
            raise HttpError(400, "Tên file không hợp lệ")
        return path

    # --- Dùng chung ---

    def _run(self, routes):
        url = urlsplit(self.path)
        self.query = {key: values[-1] for key, values in parse_qs(url.query).items()}
        try:
            if url.path not in routes:
                raise HttpError(404, "Không có trang này")
            routes[url.path]()
        except HttpError as err:
            self._json({"loi": str(err)}, err.status)
        except MissingUnits as err:
            self._json({"loi": str(err)}, 503)

    def _require_local(self):
        if self.client_address[0] not in ("127.0.0.1", "::1"):
            raise HttpError(403, "Chỉ thu âm được trên máy đang chạy chương trình")

    def _mode(self):
        mode = self.query.get("kieu", MODES[0])
        if mode not in MODES:
            raise HttpError(400, "Kiểu tổng hợp không hợp lệ")
        return mode

    def _body(self, limit):
        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            length = -1
        if length > limit:
            # Đọc bỏ phần gửi thừa, nếu không kết nối bị ngắt trước khi bên kia nhận được lỗi
            self.rfile.read(min(length, 2 * MAX_WAV))
        if not 0 < length <= limit:
            raise HttpError(413 if length > limit else 400, "Nội dung rỗng hoặc quá lớn")
        return self.rfile.read(length)

    def _text(self):
        """Nhận JSON {"text": "..."} hoặc văn bản thường."""
        text = self._body(MAX_TEXT).decode("utf-8", errors="replace")
        if self.headers.get_content_type() == "application/json":
            try:
                text = json.loads(text)["text"]
            except (ValueError, KeyError, TypeError):
                raise HttpError(400, 'Cần JSON dạng {"text": "..."}') from None
        return str(text)

    def _page(self, name, local_only=False):
        if local_only:
            self._require_local()
        self._send(200, "text/html; charset=utf-8", (WEB / name).read_bytes())

    def _json(self, value, status=200):
        self._send(status, "application/json; charset=utf-8", json.dumps(value, ensure_ascii=False).encode())

    def _send(self, status, content_type=None, body=b""):
        self.send_response(status)
        if content_type:
            self.send_header("Content-Type", content_type)
        if status != 204:
            self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def make_server(speaker, host="0.0.0.0", port=8000):
    server = ThreadingHTTPServer((host, port), Handler)
    server.speaker = speaker
    return server


def lan_address():
    """Địa chỉ của máy này trong mạng Wi-Fi (không gửi gói tin nào ra ngoài)."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.connect(("192.0.2.1", 9))
            return probe.getsockname()[0]
        except OSError:
            return "127.0.0.1"
