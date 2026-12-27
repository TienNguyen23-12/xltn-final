# Cài app Android

**Cách hoạt động:** app đọc thông báo ngân hàng → gửi nội dung sang laptop → laptop tạo giọng đọc rồi gửi lại
→ điện thoại phát ra loa.

Cần điện thoại Android 9 trở lên, cùng Wi-Fi với laptop. Làm lần lượt ba phần, phần trước chạy được rồi mới
làm phần sau.

## Phần A. Chạy máy chủ trên laptop

1. Chép hai thư mục ghi âm `tu` và `cau` vào `loa_chuyen_tien/data/`. Chúng không có trên GitHub.
2. Trong thư mục `loa_chuyen_tien`, chạy `python -m loa chay` và để cửa sổ đó mở.
3. Tìm dòng **Địa chỉ cho điện thoại**, ví dụ `http://192.168.1.10:8000`.
4. Trên điện thoại, mở Chrome, gõ địa chỉ đó rồi thêm `/noi?so_tien=72000`.

**Đạt khi:** điện thoại đọc "đã nhận bảy mươi hai nghìn đồng".

## Phần B. Cài app

### Cách 1: file APK có sẵn, không cần Android Studio

1. Trên GitHub, mở **Actions** → **android** → lần chạy mới nhất có dấu xanh.
2. Ở mục **Artifacts**, tải `loa-chuyen-tien-apk` (phải đăng nhập GitHub) rồi giải nén ra `app-debug.apk`.
3. Tải [SDK Platform-Tools](https://developer.android.com/tools/releases/platform-tools) và giải nén.
4. Trên điện thoại, bật **Tùy chọn nhà phát triển** và **Gỡ lỗi USB**, cắm cáp vào laptop, chọn cho phép.
5. Trong thư mục `platform-tools`, chạy `.\adb install đường_dẫn\app-debug.apk`.

Nên cài qua cáp. Mở file APK tải từ trình duyệt hay Zalo có thể bị Google Play Protect chặn, vì app xin quyền
đọc thông báo.

Nếu máy đã có bản cũ mà báo `INSTALL_FAILED_UPDATE_INCOMPATIBLE` thì gỡ bản cũ rồi cài lại.

### Cách 2: Android Studio

Bấm **Open**, chọn thư mục `android`, đợi tải xong thư viện, cắm điện thoại rồi bấm **Run**.

## Phần C. Thiết lập trong app

1. Nhập địa chỉ ở Phần A vào app, bấm **Lưu và đọc thử 50.000 đồng**. Điện thoại phải đọc được.
2. Bấm **Mở cài đặt quyền** và cho phép "Loa chuyển tiền" đọc thông báo, rồi quay lại app.
   App ghi **Đã cấp quyền** là được.
3. Bấm **Gửi thông báo giả**. Lần đầu máy hỏi quyền gửi thông báo, cho phép rồi bấm lại.
4. Thoát ra màn hình chính, nhờ người khác chuyển một khoản nhỏ.
5. Lần đầu app chưa đọc, vì chưa biết app ngân hàng. Mở lại app, đánh dấu tên ngân hàng ở mục 3, rồi thử lần nữa.

**Đạt khi:** điện thoại tự đọc lúc app không mở. Thử cả lúc khóa màn hình, ghi lại kết quả để đưa vào báo cáo.

Giọng đọc bắt đầu sau thông báo khoảng 1,5 giây, để không bị tiếng chuông thông báo đè lên.

## Khi gặp lỗi

| Hiện tượng | Cách xử lý |
|---|---|
| Không bật được quyền đọc thông báo | Android 13 trở lên có thể chặn app cài ngoài cửa hàng. Vào thông tin ứng dụng, mở menu ⋮, chọn cho phép cài đặt bị hạn chế, rồi bật lại quyền |
| Nhật ký báo lỗi kết nối | Xem dòng đầu của bảng "Khi gặp lỗi" trong [iphone.md](iphone.md) |
| Nhật ký ghi "Đã đọc" nhưng không nghe gì, hoặc nghe quá nhỏ | Tăng **âm lượng nhạc**. Nó tách riêng với âm lượng chuông và thông báo |
| Để một lúc thì không đọc nữa | Tắt tối ưu hóa pin cho app này. Nếu vẫn bị thì tắt rồi bật lại quyền đọc thông báo |

## Đã thử trên giả lập

Android 17 (API 37), ngày 26/12/2026, thông báo giả gửi từ một app khác:

| Tình huống | Kết quả |
|---|---|
| App chạy nền | Đọc |
| Màn hình tắt | Đọc |
| Vuốt bỏ app khỏi danh sách đa nhiệm | Đọc |
| Khởi động lại máy, không mở app | Đọc |
| Hai khoản tiền vào sát nhau | Đọc lần lượt |
| Tiền ra | Không đọc |
| App chưa được đánh dấu ở mục 3 | Không đọc |

Giả lập không có app ngân hàng thật và loa ngoài thật, nên vẫn phải thử trên điện thoại.
