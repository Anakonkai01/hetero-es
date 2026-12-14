# Tự học HeteroES bằng 17 notebook

Muốn thử ngay, mở [Tải về → Notebook](https://lab.heteroes.site/install?section=notebook), cài SDK và chọn
[bài 01](../../runtime/notebooks/researcher.ipynb). Bạn sẽ tạo câu hỏi tiếng Việt, thử cách chấm, xem cấu hình
8 biến thể × 3 thế hệ và đọc đồ thị minh họa. Chưa cần tài khoản hay GPU. Muốn **huấn luyện thật ngay trên CPU**,
chọn [bài 16](../../runtime/notebooks/16-cpu.ipynb).

## Chọn bài theo việc cần làm

[Tải cả bộ ZIP](https://lab.heteroes.site/notebooks/heteroes-notebooks.zip) và giải nén vào một thư mục mới để
các liên kết trong mục lục mở đúng bài. Mỗi bài cũng chạy độc lập. SDK tải riêng từ cùng lab. Nếu dùng lab của
nhóm, lấy ZIP và SDK tại trang **Tải về → Notebook** của nhóm.

| Bài | Bạn sẽ làm gì? |
| --- | --- |
| [00 · Mục lục](../../runtime/notebooks/00-muc-luc.ipynb) | Tìm theo công việc, tra API của `heteroes.sdk`, `heteroes.sdk_lab` và 36 trường `ESConfig` đến từng ô. |
| [01 · Lần đầu](../../runtime/notebooks/researcher.ipynb) | Đi từ bài toán cộng 3 đến gửi một lần chạy và đọc đồ thị. |
| [02 · Kết nối](../../runtime/notebooks/02-ket-noi.ipynb) | Chọn workspace, phân biệt máy đã ghép, đã được duyệt và đang cho phép đóng góp. |
| [03 · Dữ liệu](../../runtime/notebooks/03-du-lieu.ipynb) | Đổi tên cột CSV/JSONL, chia tập, phát hiện câu trùng, kiểm tra mã băm. |
| [04 · Mô hình](../../runtime/notebooks/04-mo-hinh.ipynb) | Ghim phiên bản trên Hub, dùng thư mục riêng, chọn cỡ lô và kiểm định máy. |
| [05 · Bộ chấm](../../runtime/notebooks/05-bo-cham.ipynb) | Thử cả 8 bộ chấm trên câu đúng, sai và sai định dạng. |
| [06 · Python](../../runtime/notebooks/06-ham-python.ipynb) | Viết hàm chấm, chọn câu và tính hệ số. Kiểm tra hàm khi tách khỏi notebook. |
| [07 · Tham số](../../runtime/notebooks/07-tham-so.ipynb) | So sánh seed, nhiễu đối xứng, cách xếp hạng, lịch alpha và sigma, momentum. |
| [08 · Giải mã](../../runtime/notebooks/08-bo-giai-ma.ipynb) | Chọn bộ giải mã, kiểu số, cách gom câu và vùng trọng số cập nhật, kể cả LoRA. |
| [09 · Theo dõi](../../runtime/notebooks/09-theo-doi.ipynb) | Thử lại sau khi mất mạng, mở lần cũ, theo dõi, hủy có xác nhận và xuất kết quả. |
| [10 · Nhiều GPU](../../runtime/notebooks/10-nhieu-gpu.ipynb) | Đo thời gian, so sánh 1 và nhiều GPU, đọc kết quả kiểm tra chéo. |
| [11 · Checkpoint](../../runtime/notebooks/11-checkpoint.ipynb) | Chọn điểm lưu bằng tập validation, chạy tiếp, xuất mô hình và đánh giá trên tập test. |
| [12 · GSM8K](../../runtime/notebooks/12-gsm8k.ipynb) | Thử dữ liệu nhỏ trước. Bật `TAI_GSM8K` khi muốn tải bộ dữ liệu từ Hub. |
| [13 · Countdown](../../runtime/notebooks/13-countdown.ipynb) | Kiểm tra biểu thức có dùng đúng các số đề bài cho và đạt mục tiêu. |
| [14 · Trắc nghiệm](../../runtime/notebooks/14-trac-nghiem.ipynb) | Soạn câu hỏi có lựa chọn và chấm theo nhãn đáp án. |
| [15 · Tiêu chí riêng](../../runtime/notebooks/15-tieu-chi-rieng.ipynb) | Chấm câu trả lời hỗ trợ khách hàng bằng hàm Python riêng. |
| [16 · CPU](../../runtime/notebooks/16-cpu.ipynb) | Tạo Qwen2 nhỏ, chạy ES thật hai thế hệ, nối thêm một và kiểm tra trọng số đầu vào. |

## Cài trên máy cá nhân

Dùng Python 3.12. Mở terminal trong thư mục đã giải nén, cùng cấp với `00-muc-luc.ipynb`. Các lệnh dưới
đây tạo môi trường riêng, cài SDK và mở JupyterLab bằng đúng Python vừa cài. Thay `https://lab.heteroes.site`
bằng địa chỉ của nhóm nếu cần.

### Linux hoặc macOS

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install "https://lab.heteroes.site/notebooks/heteroes-0.0.1-py3-none-any.whl" jupyterlab matplotlib huggingface_hub datasets
.venv/bin/python -m jupyter lab
```

### Windows với PowerShell

```powershell
py -3.12 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install "https://lab.heteroes.site/notebooks/heteroes-0.0.1-py3-none-any.whl" jupyterlab matplotlib huggingface_hub datasets
& .\.venv\Scripts\python.exe -m jupyter lab
```

Nếu bạn đã cài SDK cũ cùng số phiên bản, dùng Python của môi trường này chạy lại `-m pip install --force-reinstall
--no-deps "https://lab.heteroes.site/notebooks/heteroes-0.0.1-py3-none-any.whl"` rồi khởi động lại kernel.
Bài 16 cần cài thêm `-m pip install torch transformers safetensors tokenizers numpy` trong cùng môi trường.
Bài này tạo mô hình tại chỗ, dùng cổng nội bộ trên máy và lưu tệp trong một thư mục mới. Điểm của mô hình
ngẫu nhiên chỉ giúp kiểm tra chương trình.

Giữ terminal mở. Trong JupyterLab, chọn tệp rồi bấm **Shift+Enter** để chạy từng ô, hoặc **Run All** để
thử cả bài với giá trị gốc. Các ví dụ trên lab đánh dấu số minh họa. Khi đã sửa các công tắc để chạy thật,
hãy kiểm tra lại trước khi chạy lại toàn bài. Mở thư mục mới sẽ tạo biên nhận mới và có thể gửi thêm việc.

## Gửi lần đầu từ bài 01

Trước khi gửi, vào **Workspace** để kiểm tra tư cách thành viên. Trong **Máy GPU**, tìm máy điều phối
(coordinator) và máy chấm (worker) đã duyệt, đang trực tuyến và bật đóng góp. Kiểm tra hàng đợi đã mở ở
**Quản trị → Vận hành** với người quản trị. Nếu đang dựng lab, xem [hướng dẫn cài lab](lab-setup-vi.md).

| Ô | Thao tác và cách kiểm tra |
| --- | --- |
| `b01-01` đến `b01-03` | Xem đường dẫn Python và thư mục làm việc. Đọc ví dụ đúng và sai để kiểm tra bộ chấm trước khi tốn giờ GPU. |
| `b01-04` | Điền `LAB_URL`, `WORKSPACE` và đặt `DUNG_LAB = True`. Nhập tài khoản khi được hỏi. Giữ mật khẩu ngoài mã và tệp notebook. Đối chiếu danh sách máy. |
| `b01-05` | Đặt `TAI_MO_HINH = True` nếu đồng ý tải mô hình đã ghim từ Hub. Kiểm tra phiên bản và mã băm. |
| `b01-06` | Xem số lượt trả lời dự kiến. Giữ `population=8` và `generations=3` để thử. Với vLLM, để máy tự gom câu. |
| `b01-07` | Điền `COORDINATOR` và danh sách `WORKERS` bằng tên hoặc ID. Để `RUN_ID` trống và bật `GUI = True` khi được phép. Bước này có thể kiểm định máy và xếp việc vào hàng đợi. Lưu ID trả về rồi tắt `GUI`. |
| `b01-08` và `b01-09` | Bật `THEO_DOI` để theo dõi liên tục hoặc chạy lại hai ô để lấy kết quả mới nhất. Xem điểm trung bình, điểm tốt nhất và số việc đã xong trên mỗi máy. |

Để so sánh công bằng, chỉ thay một yếu tố mỗi lần. Nếu tăng quy mô, lab nhận 2–256 biến thể, 1–1.000 thế hệ,
1–1.024 câu mỗi lô và 1–2.048 token đầu ra. Khi SDK báo câu trùng, đối chiếu cả hai dòng được chỉ ra, kể cả
khác biệt về khoảng trắng. Chọn cấu hình bằng tập validation rồi mới dùng tập test để đánh giá cuối.

## Khi cần quay lại

- **Chỉ xem lần cũ**. Kết nối đúng workspace, điền `RUN_ID` ở ô gửi, giữ `GUI = False`. Có thể bỏ qua tải
  mô hình. Ngắt `run.watch()` chỉ dừng theo dõi. Nếu `partialTimeline` là `True` thì số việc theo GPU chỉ
  tính trên phần lịch sử còn giữ. Xem sổ ghi ở máy điều phối nếu cần số liệu đầy đủ.
- **Chưa biết lần gửi có thành công**. Giữ nguyên cấu hình và thư mục `receipt` chứa `lab-offer.json`, thử
  lại ô gửi như bài 09. Chạy lại ô chuẩn bị tạo thư mục mới. Nếu đã đổi kernel, trỏ `receipt` về thư mục cũ
  trước khi thử lại. Muốn một lần độc lập thì dùng thư mục khác.
- **Đang tạm dừng**. Dùng nút tiếp tục trong thí nghiệm trên web. Muốn tạo lần mới từ một checkpoint đã
  xác minh, mở bài 11, chọn `SOURCE_ID` và `POINT_ID`, kiểm tra mô hình và vùng trọng số rồi bật `GUI_TIEP`.
  Máy điều phối lấy trọng số trong lab. Laptop vẫn có thể gửi yêu cầu qua web.
- **Cần lấy trọng số**. Dùng `source.derive_model(...)` ở bài 11 với mô hình gốc và thư mục đích mới.
  Trọng số chỉ truyền qua mạng riêng. Nếu laptop chỉ kết nối qua Cloudflare, chạy bước xuất trên máy có
  LAN/Tailscale đến kho lab, rồi chép kết quả về.

Xem thêm [cách SDK gửi thí nghiệm](../design/plan-sdk-lab-bridge.md) và [cách lab kiểm tra chéo kết quả](how-it-works-vi.md).
