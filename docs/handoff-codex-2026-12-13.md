# Handoff cho Codex — sau buổi thử 3 máy (13/12/2026)

Viết bởi Claude cho Codex. Chủ dự án (owner) giao lại phần sửa SDK, bộ cài và **trang web**. Đọc hết file này, rồi
**grill owner trước khi lập kế hoạch hay viết code** (xem mục 5). Luật làm việc: `AGENTS.md` (nhánh riêng, test trước,
không trailer `Co-Authored-By`, không push tag, không đổi trạng thái lab chính ngoài `scripts/local-lab.py`).

`main` lúc viết: `c355d0ed` + commit chứa file này. Bối cảnh hệ thống: [README](../README.md),
[how-it-works-vi.md](guides/how-it-works-vi.md), [HANDOFF.md](HANDOFF.md).

## 1. Buổi thử đã làm gì

Owner đóng vai người mới, chỉ biết repo GitHub:

| Máy | Vai | Cài bằng |
| --- | --- | --- |
| vast.ai RTX 3060 (container, không systemd, không Tailscale) | Lab Server + coordinator | `curl …/install-lab.sh \| bash`, Quick Tunnel (trycloudflare); coordinator bằng `HETEROES_COORDINATOR_HOST=172.17.0.2` |
| Máy Thảo, WSL2 RTX 3060 | worker (replay-only, qua địa chỉ compute công khai) | `curl …/install-worker.sh \| bash` |
| Laptop Linux của owner | nhà nghiên cứu, notebook | `uv venv` + wheel SDK từ lab + [notebook-vi.md](guides/notebook-vi.md) |

Kết quả: ghép cặp, duyệt, kiểm định và chạy thí nghiệm (vLLM, 2 máy) **chạy được**; nhưng gặp các lỗi dưới đây. Mọi
lỗi có ghi cách tái hiện và chỗ trong code. Dòng "Đã kiểm" = Claude đã đọc code hoặc thử thật; "Nghi" = chưa chứng minh.

## 2. SDK (`runtime/src/heteroes/sdk.py`, `sdk_lab.py`)

### S1. `Lab.suggest` gợi ý chunk FP32 cho run vLLM → lab từ chối (Đã kiểm, **ưu tiên cao**)

- `sdk_lab.py` `Lab.suggest` truyền cứng `EXACT_CHUNKS["float32"]` (16/32/64). Từ 12/12 decoder mặc định là
  `vllm_greedy_v1` = FP16, mà `v3/options.py` `exact_chunks("float16", …)` chỉ cho `(1,)`.
- Tái hiện: `researcher.ipynb` nguyên bản (ô 5 dùng `eval_chunk=hint.eval_chunk, eval_chunks=hint.eval_chunks`) →
  `submit` → `LabError: Lab HTTP 422: unsupported prompts per generate() call`. Lỗi đến **sau** khi đã upload dữ liệu và
  kiểm định máy (mất vài phút).
- Hướng sửa: `suggest` nhận `decoder`/`eval_dtype` (hoặc nhận `ESConfig`) và dùng `exact_chunks(eval_dtype, decoder)`;
  với vLLM không gợi ý chunk (vLLM tự gom lô). Sửa `runtime/notebooks/researcher.ipynb` và
  `frontend` (khung `NotebookGuide` trên trang tạo thí nghiệm nếu có dùng chunk). Test ghép `suggest` → `ESConfig` →
  `options.validate` cho từng decoder — đó là lỗ hổng test khiến lỗi lọt.

### S2. SDK không tự kiểm tra cấu hình trước khi upload (Đã kiểm)

- `population=1000` → 422 `candidatesPerGeneration … less than or equal to 256` (giới hạn ở
  `backend/core/request_models.py`: population 2–256, generations 1–1000, batch 1–1024, max_new_tokens 1–2048…).
- Prompt trùng (trong hoặc giữa các split) → 422 `a prompt appears twice` **sau khi đã upload**.
- Hướng sửa: `ESTrainer`/`lab_spec` kiểm tra giới hạn và `Dataset.from_rows` báo prompt trùng (kèm prompt nào, split
  nào) ngay trên máy, trước mọi request. Giới hạn nên lấy từ một nguồn chung với backend, không chép số.

### S3. Lấy checkpoint về máy nhà nghiên cứu cần đường mạng riêng (Đã kiểm qua code, chưa chạy)

- `Run.derive_model` → `v3/derive.py lab_source` → `POST /api/v1/recovery-points/<id>/download-plan` → URL ký của
  `backend/storage/local_backend.py download_url` = `privateComputeUrl` (ở buổi thử: `http://172.17.0.2:8765`). Laptop
  không có Tailscale **không tải được**. Nút tải trên web (`cloud-downloads` ticket → 303) cũng dẫn về URL đó.
- Đây là quyết định cũ của owner (22/10: trọng số không đi qua Cloudflare; `public_study_url` chặn trọng số). Cần
  **hỏi owner** có muốn đường tải trọng số qua địa chỉ công khai cho nhà nghiên cứu không (giới hạn dung lượng? chỉ
  điểm cuối?), hay chỉ cần báo lỗi rõ ràng + hướng dẫn tải trên máy coordinator (lệnh ở mục 6).
- Ít nhất: `derive_model` gặp URL riêng không tới được phải báo rõ "cần LAN/Tailscale tới lab" thay vì timeout.

### S4. Notebook mẫu và docs

- `researcher.ipynb` cần sửa theo S1; thêm ô xem kết quả (bảng `timeline()["jobs"]` theo máy, biểu đồ reward) — owner
  hỏi "theo dõi trong notebook thế nào", câu trả lời hiện chỉ có trong chat.
- `docs/guides/notebook-vi.md` (mới 13/12) cập nhật theo S1–S3.

## 3. Bộ cài lab / worker

| # | Lỗi | Chỗ | Trạng thái |
| --- | --- | --- | --- |
| L1 | Bộ cài lab không đưa `web/notebooks/researcher.ipynb` và wheel SDK vào web; `/notebooks/*.whl` trả `index.html` (200 text/html) nên `pip install` lỗi khó hiểu. Bản Electron cũ có (`scripts/build-apps.sh`: `pip wheel --no-deps --no-build-isolation` bằng python `heteroes-match`, `.venv-backend` thiếu setuptools) | `scripts/build-lab-server.py`; `backend/api/web.py web_page` trả index.html cho mọi đường dẫn không có file | Lab chính đã vá tay `frontend/dist/notebooks/` 13/12. Nên: thêm vào bundle + test; `web_page` trả 404 cho đường dẫn có đuôi file (`.whl`, `.ipynb`…) |
| L2 | `heteroes-worker setup` chạy lại sau lần ghép lỗi quên ý định coordinator (thành worker nếu không gõ lại `--coordinator --host`); không có `--lab` thì gợi ý lab chính | `runtime/src/heteroes/product/worker_cli.py` | Đã kiểm |
| L3 | Lỗi ghép cặp nói "Devices page" và `lab.heteroes.site`; không nói **mỗi mã chỉ dùng cho một máy** (owner dùng lại mã của vast cho máy Thảo); ô nhập mã ẩn hoàn toàn nên không biết đã dán chưa | `worker_terminal.py`, `worker_cli.py` | Đã kiểm |
| L4 | `heteroes-worker status` báo `Service stopped` khi worker chạy bằng `heteroes-worker run` trong tmux (container không systemd) | `worker_cli.py` | Đã kiểm |
| L5 | `~/.local/bin` không có trong PATH trên vast và WSL sau khi cài → `command not found`; bộ cài chỉ in nhắc | `install-worker.sh.in`, `install-lab.sh.in` | Đã kiểm |
| L6 | `heteroes-lab setup` không chọn được subdomain khác `lab.`/`compute.` | `backend/lab_server_cli.py` | Đã kiểm |
| L7 | Trang `/install` hiện dấu backtick nguyên văn trong vài câu | `frontend/src/pages/InstallPage.tsx` + translations | Đã kiểm |
| L8 | Duyệt máy đòi có workspace trước, người mới không biết; đã thêm chữ vào `connect_text` và guide, nhưng web vẫn không chỉ ra | Operations "Approve device" | Đã kiểm |
| L9 | `heteroes-worker uninstall` bỏ sót: linger (`loginctl enable-linger` do `on --keep-after-reboot` bật), `~/.local/share/heteroes-power`, cache vLLM/torch/triton/flashinfer/tilelang (`~/.cache/vllm`, `~/.triton`, `~/.nv`, `~/.tilelang`, `~/.humming`, `/tmp/torchinductor_<user>`), `~/.config/vllm`. Claude xoá tay trên máy Thảo 13/12 | `worker_cli.py uninstall`, `worker_service.py` | Đã kiểm |

## 4. Trang web (`frontend/`, `packages/product-ui/`)

Owner: *"trang web dở hơi, nhiều tính năng quá dư thừa, nhiều cái không hợp lý"*. Owner **chưa nói cụ thể** cái nào —
đó là việc của mục 5. Dưới đây là kiểm kê để làm câu hỏi, và các lỗi đã thấy.

### W1. Tab "Live and replay" trắng trong lúc run chạy qua Quick Tunnel (Nghi)

- Triệu chứng: trên lab vast (trycloudflare), tab Live trắng suốt lúc chạy, chỉ hiện khi run đã `COMPLETED`.
- Nghi: Quick Tunnel giữ SSE `/api/v1/experiments/<id>/stream` tới khi đóng; `hooks/useRunTimeline.ts` `await
  readStream` không bao giờ trả về và không lỗi nên **không bao giờ** chuyển sang polling (dù chú thích nói có
  fall-back). Claude thử dựng Quick Tunnel để chứng minh nhưng cloudflared không lên — chưa có bằng chứng.
- Hướng sửa (dù nguyên nhân là gì): hạn chờ sự kiện đầu tiên (vd 5 s) và hạn im lặng giữa các sự kiện, quá hạn thì
  abort stream và polling; backend gửi sự kiện đầu ngay khi mở stream. Kiểm bằng một Quick Tunnel thật.

### W2. Kiểm kê trang (để grill)

Menu trái (`components/layout/AppLayout.tsx`): Home, Get started, Dashboard, Workspace, Workers, Models, Experiments,
Artifacts, Events, (admin) Operations; thanh trên: nút Present, Refresh, trạng thái "Control API". Ngoài menu:
`/explain`, `/install`, `/profile`, `/experiments/compare`, trang chi tiết thế hệ và chi tiết biến thể.

| Trang | Làm gì | Câu hỏi cho owner (Claude thấy có thể trùng/thừa) |
| --- | --- | --- |
| Home `/` | giới thiệu, link Downloads | trùng Get started / Explain? |
| Get started | các bước bắt đầu | gộp với Home hoặc Install? |
| Explain `/explain` | giải thích ES bằng hình | giữ cho báo cáo hay bỏ? |
| Dashboard | thí nghiệm gần đây, sự kiện gần đây, GPU fleet, trạng thái thí nghiệm | trùng Workspace, Experiments, Events, Workers? |
| Workspace | danh sách + chi tiết workspace, thành viên | có cần trang riêng khi đã có ô chọn workspace ở menu? |
| Workers | máy của tôi, ghép cặp, máy trong lab, hàng đợi | đây là chỗ người mới hay lạc (mã ghép ở đây, duyệt ở Operations) |
| Models | mô hình đã đăng ký, kiểm định | SDK tự đăng ký và kiểm định khi submit — trang này còn cần gì? |
| Experiments | danh sách, tạo (notebook + form web), so sánh | form web nhiều tham số (`RuntimeConfiguration`, `V3Fields`…) có cần khi notebook là đường chính? Compare có ai dùng? |
| Chi tiết thí nghiệm | 6 tab: overview, live/replay, generations, config, events, artifacts | 6 tab có nhiều quá? artifacts tải không được khi không có đường riêng (S3) |
| Chi tiết thế hệ / biến thể | từng biến thể, seed, reward | cần cho nghiệm thu hay chỉ cho debug? |
| Artifacts | mọi file kết quả của workspace | trùng tab artifacts của thí nghiệm? |
| Events | toàn bộ sự kiện | trùng tab events + "Platform activity" ở Operations + Dashboard |
| Operations (admin) | duyệt tài khoản, duyệt máy, dịch vụ/hàng đợi/quarantine, backup, mở hàng đợi, hoạt động | quá nhiều thứ một trang; chữ "Recovery points… Metadata backups… Storage: configured" owner không hiểu |
| Present mode | chữ to, ẩn ID cho trình chiếu | còn cần sau buổi bảo vệ? |

Các điểm "không hợp lý" Claude thấy trong buổi thử (để hỏi xác nhận): mã ghép ở Workers nhưng duyệt ở Operations; mở
hàng đợi nằm sâu ở Operations bằng một checkbox dài; người mới phải tạo workspace trước khi duyệt máy mà không trang nào
nói; chữ trạng thái kỹ thuật ("Control API", "Runtime service", "Dispatch") không giải thích.

## 5. Cách làm với owner (bắt buộc)

1. **Grill trước, không code trước.** Nhiều vòng câu hỏi ngắn, bằng tiếng Việt, giải thích từ cơ bản (owner không tự
   viết docs). Hỏi theo từng trang ở W2: giữ / gộp / bỏ, và luồng người mới mong muốn từ lúc mở lab tới lúc có kết quả.
   Hỏi S3 (đường tải trọng số). Hỏi thứ tự ưu tiên giữa SDK, bộ cài, web.
2. Viết kết luận grill thành một file quyết định trong `docs/` trước khi lập kế hoạch; owner duyệt rồi mới code.
3. Xoá tính năng = xoá cả route, component, chuỗi dịch (`packages/product-ui/src/translations.ts`), test; backend
   endpoint chỉ xoá khi SDK và worker không dùng (grep `runtime/`).
4. Kiểm tra: `scripts/check-all.sh` (CPU, `CUDA_VISIBLE_DEVICES=''`); frontend `npm test`, `tsc`, `eslint`, i18n không
   thiếu chuỗi. GPU chỉ khi owner cho phép và `HETEROES_GPU_ACCEPTANCE=1`.
5. Phát hành lên lab chính: theo [local-lab-operations.md](guides/local-lab-operations.md); restart backend chỉ khi lab
   rảnh (backend lab chính đang chạy code cũ hơn `backend/api/web.py` hiện tại).

## 6. Thông tin phụ

- Lấy checkpoint trong cấu hình không Tailscale (chưa thử): chạy trên **máy coordinator** (tới được URL riêng), bằng
  Python của worker runtime: `R=$(ls -d ~/.local/share/heteroes-worker/runtimes/*/ | head -1); PYTHONPATH=$R/src
  $R/python/bin/python3.12 -s` rồi `Lab.connect(...)`, `lab.run(id).derive_model(Model.from_hf(...).path, out)`, rồi
  `scp` thư mục `out` về.
- Máy Thảo đã xoá sạch 13/12 ~19:00 (uninstall + dọn tay theo L9, linger tắt, `.bashrc` về mặc định, home 132K).
  Còn lại cho owner: huỷ máy vast.
- Lab chính `lab.heteroes.site`: web dist từ `d84646a3` + `notebooks/` vá tay; Windows Worker đã chuyển sang GitHub
  Release `worker-windows-20261127-472ef70f`.
