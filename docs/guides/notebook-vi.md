# Tạo thí nghiệm bằng notebook (nhà nghiên cứu)

Notebook là cách chính để tạo một thí nghiệm ES trên lab HeteroES. Bạn tự viết phần dữ liệu, chọn mô hình, viết hàm chấm
điểm (reward) bằng Python, rồi gửi lên lab. Lab giao việc cho các máy GPU đã được duyệt và ghi lại mọi thứ.

Notebook **không chạy trên máy GPU**: nó chạy trên máy của bạn (laptop cũng được, không cần GPU) và chỉ gửi thí nghiệm
lên lab. Cần Python 3.12, Internet và khoảng 2 GB trống (mô hình mẫu khoảng 1 GB và bộ dữ liệu GSM8K).

Trước khi bắt đầu, lab phải sẵn sàng (xem [lab-setup-vi.md](lab-setup-vi.md)):

- đã có workspace, và tài khoản của bạn thuộc workspace đó;
- coordinator và ít nhất một worker đã được duyệt, đang **ONLINE** và **ON** (trang **Workers**);
- hàng đợi đã mở (**Operations**).

## 1. Cài đặt

Thay `<lab>` bằng địa chỉ lab của bạn, ví dụ `https://lab.heteroes.site`. Notebook và gói SDK của lab nào cũng như nhau
nếu cùng phiên bản.

### Linux hoặc macOS

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh && source ~/.local/bin/env
uv venv -p 3.12 ~/heteroes-notebook
uv pip install -p ~/heteroes-notebook "<lab>/notebooks/heteroes-0.0.1-py3-none-any.whl" huggingface_hub datasets jupyterlab
mkdir -p ~/heteroes-nb && cd ~/heteroes-nb
curl -fsSL -o researcher.ipynb "<lab>/notebooks/researcher.ipynb"
~/heteroes-notebook/bin/jupyter lab researcher.ipynb
```

| Lệnh | Làm gì |
| --- | --- |
| `curl … install.sh \| sh` | Cài `uv`, công cụ cài Python và gói Python, không đụng tới Python của máy. `source ~/.local/bin/env` cho terminal đang mở thấy lệnh `uv` ngay |
| `uv venv -p 3.12 ~/heteroes-notebook` | Tạo một môi trường Python 3.12 riêng (uv tự tải Python nếu thiếu). Không dùng nữa thì xoá thư mục này |
| `uv pip install -p … ` | Cài vào môi trường đó: **SDK HeteroES** (file `.whl` lấy từ lab), `huggingface_hub` (tải và ghim mô hình), `datasets` (tải GSM8K cho notebook mẫu), `jupyterlab` (mở notebook trên trình duyệt) |
| `mkdir -p … && cd …` | Tạo và vào thư mục làm việc |
| `curl … researcher.ipynb` | Tải notebook mẫu của lab |
| `…/bin/jupyter lab researcher.ipynb` | Mở notebook bằng Jupyter **của môi trường riêng** (nên notebook thấy SDK). Giữ terminal mở; Ctrl+C để tắt |

### Windows (PowerShell)

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"   # rồi mở lại PowerShell
uv venv -p 3.12 $HOME\heteroes-notebook
uv pip install -p $HOME\heteroes-notebook <lab>/notebooks/heteroes-0.0.1-py3-none-any.whl huggingface_hub datasets jupyterlab
mkdir $HOME\heteroes-nb; cd $HOME\heteroes-nb
curl.exe -fsSL -o researcher.ipynb <lab>/notebooks/researcher.ipynb
& $HOME\heteroes-notebook\Scripts\jupyter.exe lab researcher.ipynb
```

Nếu tải `.whl` hoặc `.ipynb` mà nhận về một trang HTML (file vài KB, mở ra thấy `<!doctype html>`), lab đó chưa phát hai
file này: tải từ `https://lab.heteroes.site/notebooks/` (cùng phiên bản) rồi vẫn kết nối tới lab của bạn ở bước 2.

## 2. Chạy notebook

Bấm vào một ô code, nhấn **Shift+Enter** để chạy rồi sang ô kế. Ô nào hỏi thì khung nhập hiện ngay dưới ô.

| Ô | Hỏi hoặc làm gì | Nhập gì |
| --- | --- | --- |
| 1. Connect | `Lab URL`, `Workspace name`, tài khoản, mật khẩu (không hiện chữ) | địa chỉ lab; tên workspace (Enter = workspace đầu tiên); tài khoản của bạn |
| | In danh sách máy GPU | các máy định dùng phải `online=True ON=True` |
| 2. Data | Tải GSM8K, chia train/validation/test | không |
| 3. Model | Ghim `Qwen/Qwen2.5-0.5B-Instruct` ở một commit | không |
| 4. Reward / sampler | Hàm chấm điểm và hàm chọn câu hỏi | sửa nếu muốn |
| 5. Settings | `Coordinator name or ID` | tên máy coordinator, ví dụ `3060-vast` |
| | `Worker names or IDs (comma-separated)` | các máy chấm điểm, ví dụ `3060-vast, 3060-thao` (coordinator cũng chấm được) |
| 6. Submit / watch | Gửi thí nghiệm, theo dõi | không; xem thêm ở trang **Experiments** |

Lần đầu nên chạy nhỏ để kiểm tra trọn vòng: trong ô `ESConfig(...)` đặt `population=8, generations=3`.

## 3. Tự cấu hình

| Tham số `ESConfig` | Ý nghĩa | Mặc định |
| --- | --- | --- |
| `population` | Số biến thể mỗi thế hệ | 8 |
| `generations` | Số thế hệ | 10 |
| `sigma` | Độ lớn nhiễu của mỗi biến thể | 1e-3 |
| `alpha` | Bước cập nhật trọng số | 1e-3 |
| `batch_size` | Số câu hỏi mỗi biến thể trả lời mỗi thế hệ | 16 (notebook lấy từ `lab.suggest`) |
| `max_new_tokens` | Độ dài câu trả lời tối đa | 256 |
| `decoder` | `"vllm_greedy_v1"` (nhanh, Linux/WSL2) hoặc `"strict_b22_v1"` (cùng token trên mọi GPU NVIDIA) | vLLM |
| `audit_rate` | Tỉ lệ biến thể được máy khác chấm lại (0–1) | 0.05 |
| `validation_interval` | Chấm tập validation mỗi bao nhiêu thế hệ | không |
| `backup_interval` | Lưu điểm khôi phục mỗi bao nhiêu thế hệ | 10 |
| `antithetic` | Dùng cặp nhiễu đối xứng (+/−) | False |
| `coefficient_rule` | Cách xếp hạng biến thể: `"zscore@1"` hoặc `"centered-rank@1"` | zscore |

Đổi bài toán: đổi mô hình ở `Model.from_hf(...)`, các hàng dữ liệu ở ô 2 (mỗi hàng là một dict có `prompt`; các trường
khác được chuyển nguyên cho hàm reward), và hàm reward (trả về một số cho mỗi câu trả lời). Hàm reward và sampler chạy
trên **coordinator**, nên mọi `import` phải viết **bên trong** hàm.

Với `vllm_greedy_v1`, hai GPU khác loại có thể chấm cùng biến thể ra điểm khác nhau, nên kiểm toán chéo chỉ có giữa các
máy cùng loại GPU và cùng runtime. Cần kiểm toán chéo giữa các loại GPU khác nhau thì dùng `strict_b22_v1` (chậm hơn).
Giải thích: [how-it-works-vi.md](how-it-works-vi.md#5-vì-sao-kết-quả-giống-nhau-từng-bit-quan-trọng).

Thiết kế của SDK khi gửi lên lab: [plan-sdk-lab-bridge.md](../design/plan-sdk-lab-bridge.md).
