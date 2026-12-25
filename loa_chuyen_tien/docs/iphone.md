# Thiết lập iPhone

iOS không cho app đọc thông báo của app khác, nên phần này dùng ứng dụng **Phím tắt** có sẵn.
Cần iOS 27 trở lên để Phím tắt chạy khi có thông báo. Tên nút trên máy có thể hơi khác bản dịch ở đây.

## 1. Kiểm tra kết nối

Chạy `python -m loa chay` trên laptop. Trên iPhone (cùng Wi-Fi), mở Safari và vào:

    http://ĐỊA_CHỈ_LAPTOP:8000/noi?so_tien=50000

Nghe được "đã nhận năm mươi nghìn đồng" thì làm tiếp.

## 2. Tạo phím tắt "Loa chuyển tiền"

Thêm lần lượt các hành động:

1. **Lấy nội dung của URL**
   - URL: `http://ĐỊA_CHỈ_LAPTOP:8000/noi?im_lang=1`
   - Phương thức: **POST**
   - Nội dung yêu cầu: **JSON**, thêm trường văn bản tên `text`, giá trị là **Đầu vào của phím tắt**
2. **Phát âm thanh**, chọn kết quả của bước 1

`im_lang=1` giúp phím tắt không báo lỗi khi thông báo không phải tiền vào: máy chủ trả về âm thanh im lặng.

Để thử, tạm thay giá trị `text` bằng `GD: +50,000VND` rồi bấm chạy. Lần đầu iPhone hỏi quyền truy
cập mạng nội bộ, chọn cho phép. Thử xong thì đổi lại thành **Đầu vào của phím tắt**.

## 3. Tạo tự động hóa

1. **Phím tắt → Tự động hóa → +**, chọn điều kiện khi nhận thông báo.
2. Chọn app. Lúc thử nên chọn app nhắn tin và nhờ bạn gửi `GD: +50,000VND`; chạy ổn mới đổi sang app ngân hàng.
3. Chọn chạy ngay, không hỏi xác nhận.
4. Hành động: **Chạy phím tắt** "Loa chuyển tiền", đầu vào là nội dung thông báo.

Thử cả khi **mở khóa** và **khóa màn hình**, ghi lại kết quả để đưa vào báo cáo.

## iPhone chưa có iOS 27

Dùng điều kiện **Tin nhắn** với mục "Tin nhắn có chứa", ví dụ `VND`. Cách này cần ngân hàng gửi SMS.

## Nếu iPhone không phát được file WAV

Dùng giọng có sẵn của iPhone làm phương án dự phòng:

1. **Lấy nội dung của URL** như trên, nhưng địa chỉ là `http://ĐỊA_CHỈ_LAPTOP:8000/api/phan-tich`
2. **Lấy giá trị từ điển**, khóa `cau`
3. **Đọc văn bản**, ngôn ngữ tiếng Việt

Khi đó giọng đọc không phải của nhóm, nên phải ghi rõ trong báo cáo.

## Điện thoại không nối được laptop

- Hai máy phải cùng Wi-Fi. Wi-Fi trường thường chặn các máy thấy nhau; khi đó bật điểm phát trên
  một điện thoại rồi cho laptop nối vào.
- Lần đầu chạy, Windows hỏi có cho Python dùng mạng không: chọn cho phép với **mạng riêng**.
- Địa chỉ laptop có thể đổi khi đổi mạng. Xem lại dòng "Địa chỉ cho điện thoại" mỗi lần chạy.
