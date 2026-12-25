# Tổng hợp tiếng nói bằng pitch và LPC

Nhập một chuỗi chữ số, chương trình đọc từng số và ghi ra file WAV:

```bash
python3 scripts/synthesize.py 0912 so.wav
python3 scripts/synthesize.py 0912 so_cao.wav --pitch 1.3
```

`--pitch` nhân cao độ của giọng gốc, từ 0.5 đến 2.0. Độ dài câu không đổi.

## Các bước

1. **Lấy mẫu giọng** (`DigitVoice`): mỗi chữ số dùng bản ghi `0x_00.wav` trong `digit_vn/wav`.
2. **Cắt khoảng lặng** (`SilenceTrimmer`): ngưỡng nằm trên mức ồn nền của chính bản ghi 10% khoảng cách tới mức to nhất, chừa thêm 50 ms mỗi đầu.
3. **Phân tích** (`LpcAnalyzer`): mỗi 10 ms lấy một khung 30 ms và tính:
   - 18 hệ số LPC, bằng tự tương quan và giải hệ Toeplitz (thuật toán Levinson), mô tả khoang miệng;
   - độ lợi, lấy từ năng lượng phần dư;
   - chu kỳ pitch (`PitchDetector`), là độ trễ có tự tương quan cao trong khoảng 70–350 Hz. Bằng 0 nếu khung vô thanh.
4. **Dựng lại** (`LpcSynthesizer`): khung hữu thanh dùng chuỗi xung cách nhau một chu kỳ pitch, khung vô thanh dùng nhiễu trắng. Nguồn âm này đi qua bộ lọc toàn cực 1/A(z).
5. **Ghép** (`DigitSpeaker`): chuẩn hóa độ to từng số, chèn 120 ms im lặng ở giữa.

Đường pitch của giọng gốc được giữ nguyên hình dạng nên thanh điệu tiếng Việt vẫn còn sau khi đổi cao độ.

## Giới hạn

- Chỉ đọc được chữ số 0–9, đọc rời từng số. "12" đọc là "một hai", không phải "mười hai".
- Cần có file ghi âm trong `digit_vn/wav`.
- Nguồn xung đơn giản nên giọng nghe máy móc hơn giọng thật.
- Đưa thẳng file tổng hợp vào `recognize.sh`: nhận đúng 9/10 chữ số ở cao độ gốc, 8/10 ở 0.8 và 7/10 ở 1.3. Các lần sai (số 0, 1, 8) đều trả về rỗng, không nhầm sang số khác. Mô hình được train trên bản ghi 1,8 giây có nền phòng thu, còn file tổng hợp ngắn hơn và gần như không có khoảng lặng.
