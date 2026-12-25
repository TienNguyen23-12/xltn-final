# Hướng dẫn thu âm

Cần 1000 file: 10 chữ số, mỗi số 100 lần, **cùng một người đọc**.

## Các bước

1. Mở `thu_am/thu_am.html` bằng Chrome hoặc Edge trên máy tính.
2. Bấm **Chọn thư mục lưu và bật micro**, chọn `digit_vn/wav` (hoặc một thư mục trống nếu thu trên máy khác).
3. Nhấn **Space**, đợi khung chuyển đỏ rồi đọc số đang hiện. Trang tự lưu.
4. **Thu thử 10 file trước**, nghe lại (phím **P**), ổn rồi mới thu tiếp.
5. Mỗi 100 file nghỉ một lần. Mở lại và chọn đúng thư mục cũ là thu tiếp.

## Đọc đúng những từ này

| Số | Đọc | Trong từ điển | Không đọc |
|---|---|---|---|
| 0 | không | `khoong` | linh, lẻ, khum |
| 1 | một | `mootj` | mốt |
| 2 | hai | `hai` | |
| 3 | ba | `ba` | |
| 4 | bốn | `boons` | tư |
| 5 | năm | `nawm` | lăm |
| 6 | sáu | `saus` | |
| 7 | bảy | `bayr` | bẩy |
| 8 | tám | `tams` | |
| 9 | chín | `chins` | |

## Lưu ý

- Cùng micro, cùng phòng, cùng khoảng cách; tắt quạt và nhạc.
- File đặt tên `0x_yy.wav` (`x` là chữ số, `yy` từ 00 đến 99), WAV 16 kHz, mono, 16-bit.
- File ghi âm không được đưa lên git. Nếu thu ở máy khác, nén thư mục lại và gửi riêng.
- Sau khi chép vào `digit_vn/wav`, chạy `python3 scripts/check_data.py`.
