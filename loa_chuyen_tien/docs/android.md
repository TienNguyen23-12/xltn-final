# Cài app Android

Cần điện thoại Android 9 trở lên và [Android Studio](https://developer.android.com/studio) trên laptop.

## Cài lên điện thoại

1. Android Studio → **Open** → chọn thư mục `android`, đợi tải xong thư viện.
2. Trên điện thoại, bật **Tùy chọn nhà phát triển** và **Gỡ lỗi USB**, cắm cáp vào laptop.
3. Chọn điện thoại ở thanh trên rồi bấm **Run**.

## Thiết lập trong app

1. Chạy `python -m loa chay` trên laptop, nhập dòng **Địa chỉ cho điện thoại** vào app.
2. Bấm **Lưu và đọc thử 50.000 đồng**. Điện thoại phải đọc được trước khi làm tiếp.
3. Bấm **Mở cài đặt quyền** và cho phép "Loa chuyển tiền" đọc thông báo.
4. Bấm **Gửi thông báo giả**. Lần này app chạy đủ cả quy trình như khi có thông báo thật.
5. Khi app ngân hàng đã gửi ít nhất một thông báo, tên app hiện ở mục 3. Đánh dấu để cho phép đọc.

## Khi gặp lỗi

- **Không bật được quyền đọc thông báo:** Android 13 trở lên có thể chặn app cài ngoài cửa hàng.
  Vào thông tin ứng dụng, mở menu ⋮ và chọn cho phép cài đặt bị hạn chế, rồi bật lại quyền.
- **Nhật ký báo lỗi kết nối:** xem phần "Điện thoại không nối được laptop" trong [iphone.md](iphone.md).
- **Tắt màn hình một lúc thì không đọc:** tắt tối ưu hóa pin cho app này.
