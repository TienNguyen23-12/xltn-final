# Nhận dạng và tổng hợp chữ số tiếng Việt

- **Nhận dạng** 10 chữ số (0–9) bằng mô hình Markov ẩn, dùng
  [SphinxTrain](https://github.com/cmusphinx/sphinxtrain) và
  [PocketSphinx](https://github.com/cmusphinx/pocketsphinx).
- **Tổng hợp** chuỗi chữ số bằng pitch và hệ số LPC.
- **Loa đọc thông báo chuyển tiền** cho Android và iPhone, giọng ghép từ câu thu sẵn bằng pitch và LPC.

## Cấu trúc

```
digit_vn/etc/     từ điển, mô hình ngôn ngữ, danh sách train (800) và test (200)
digit_vn/wav/     1000 file ghi âm (không đưa lên git)
thu_am/           trang thu âm chạy trên trình duyệt
loa_chuyen_tien/  loa đọc thông báo chuyển tiền: chương trình Python, app Android, kiểm thử và tài liệu riêng
docker/           môi trường biên dịch và huấn luyện
scripts/          build.sh, train.sh, recognize.sh, check_data.py, synthesize.py và các lớp dùng chung
tests/            kiểm thử
docs/             hướng dẫn thu âm, cách tổng hợp, nhật ký
sphinxtrain/      submodule
pocketsphinx/     submodule
```

## Cài đặt

Dùng Ubuntu 24.04 (máy thật hoặc WSL), vì PocketSphinx cần CMake 3.25 trở lên.
Trên Windows, cài WSL bằng `wsl --install -d Ubuntu-24.04`.

```bash
sudo apt update
sudo apt install git build-essential cmake perl python3 python3-numpy python3-scipy
```

Tải mã nguồn **bên trong Linux/WSL**:

```bash
git clone https://github.com/TienNguyen23-12/xltn-final.git
cd xltn-final
git submodule update --init
```

Không dùng `--recursive`: SphinxTrain có một submodule con cần khóa SSH.

Phần tổng hợp chỉ cần Python, numpy và scipy, nên chạy được thẳng trên Windows.

## Nhận dạng

| Bước | Lệnh |
|---|---|
| 1. Thu âm vào `digit_vn/wav` | xem [docs/thu_am.md](docs/thu_am.md) |
| 2. Kiểm tra dữ liệu | `python3 scripts/check_data.py` |
| 3. Biên dịch công cụ | `bash scripts/build.sh` |
| 4. Huấn luyện và chấm tập test | `bash scripts/train.sh` |
| 5. Nhận dạng một file | `bash scripts/recognize.sh digit_vn/wav/07_00.wav` |

Mô hình nằm ở `digit_vn/model_parameters/digit_vn.ci_cont`, kết quả chấm ở `digit_vn/result/`.

## Tổng hợp

```bash
python3 scripts/synthesize.py 0912 so.wav
```

Cách hoạt động và tùy chọn cao độ: [docs/tong_hop.md](docs/tong_hop.md).

## Loa đọc thông báo chuyển tiền

Khi điện thoại nhận thông báo có tiền vào, loa đọc to số tiền, ví dụ "đã nhận bảy mươi hai nghìn đồng".
Phần này chạy độc lập, chỉ cần Python và numpy:

```bash
cd loa_chuyen_tien
python3 -m loa chay
```

Cách cài đặt, thu âm và nối điện thoại: [loa_chuyen_tien/README.md](loa_chuyen_tien/README.md).

## Kiểm thử

```bash
python3 -m unittest discover -s tests -v
cd loa_chuyen_tien && python3 -m unittest discover -s tests -t . -v
```
