"""Dòng lệnh: python -m loa <lệnh>"""

import argparse
import sys
from pathlib import Path

from . import listening_test
from .lpc import MODES
from .notification import parse_notification
from .server import lan_address, make_server
from .speaker import MissingUnits, Speaker
from .units import SENTENCE_AMOUNTS, UNITS
from .vn_numbers import announcement_text
from .voice import DATA, choose_take, load_takes


def cmd_run(args):
    speaker = Speaker(args.du_lieu)
    print("Đang nạp giọng...")
    if not speaker.missing:
        speaker.amount_wav(1_000)  # tính sẵn để lần đọc đầu tiên không bị chậm
    server = make_server(speaker, port=args.cong)
    print(f"Trang demo:            http://localhost:{args.cong}")
    print(f"Trang thu âm:          http://localhost:{args.cong}/thu-am")
    print(f"Địa chỉ cho điện thoại: http://{lan_address()}:{args.cong}")
    if speaker.missing:
        print(f"Chưa thu {len(speaker.missing)}/{len(UNITS)} đơn vị giọng đọc.")
    print("Nhấn Ctrl+C để dừng.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def cmd_say(args):
    if args.noi_dung.isdigit():
        amount = int(args.noi_dung)
    else:
        result = parse_notification(args.noi_dung)
        print(f"Chiều: {result.direction}, số tiền: {result.amount} ({result.reason})")
        if not result.should_announce:
            return 1
        amount = result.amount
    print(announcement_text(amount))
    Path(args.ra).write_bytes(Speaker().amount_wav(amount, args.kieu))
    print(f"Đã ghi {args.ra}")


def cmd_check(args):
    bad = 0
    for unit, takes in load_takes(DATA / "tu").items():
        good = sum(not t.problems for t in takes)
        chosen = choose_take(takes)
        notes = "; ".join(f"bản {t.number}: {', '.join(t.problems)}" for t in takes if t.problems)
        bad += good == 0
        print(f"{UNITS[unit]:8} {unit:12} {good}/{len(takes)} bản tốt"
              f"{f', chọn bản {chosen.number}' if chosen else ''}{'  ' + notes if notes else ''}")
    info = Speaker().alignment()
    print(f"\n{len(UNITS) - bad}/{len(UNITS)} đơn vị và {len(info['cau'])}/{len(SENTENCE_AMOUNTS)} câu đọc liền dùng được")
    for name, reason in info["loi"].items():
        print(f"{name}: {reason}. Câu đúng: {announcement_text(SENTENCE_AMOUNTS[int(name[-2:]) - 1])}")
    return 1 if bad else 0


def cmd_listening(args):
    listening_test.create(Speaker(), args.thu_muc, args.so_cau, args.kieu)
    print(f"Đã tạo {args.so_cau} câu trong {args.thu_muc}. Chỉ đưa người nghe file WAV và phieu_nghe.csv.")


def cmd_score(args):
    right = total = 0
    for name, correct, count, wrong in listening_test.score(args.dap_an, args.phieu):
        print(f"{name}: {correct}/{count} đúng" + (f", sai câu {wrong}" if wrong else ""))
        right, total = right + correct, total + count
    print(f"Tổng: {right}/{total} = {100 * right / total:.1f}%")


def main():
    parser = argparse.ArgumentParser(prog="python -m loa", description="Loa đọc thông báo chuyển tiền")
    commands = parser.add_subparsers(required=True, metavar="lệnh")

    p = commands.add_parser("chay", help="chạy máy chủ, trang demo và trang thu âm")
    p.add_argument("--cong", type=int, default=8000)
    p.add_argument("--du-lieu", type=Path, default=DATA, help="thư mục ghi âm khác, dùng khi thử nghiệm")
    p.set_defaults(func=cmd_run)

    p = commands.add_parser("noi", help="đọc một số tiền hoặc một thông báo ra file WAV")
    p.add_argument("noi_dung", help='ví dụ 250000 hoặc "GD: +250,000VND"')
    p.add_argument("--ra", default="ket_qua.wav")
    p.add_argument("--kieu", choices=MODES, default=MODES[0])
    p.set_defaults(func=cmd_say)

    commands.add_parser("kiem-tra", help="kiểm tra file ghi âm").set_defaults(func=cmd_check)

    p = commands.add_parser("bai-nghe", help="tạo bài nghe thử")
    p.add_argument("--thu-muc", default="bai_nghe")
    p.add_argument("--so-cau", type=int, default=20)
    p.add_argument("--kieu", choices=MODES, default=MODES[0])
    p.set_defaults(func=cmd_listening)

    p = commands.add_parser("cham", help="chấm các phiếu nghe")
    p.add_argument("dap_an")
    p.add_argument("phieu", nargs="+")
    p.set_defaults(func=cmd_score)

    args = parser.parse_args()
    try:
        return args.func(args)
    except MissingUnits as err:
        print(f"{err}\nThu âm tại trang http://localhost:8000/thu-am (chạy: python -m loa chay)", file=sys.stderr)
        return 1


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    sys.exit(main())
