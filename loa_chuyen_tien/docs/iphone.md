# Thiết lập iPhone

**Cách hoạt động:** iPhone nhận thông báo → gửi nội dung sang laptop → laptop tạo giọng đọc rồi gửi lại
→ iPhone phát ra loa. Ứng dụng **Phím tắt** có sẵn trên iPhone lo việc gửi và phát.

Cần iOS 27 trở lên. Xem tại **Cài đặt → Cài đặt chung → Giới thiệu**.

Làm lần lượt ba phần. Phần trước chạy được rồi mới làm phần sau.

## Phần A. Kiểm tra iPhone nối được với laptop

1. Trên laptop, vào thư mục `loa_chuyen_tien`, chạy `python -m loa chay` và để cửa sổ đó mở.
2. Tìm dòng **Địa chỉ cho điện thoại**, ví dụ `http://192.168.1.10:8000`. Các bước sau gọi đây là ĐỊA_CHỈ.
3. Cho iPhone vào cùng Wi-Fi với laptop.
4. Trên iPhone, mở **Safari**, gõ ĐỊA_CHỈ rồi thêm `/noi?so_tien=72000`.

**Đạt khi:** iPhone đọc "đã nhận bảy mươi hai nghìn đồng".

## Phần B. Tạo phím tắt "Loa chuyển tiền"

Phím tắt này có hai tác vụ: gửi nội dung sang laptop, rồi phát âm thanh nhận về.

1. Mở app **Phím tắt**, chạm **+** để tạo phím tắt mới, đặt tên `Loa chuyển tiền`.
2. Chạm **Thêm tác vụ**, tìm `URL`, chọn **Lấy nội dung của URL**.
3. Chạm vào ô URL trong tác vụ, gõ ĐỊA_CHỈ rồi thêm `/noi?im_lang=1`.
4. Chạm mũi tên nhỏ ở mép phải tác vụ đó để mở rộng (có bản iOS ghi **Hiển thị thêm**):
   - đổi `GET` thành `POST`;
   - ở **Yêu cầu nội dung**, chọn `JSON`;
   - thêm một trường mới kiểu văn bản. Ô bên trái (khóa) gõ `text`, ô bên phải gõ `GD: +72,000VND`.
5. Thêm tác vụ thứ hai: tìm `âm thanh`, chọn tác vụ phát âm thanh (tiếng Anh: Play Sound).
   Tác vụ này phải nhận kết quả của tác vụ trước, hiện là **Nội dung của URL**.
6. Chạm nút chạy ▶. Nếu iPhone hỏi quyền truy cập mạng thì chọn cho phép.

**Đạt khi:** iPhone đọc "đã nhận bảy mươi hai nghìn đồng".

## Phần C. Tự chạy khi có thông báo

**C1. Cho phím tắt nhận nội dung từ bên ngoài**

1. Mở phím tắt `Loa chuyển tiền`, mở rộng tác vụ **Lấy nội dung của URL**.
2. Ở dòng `text`, xóa chữ `GD: +72,000VND`.
3. Vẫn ở ô đó, chọn biến **Đầu vào phím tắt** (tiếng Anh: Shortcut Input) trong hàng gợi ý phía trên bàn phím.

Từ lúc này, bấm ▶ trực tiếp sẽ im lặng vì không có nội dung đưa vào. Như vậy là đúng.

**C2. Tạo tự động hóa**

1. Trong app **Phím tắt**, mở thẻ **Tự động hóa**, chạm **+**.
2. Chọn điều kiện **Khi tôi nhận được thông báo từ** (tiếng Anh: When I receive a notification from).
3. Chọn app. Lúc thử nên chọn app nhắn tin, chạy ổn mới đổi sang app ngân hàng.
   Không cần thêm bộ lọc. Nếu lỡ mở dòng "Tiêu đề chứa..." thì chạm **⊖** ở cuối dòng để bỏ.
4. Thêm tác vụ **Văn bản**. Trong ô, chèn biến **nội dung thông báo** (tiếng Anh: Notification Message).
   Không dùng biến tiêu đề, vì có người dùng báo rằng iOS 27 không đọc được tiêu đề.
5. Thêm tác vụ **Chạy phím tắt**, chọn `Loa chuyển tiền`. Mở rộng tác vụ này, đặt đầu vào là **Văn bản** ở bước 4.
6. Nếu có mục hỏi xác nhận trước khi chạy thì tắt đi.

**C3. Thử**

Thoát app nhắn tin, nhờ bạn nhắn `GD: +72,000VND`.

**Đạt khi:** iPhone tự đọc mà không phải chạm gì. Thử cả lúc mở khóa và lúc khóa màn hình, ghi lại
kết quả để đưa vào báo cáo.

## Khi gặp lỗi

| Hiện tượng | Cách xử lý |
|---|---|
| Phần A: Safari quay mãi hoặc báo không kết nối được | Kiểm tra hai máy cùng Wi-Fi và chương trình trên laptop còn chạy. Wi-Fi trường thường chặn các máy thấy nhau: bật điểm phát trên điện thoại rồi cho laptop nối vào |
| Hôm trước chạy, hôm nay không | Địa chỉ laptop đã đổi. Xem lại dòng **Địa chỉ cho điện thoại**, sửa trong phím tắt |
| Phần B: chạy xong nhưng im lặng | Laptop hiểu đây không phải tiền vào. Kiểm tra ô `text` có đúng `GD: +72,000VND` |
| Phần B: có lỗi ở tác vụ phát âm thanh | Dùng cách dự phòng bên dưới |

## Cách dự phòng: giọng có sẵn của iPhone

Nếu iPhone không phát được âm thanh laptop gửi về:

1. Trong tác vụ **Lấy nội dung của URL**, đổi `/noi?im_lang=1` thành `/api/phan-tich`.
2. Thay tác vụ phát âm thanh bằng tác vụ lấy giá trị từ điển, khóa là `cau`.
3. Thêm tác vụ đọc văn bản, chọn tiếng Việt.

Khi đó giọng đọc không phải của nhóm, nên phải ghi rõ trong báo cáo.

## iPhone chưa có iOS 27

Ở Phần C, dùng điều kiện **Tin nhắn** với nội dung có chứa `VND`. Cách này cần ngân hàng gửi SMS.
