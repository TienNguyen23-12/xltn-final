# Nhật ký thực hiện

Mỗi dòng ghi một phần việc: làm gì và kiểm chứng ra sao.

| Ngày | Phần | Đã làm | Kiểm chứng |
|---|---|---|---|
| 2026-12-25 | Thiết lập | Tạo quy tắc làm việc cho đồ án, cấu hình git, mở nhật ký | `git check-ignore` xác nhận `.claude/` không bị đưa lên git |
| 2026-12-25 | Nhận dạng | Đưa base từ `xltn-digit-vn` vào, giữ `-remove_noise yes` khi nhận dạng | 4/4 test đạt; `check_data.py` báo 1000 mục, 0 lỗi |
| 2026-12-25 | Nhận dạng | Tách `WavFile`, chuyển `check_data.py` sang OOP | 11/11 test đạt; đầu ra giống bản cũ trên dữ liệu thật và dữ liệu cố ý làm hỏng |
