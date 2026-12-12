# Demo HeteroES cho người mới: từ máy trống đến một thí nghiệm ES chạy thật

Kịch bản này dành cho người lần đầu gặp HeteroES. Bạn tự cài mọi thứ trên máy của mình, chạy một thí nghiệm
Evolution Strategies (ES) thật trên GPU, và thấy mô hình ngôn ngữ học được một kỹ năng sau vài phút.

- **Thời gian:** cài đặt 10–20 phút (phần lớn là tải khoảng 8 GB thư viện, tùy mạng), chạy notebook khoảng 5 phút.
- **Không cần tài khoản nào:** mọi thứ chạy trên máy bạn, không gửi gì lên lab.
- **Đã chạy thử:** ngày 12/12/2026 trên RTX 5070 Ti 16 GB, Ubuntu, driver 595. Các con số mẫu bên dưới lấy từ lần đó.

## 0. Bạn sẽ làm gì

Mô hình Qwen2.5-0.5B-Instruct được giao bài nhân (ví dụ `498 * 7`) và phải trả lời **chỉ một con số trong
`\boxed{}`**. Lúc đầu nó hay trả lời sai định dạng. ES không dùng đạo hàm: mỗi thế hệ tạo 32 bản mô hình hơi khác nhau
(cộng nhiễu nhỏ vào trọng số), chấm điểm từng bản, rồi dịch trọng số về phía các bản điểm cao.

Notebook đi qua 8 bước: dữ liệu → mô hình → hàm chấm → cấu hình → chạy → đánh giá trên tập test → nối tiếp run.
Kết quả mẫu: sau 6 thế hệ (khoảng 2 phút), trên 300 câu test mô hình chưa thấy, số câu đúng tăng **từ 31,3% lên 52,7%**
và tỉ lệ đúng định dạng **từ 59,3% lên 100%**.

## 1. Máy cần có

| Thứ | Yêu cầu | Kiểm tra bằng |
|---|---|---|
| Hệ điều hành | Linux (ví dụ Ubuntu 24.04). Windows: dùng WSL2 với Ubuntu và làm mọi bước bên trong WSL | `uname -a` |
| GPU | NVIDIA. Đã thử RTX 5070 Ti 16 GB; GPU 12 GB (RTX 3060) có lẽ đủ nhưng chưa thử notebook này | `nvidia-smi` |
| Driver NVIDIA | Từ 580 trở lên (PyTorch 2.13 dùng CUDA 13.0). Trên WSL2, driver là driver của Windows | dòng `Driver Version` của `nvidia-smi` |
| Ổ đĩa | Còn trống khoảng 25 GB: thư viện khoảng 10 GB, mô hình 1 GB, mỗi lần chạy notebook ghi khoảng 9 GB vào `~/heteroes-demo` | `df -h ~` |
| Phần mềm | `git`, `curl` | `git --version` |
| Mạng | Tải được từ GitHub, PyPI và Hugging Face | |

## 2. Lấy mã nguồn

```bash
git clone --depth 1 https://github.com/Anakonkai01/hetero-es.git
cd hetero-es
```

`--depth 1` chỉ lấy bản mới nhất của nhánh `main`. Các bước sau đều chạy từ thư mục `hetero-es`.

## 3. Cài môi trường Python

HeteroES cần Python 3.12. Cách A tự tải Python 3.12 nên dùng được trên mọi máy Linux.

**Cách A (khuyên dùng): uv**

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh     # cài uv; mở terminal mới nếu lệnh uv chưa có
uv venv -p 3.12 .venv-demo
uv pip install -p .venv-demo -e "runtime[demo]"
```

**Cách B: Python 3.12 có sẵn** (Ubuntu 24.04: `sudo apt install python3.12-venv` trước)

```bash
python3.12 -m venv .venv-demo
.venv-demo/bin/pip install -U pip
.venv-demo/bin/pip install -e "runtime[demo]"
```

`runtime[demo]` cài HeteroES cùng đúng các phiên bản đã chạy thử: vLLM 0.32.0, PyTorch 2.13.0, Transformers 5.19.0,
cùng JupyterLab và matplotlib. Kiểm tra:

```bash
.venv-demo/bin/python -c "import torch, vllm; print(torch.__version__, vllm.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0))"
```

Kết quả mong đợi: `2.13.0+cu130 0.32.0 True NVIDIA GeForce RTX ...`. Nếu thấy `False`, xem mục 8.

## 4. Chạy notebook

```bash
.venv-demo/bin/jupyter lab runtime/notebooks/demo.ipynb
```

Trình duyệt mở JupyterLab. Chọn **Run → Run All Cells** và chờ khoảng 5 phút. Lần đầu, notebook tải mô hình
Qwen2.5-0.5B-Instruct (khoảng 1 GB) từ Hugging Face.

Mọi thứ notebook tạo ra nằm trong `~/heteroes-demo`. Muốn dùng thư mục khác, chạy
`HETEROES_DEMO_DIR=/duong/dan .venv-demo/bin/jupyter lab ...`. Nếu thư mục đã có từ lần chạy trước, notebook dùng lại
dữ liệu và mô hình đã tải, còn các run mới có tên theo giờ chạy.

Không có trình duyệt (máy chủ qua SSH)? Chạy cả notebook và lưu kết quả thành một notebook mới:

```bash
.venv-demo/bin/jupyter nbconvert --to notebook --execute --ExecutePreprocessor.timeout=1200 \
  --output-dir ~/heteroes-demo-out runtime/notebooks/demo.ipynb
```

## 5. Từng bước sẽ thấy gì

Đối chiếu với lần chạy ngày 12/12/2026 trên RTX 5070 Ti:

| Mục | Thấy gì | Thời gian |
|---|---|---|
| 1. Chuẩn bị | `Thiết bị: cuda NVIDIA GeForce RTX 5070 Ti` và `PyTorch 2.13.0+cu130 \| vLLM 0.32.0 \| bộ giải mã: vllm_greedy_v1` | 1 giây |
| 2. Dữ liệu | `3000 câu hỏi; {'mul3x1': 1500, 'mul2x2': 1500}`, câu đầu: `What is 498 * 7? ...` → đáp án `3486` | 1 giây |
| 3. Mô hình | Bảy tệp kèm SHA-256, ví dụ `model.safetensors fdf756fa7fcbe740…`. Mô hình gốc trả lời năm câu: `'5511'` (thiếu `\boxed{}`, sai), `'\boxed{3376}'` (sai), `'\boxed{5040}'` (đúng)... | vài giây, cộng thời gian tải |
| 4. Reward | Ba câu trả lời mẫu được chấm `[1.0, 0.1, 0.0]`: đúng số, đúng định dạng nhưng sai số, thiếu `\boxed{}` | tức thì |
| 5. Cấu hình | `{'population': 32, 'generations': 6, 'alpha': 0.0005, 'maxNewTokens': 24, 'decoder': 'vllm_greedy_v1'}` | tức thì |
| 6. Chạy | Biểu đồ reward cập nhật sau mỗi thế hệ: 0,208 → 0,321 → 0,368 → 0,553 → 0,411 → 0,471. Dòng cuối: `thế hệ 5: reward 0.471, ... trọng số mới e001e1bdbea9…` | 2–3 phút (17–25 giây mỗi thế hệ) |
| 7. Đánh giá | `mô hình gốc đúng 31.3% đúng định dạng 59.3%` và `sau 6 cập nhật đúng 52.7% đúng định dạng 100.0%`; `sửa đúng 68, làm sai 4, McNemar p = 4.6e-16` | khoảng 25 giây |
| 8. Nối tiếp | `thế hệ 0 của run B bắt đầu từ e001e1bdbea97f6d … = ĐÚNG trọng số cuối của run A`; run B: 52,7% → 53,7% | khoảng 1,5 phút |
| 9. Gửi lên lab | Không chạy (`RUN_ON_LAB = False`) | |

Reward ở mục 6 là điểm trên một lô 32 câu train khác nhau mỗi thế hệ, nên lên xuống. Con số đáng tin là mục 7: tập test
cố định, mô hình chưa từng thấy khi huấn luyện, có kiểm định thống kê. Mục 7 không chấm bằng mô hình đang nằm trong bộ
nhớ: nó dựng lại checkpoint **chỉ từ các bản ghi cập nhật trong ledger** và so mã băm từng thế hệ trước khi chấm.

Ở mục 6 và 8, các dòng `Capturing CUDA graphs` hay `Loading weights` (nền đỏ trong JupyterLab) là thanh tiến độ của
vLLM và Transformers, không phải lỗi.

## 6. Thử chạy lại: có ra đúng từng bit không?

Ngày 12/12, nhóm chạy notebook hai lần trên cùng máy RTX 5070 Ti, mỗi lần trong một thư mục mới. Cả chín mã băm trọng
số (sáu thế hệ của run A, ba của run B) và mọi reward đều trùng nhau, ví dụ run A kết thúc ở `e001e1bdbea9…`.

Bạn có thể tự thử: chạy notebook lần hai với `HETEROES_DEMO_DIR` khác, rồi so dòng `trọng số mới ...` ở mục 6.

- **Cùng loại GPU và cùng phiên bản thư viện như trên:** kỳ vọng ra đúng `e001e1bdbea9…`.
- **GPU khác loại:** vLLM có thể chọn từ khác ở những chỗ hai từ gần bằng điểm, nên reward và mã băm có thể khác lần của
  nhóm. Đó là giới hạn đã biết của bộ giải mã vLLM. Lớp trọng số vẫn đúng từng bit: từ ledger của bạn, ai cũng dựng
  lại được đúng chuỗi mã băm của bạn. Khi cần câu trả lời giống nhau trên mọi GPU, chọn bộ suy luận nghiêm ngặt
  (`decoder="strict_b22_v1"` trong `ESConfig`, chậm hơn, chỉ cho họ Qwen2, Llama, Mistral).

## 7. Xem bên trong một run

Mỗi run là một thư mục trong `~/heteroes-demo`, ví dụ `run-a-20261212-193315`:

| Tệp | Là gì |
|---|---|
| `recipe.json` | Những gì mọi máy phải thống nhất: tệp mô hình, nhiễu, σ, prompt, dữ liệu. Mã băm của nó nằm trong mọi candidate |
| `plan.json` | Lựa chọn của coordinator: số candidate, số thế hệ, α, cách tính hệ số, bộ chấm |
| `dataset.json` | Các câu hỏi, cách chia train/validation/test theo seed và mã băm |
| `ledger.sqlite` | Mọi candidate, lần thử, reward, **cả văn bản trả lời**, và bản ghi cập nhật của từng thế hệ |
| `events.jsonl` | Coordinator và worker đã làm gì, kèm thời gian |
| `published/` | Trọng số của vài thế hệ gần nhất, mỗi bản khoảng 943 MB với mô hình 0,5B |

Ví dụ, xem reward trung bình và mã băm từng thế hệ ngay từ ledger:

```bash
cd ~/heteroes-demo/run-a-*[0-9]
../../hetero-es/.venv-demo/bin/python -c "
import sqlite3
db = sqlite3.connect('ledger.sqlite')
for row in db.execute('SELECT generation, child_weights_sha256 FROM generation_update ORDER BY generation'):
    print(row[0], row[1][:16])
"
```

(Sửa đường dẫn `../../hetero-es` nếu bạn clone repo ở chỗ khác.)

## 8. Lỗi thường gặp

| Hiện tượng | Nguyên nhân và cách xử lý |
|---|---|
| `torch.cuda.is_available()` ra `False` | Driver NVIDIA cũ hơn 580 hoặc chưa cài. Cập nhật driver rồi khởi động lại. Trên WSL2, cập nhật driver phía Windows |
| Mục 1 in `vLLM chưa cài`, `bộ giải mã: hf_generate` | Môi trường không có vLLM (ví dụ cài thiếu `[demo]`). Notebook vẫn chạy bằng bộ giải mã của Hugging Face. Cài lại theo mục 3 để dùng vLLM |
| `CUDA out of memory` | Chương trình khác đang chiếm GPU. Xem `nvidia-smi`, tắt chúng, rồi **Kernel → Restart Kernel and Run All Cells** |
| Không tải được mô hình ở mục 3 | Kiểm tra mạng tới `huggingface.co`. Mô hình là `Qwen/Qwen2.5-0.5B-Instruct`, ghim theo một commit cố định |
| Chạy trên Windows thuần (không WSL2) | vLLM không chạy trên Windows thuần. Dùng WSL2 với Ubuntu |
| Lỗi `FileExistsError` ở mục 8 | Thư mục mô hình nối tiếp đã có từ một lần chạy dở. Chạy lại từ mục 6 để có run mới, hoặc xóa thư mục `...-model` đó |

## 9. Dọn dẹp

```bash
rm -rf .venv-demo ~/heteroes-demo                                      # khoảng 10 GB + 9 GB mỗi lần chạy
rm -rf ~/.cache/huggingface/hub/models--Qwen--Qwen2.5-0.5B-Instruct   # mô hình đã tải, khoảng 1 GB
uv cache clean                                                         # nếu dùng cách A
```

## 10. Đi tiếp

- **Thí nghiệm của bạn:** đổi dữ liệu, hàm chấm, mô hình hoặc phần tham số được học theo
  [hướng dẫn Recipe v3](../../runtime/docs/v3-local-runs.md).
- **Nhiều máy GPU qua lab dùng chung:** mục 9 của notebook gửi cùng thí nghiệm lên lab (cần tài khoản do quản trị viên
  duyệt). Xem [hướng dẫn SDK và lab](../design/plan-sdk-lab-bridge.md) và [ứng dụng Worker](worker-desktop-guide.md).
- **Vì sao làm thế này:** báo cáo của đề tài, liên kết ở [README](../../README.md).
