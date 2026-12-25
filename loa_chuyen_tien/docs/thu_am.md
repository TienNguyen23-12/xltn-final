# Hướng dẫn thu âm

Thu 128 file: 22 đơn vị × 5 lần và 18 câu đọc liền.

1. Chạy `python -m loa chay`, mở http://localhost:8000/thu-am bằng Chrome hoặc Edge.
2. Bấm **Bật micro và bắt đầu**.
3. Nhấn **Space**, đợi khung chuyển đỏ rồi đọc. Máy tự lưu và chuyển sang mục kế tiếp.
4. Thu xong khoảng 5 mục đầu thì nhấn **←** để quay lại và **P** để nghe thử. Ổn rồi hãy thu tiếp.
5. Thu hết thì chạy `python -m loa kiem-tra`, thu lại những mục bị báo lỗi.

Trang hiện 22 từ xoay vòng, không đọc 5 lần liền một từ, để giọng không bị đều đều.

## Lưu ý

- Một người đọc, thu trong một buổi, cùng micro và cùng khoảng cách.
- Đóng cửa, tắt quạt và máy lạnh. Nếu trang báo **nền ồn** thì đổi phòng hoặc để micro gần hơn.
- Đọc đúng chữ trên màn hình: **mốt** khác **một**, **tư** khác **bốn**, **lăm** khác **năm**, **mươi** khác **mười**.
- 18 câu đọc liền quan trọng nhất: máy lấy từ và cụm từ chủ yếu từ đây. Đọc đủ chữ; lệnh `kiem-tra` sẽ báo câu đọc thiếu.
- Câu đọc liền thì đọc tự nhiên như đang báo cho người bán hàng, không ngắt từng chữ.

## Chọn bản đọc khác

Phần này chỉ áp dụng cho từ đọc rời. Chương trình tự chọn bản không lỗi và có độ dài vừa phải nhất. Nếu bản khác nghe hay hơn, tạo
`data/chon.json` rồi chạy lại máy chủ:

```json
{"nghinf": 3, "ddoongf": 1}
```
