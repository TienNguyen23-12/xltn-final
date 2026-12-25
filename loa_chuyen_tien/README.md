# Loa đọc thông báo chuyển tiền

Khi điện thoại nhận thông báo có tiền vào, loa điện thoại đọc to số tiền bằng giọng do nhóm
tự tổng hợp từ pitch và hệ số LPC. Chạy với cả Android và iPhone.

```
Thông báo ngân hàng
   │  Android: app trong android/        iPhone: Phím tắt (docs/iphone.md)
   ▼
Máy chủ Python trên laptop, cùng Wi-Fi
   1. Tách chiều giao dịch và số tiền     loa/notification.py
   2. Đổi số thành chữ                    loa/vn_numbers.py
   3. Chọn cụm từ và nối bằng LPC, pitch  loa/selection.py, loa/concat.py, loa/lpc.py
   ▼
File WAV → loa điện thoại
```

## Cài đặt

Cần Python 3.10 trở lên.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

## Sử dụng

Trên Windows, thay `python` bằng `.venv\Scripts\python`.

| Bước | Lệnh |
|---|---|
| 1. Chạy máy chủ | `python -m loa chay` |
| 2. Thu âm | mở http://localhost:8000/thu-am, xem [docs/thu_am.md](docs/thu_am.md) |
| 3. Kiểm tra bản thu | `python -m loa kiem-tra` |
| 4. Nghe thử | mở http://localhost:8000 hoặc `python -m loa noi 250000` |
| 5. Nối điện thoại | [docs/android.md](docs/android.md), [docs/iphone.md](docs/iphone.md) |
| 6. Đánh giá bằng người nghe | `python -m loa bai-nghe`, rồi `python -m loa cham bai_nghe/dap_an.csv phieu_*.csv` |

## Cấu trúc

```
loa/            chương trình Python
  units.py        22 đơn vị giọng đọc và 34 câu mẫu
  notification.py tách số tiền từ thông báo
  vn_numbers.py   đọc số tiếng Việt
  wavio.py        đọc, ghi WAV, cắt khoảng lặng
  pitch.py        tìm pitch bằng tự tương quan
  lpc.py          Levinson-Durbin, phân tích và tổng hợp LPC
  voice.py        nạp, kiểm tra và chọn bản thu
  align.py        tìm ranh giới từng từ trong câu đọc liền (DTW)
  selection.py    chọn cụm từ phù hợp nhất (Viterbi)
  concat.py       nối các cụm trong miền LPC
  speaker.py      gộp các bước trên thành câu hoàn chỉnh
  server.py       máy chủ HTTP
  listening_test.py  bài nghe thử
  web/            trang demo và trang thu âm
android/        app Android (Java)
data/tu/        bản thu từng từ, ví dụ mootj_03.wav
data/cau/       câu đọc liền, ví dụ cau_05.wav
data/mau_thong_bao.json  mẫu thông báo (tự đặt) dùng cho demo và kiểm thử
docs/           hướng dẫn
tests/          kiểm thử
```

## Cách tổng hợp giọng

1. **Tìm ranh giới từ.** Ghép tạm các từ đọc rời theo nội dung câu, rồi căn với câu đọc liền bằng DTW.
   Ranh giới được dời tới chỗ âm nhỏ nhất gần đó. Riêng giữa nguyên âm và m, n, l, ngh thì cắt ngay lúc nguyên
   âm khép lại, vì chỗ nhỏ nhất nằm giữa phụ âm: "hai" lấy từ "hai mươi" sẽ còn dính âm "m". Trước "sáu"
   thì cắt lúc âm s bắt đầu.
2. **Chọn cụm.** Mỗi từ trong câu đọc liền là một ứng viên. Thuật toán Viterbi chọn chuỗi có chi phí nhỏ
   nhất, ưu tiên các từ vốn liền nhau và có âm đứng cạnh giống lúc thu. Câu 19-34 thu ở buổi khác nên được
   lọc cho âm sắc gần với buổi đầu, và chỉ ghép lẫn hai buổi khi thật có lợi.
3. **Phân tích LPC.** Khung 25 ms, cách nhau 5 ms. Mỗi khung tính 18 hệ số (tự tương quan + Levinson-Durbin),
   pitch và phần dư.
4. **Nối cụm.** Dời cho trùng pha, trộn dần phần dư, nội suy hệ số phản xạ, kéo pitch và độ lớn hai bên về gặp nhau.
5. **Tổng hợp.** Cho nguồn kích thích đi qua bộ lọc 1/A(z). Có hai kiểu nguồn:
   - `phan_du` (mặc định): phần dư thật, xếp lại theo pitch mới (PSOLA). Nghe tự nhiên hơn.
   - `xung`: dãy xung theo pitch cho âm hữu thanh, nhiễu trắng cho âm vô thanh (LPC cổ điển).

Từ nào không có trong câu đọc liền thì dùng bản đọc rời.

So sánh hai kiểu: `python -m loa noi 250000 --kieu xung`.

## An toàn

- Chỉ đọc khi chắc chắn là **tiền vào**; tiền ra, mã OTP và quảng cáo thì im lặng.
- Bỏ qua số tiền nằm trong nội dung chuyển khoản, vì người gửi có thể tự gõ số lớn để lừa người bán.
- Không đọc số dư, không lưu nội dung thông báo.
- Thông báo đi qua Wi-Fi bằng HTTP không mã hóa. Chỉ dùng Wi-Fi nhà hoặc điểm phát của điện thoại.

## Kiểm thử

```powershell
python -m unittest discover -s tests -t .
```

## Giới hạn

- Chỉ đọc được số từ 1 đến 999.999.999.999.
- Điện thoại phải cùng mạng với laptop đang chạy máy chủ.
- File ghi âm không được đưa lên git. Nhận thư mục `data/tu` và `data/cau` riêng, hoặc tự thu lại.
- App Android chưa được biên dịch, Phím tắt iPhone chưa được thử trên máy thật.
- Mẫu thông báo hiện là tự đặt. Cần bổ sung mẫu thật (đã che thông tin) của ngân hàng dùng để demo.
