# Nhận dạng và tổng hợp chữ số tiếng Việt

Huấn luyện mô hình nhận dạng 10 chữ số (0–9) bằng giọng một người, dùng
[SphinxTrain](https://github.com/cmusphinx/sphinxtrain) và
[PocketSphinx](https://github.com/cmusphinx/pocketsphinx).

## Cấu trúc

```
digit_vn/etc/     từ điển, mô hình ngôn ngữ, danh sách train (800) và test (200)
digit_vn/wav/     1000 file ghi âm (không đưa lên git)
thu_am/           trang thu âm chạy trên trình duyệt
docker/           môi trường biên dịch và huấn luyện
scripts/          check_data.py, build.sh, train.sh, recognize.sh
tests/            kiểm thử cho check_data.py
docs/             hướng dẫn thu âm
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

## Sử dụng

| Bước | Lệnh |
|---|---|
| 1. Thu âm vào `digit_vn/wav` | xem [docs/thu_am.md](docs/thu_am.md) |
| 2. Kiểm tra dữ liệu | `python3 scripts/check_data.py` |
| 3. Biên dịch công cụ | `bash scripts/build.sh` |
| 4. Huấn luyện và chấm tập test | `bash scripts/train.sh` |
| 5. Nhận dạng một file | `bash scripts/recognize.sh digit_vn/wav/07_00.wav` |

Mô hình nằm ở `digit_vn/model_parameters/digit_vn.ci_cont`, kết quả chấm ở `digit_vn/result/`.

## Kiểm thử

```bash
python3 -m unittest discover -s tests -v
```

## Giới hạn

Tập train và test đều là giọng của một người, nên tỉ lệ đúng trên tập test không nói lên
độ chính xác với người khác.
