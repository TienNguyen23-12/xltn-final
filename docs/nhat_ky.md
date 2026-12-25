# Nhật ký thực hiện

Mỗi dòng ghi một phần việc: làm gì và kiểm chứng ra sao.

| Ngày | Phần | Đã làm | Kiểm chứng |
|---|---|---|---|
| 2026-12-25 | Thiết lập | Tạo quy tắc làm việc cho đồ án, cấu hình git, mở nhật ký | `git check-ignore` xác nhận `.claude/` không bị đưa lên git |
| 2026-12-25 | Nhận dạng | Đưa base từ `xltn-digit-vn` vào, giữ `-remove_noise yes` khi nhận dạng | 4/4 test đạt; `check_data.py` báo 1000 mục, 0 lỗi |
| 2026-12-25 | Nhận dạng | Tách `WavFile`, chuyển `check_data.py` sang OOP | 11/11 test đạt; đầu ra giống bản cũ trên dữ liệu thật và dữ liệu cố ý làm hỏng |
| 2026-12-25 | Nhận dạng | Bật `CFG_CI_MGAU`: 8 Gaussian mỗi trạng thái thay vì 1. Train lại trong Docker | Tập test 200 file: đúng 200/200 từ, chèn thừa 2, WER 1% (trước đó 7%) |
| 2026-12-25 | Tổng hợp | Thêm `PitchDetector`, `LpcAnalyzer`, `LpcSynthesizer` | Khung pitch nhảy sai giảm từ 52 xuống 4 trên 190 bản ghi sau khi loại cộng hưởng phụ âm |
| 2026-12-25 | Tổng hợp | Thêm `synthesize.py`: ghép chữ số, chỉnh cao độ, ghi log | 29/29 test đạt. Tổng hợp lại 200 file test, đặt vào nền bản ghi gốc, Sphinx sai 4 (cao độ gốc), 7 (0.8), 6 (1.3) |
| 2026-12-25 | Kiểm thử | Chạy lại toàn bộ bằng các lệnh người dùng sẽ dùng | 29/29 unit test đạt; `recognize.sh` đúng 199/200 file test; file tổng hợp đưa thẳng vào `recognize.sh`: 9/10, 8/10 (0.8), 7/10 (1.3) |
| 2026-12-25 | Loa chuyển tiền | Tách số tiền từ thông báo ngân hàng, đổi số thành chữ tiếng Việt | 15 mẫu thông báo tự đặt đều đúng; tiền ra, OTP, quảng cáo và số tiền trong nội dung chuyển khoản không bị đọc |
| 2026-12-25 | Loa chuyển tiền | Thu 110 từ rời và 18 câu đọc liền. Chọn cụm từ bằng Viterbi, nối trong miền LPC | So với giọng thật trên câu không được dùng để ghép: lệch phổ 3.27 (ghép từ rời: 4.74), lệch pitch 1.36 bán cung (ghép từ rời: 2.02) |
| 2026-12-25 | Loa chuyển tiền | Máy chủ, trang demo, trang thu âm, app Android, hướng dẫn iPhone | 41/41 test đạt trên Python 3.12, numpy 1.26 và Python 3.14, numpy 2.4. App Android chưa biên dịch, iPhone chưa thử trên máy thật |
| 2026-12-25 | Loa chuyển tiền | Thử với iPhone, nghe lại và sửa lỗi "hai" dính âm m, bị cụt: sửa cách tìm vạch cắt, thu thêm 16 câu cho các cặp từ còn thiếu, thu lại câu 16 vì nền ồn, cân âm sắc và cao độ giữa hai buổi thu | 50/50 test đạt; 34/34 câu dùng được. Phím tắt trên iPhone gửi được nội dung và phát được giọng. App Android chưa biên dịch |
