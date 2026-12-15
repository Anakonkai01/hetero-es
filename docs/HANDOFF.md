# HeteroES — current state

Checked on the project workstation on 2026-12-14. New here? Start with the [README](../README.md) and
[how it works](guides/how-it-works-vi.md). See the [documentation map](README.md) for guides, the
[review guide](REVIEW-GUIDE.md) for code ownership and the [evidence index](EVIDENCE-INDEX.md) for dated records.

## Phiên bản và trạng thái

| Phạm vi | Phiên bản | Kết quả kiểm tra |
| --- | --- | --- |
| Bản cuối kỳ | Commit `a9bdf6fa` (nhánh cũ `feat/final-2026-12`, đã gộp vào `main`), nghiệm thu trên `472ef70f` = cây nguồn `src-e1f1527a…` (27/11) | [37/37 cặp đạt](acceptance/STATUS-src-e1f1527a.md) (26 tại 5070 Ti, 8 trên 3060 WSL2, 3 trên 3060 Windows); M3 và M5 còn đúng hai cổng mở như B-021. Lượt 26/11 trên `src-3fce794a…` (`83480c6d`) cũng 37/37, với hai lần trượt có biên nhận: native thiếu `nvdisasm`, `strict-e2e` lần đầu 3060 khởi động chậm. [Checklist](acceptance/FINAL-2026-12-CHECKLIST.md). |
| Lab công khai | [lab.heteroes.site](https://lab.heteroes.site), bản `53dcaa0c` tại `~/.local/share/heteroes-lab/app`. Kho phục hồi `/mnt/sekai/HETEROES-LAB-KHONG-XOA/lab-storage-20261125`. | [Tải về](https://lab.heteroes.site/install?section=notebook) có 17 notebook, SDK và Lab Server Linux/WSL2 bản `20261214-53dcaa0c`. Giữ Worker Linux/WSL2 bản `20261214-ad5060f2`. Worker dùng vLLM 0.32.0, runtime `7a27ec04e3d7`. Giữ [bản Windows 20261127-472ef70f](https://github.com/Anakonkai01/hetero-es/releases/tag/worker-windows-20261127-472ef70f) và các bản trước trong `builds/`. Xem [hướng dẫn vận hành](guides/local-lab-operations.md). |
| Máy GPU của lab | Theo ghi nhận 13/12, `5070ti-nhan` là coordinator và worker cài tay, runtime `f4b86d49f513`. `5070ti-nhut` và `3060-quang` là máy mượn. `3060-quang-windows` dùng app 27/11. Máy Thảo (3060 WSL2) đã gỡ sau buổi thử 13/12. | Đợt 14/12 không cập nhật máy thật hoặc thay đổi quyền đóng góp. Kiểm tra trực tiếp trạng thái và quyền trên lab trước khi thao tác. |
| `main` | Mã phát hành `53dcaa0c` ngày 14/12 theo [quyết định về bộ notebook](decisions-notebooks-2026-12-14.md). | 17/17 notebook chạy trong kernel sạch, 24 bước kiểm tra đạt, đóng gói Linux và đối chiếu 24 tệp công khai. [Bằng chứng và giới hạn](https://github.com/Anakonkai01/hetero-es/blob/evidence-archive/docs/evidence/2026-12-14-sdk-notebooks/README.md). |
| Nhánh trên GitHub | Từ 12/12 chỉ còn `main` (mã nguồn và tài liệu) và `evidence-archive` (bằng chứng, báo cáo, tài liệu cũ). 58 nhánh cũ đã có trong `main` nên được xoá; hai nhánh chưa gộp được chuyển thành tag `archive/fix-human-review-single-model-2026-10-24` và `archive/experiment-monitoring-ui-2026-09`. | Bản sao lưu mọi nhánh trước khi xoá: `/mnt/sekai/heteroes-archive-20261212/hetero-es-github-all-refs-20261212.bundle` (máy nhà). |

## Kết quả của đợt cuối kỳ (24–26/11)

- Thí nghiệm qua lab nằm ở `runtime/notebooks/experiments/` (notebook tiếng Việt, [README](../runtime/notebooks/experiments/README.md)).
  E4 Countdown × Qwen2.5-1.5B trên 4 GPU: test 4 → 31/250 (p = 4,6·10⁻⁷), 151/151 audit khớp. Chủ dự án (26/11): không chạy
  thêm thí nghiệm học (E1, E2, E5); máy mượn dùng cho phép đo hệ thống.
- Trưa 26/11 với máy Thảo (3060 WSL2) và máy Nhựt (5070 Ti); máy Quang tắt.
  [Bằng chứng](https://github.com/Anakonkai01/hetero-es/blob/evidence-archive/docs/evidence/2026-11-26-borrowed-machines-system/README.md):
  - Llama-3.2-1B parity trên RTX 3060 khớp golden của 5070 Ti (PARITY OK).
  - Tốc độ cấu hình E4, điểm khôi phục 10 thế hệ: 1/2/3 GPU = 102,5/71,2/69,9 s mỗi thế hệ (trung vị); thêm 3060 gần như
    không nhanh hơn (vào việc trễ 28 s, 7,3 s/candidate).
  - Thử chịu lỗi trên lab (run `94d9b883`): kill -9, off, on + thêm lại máy Nhựt; run xong 16/16, audit 12/12. Tìm ra lỗi
    audit chờ hết hạn khi máy khác không hỏi việc → sửa ở `83480c6d`.
  - Chạy lại cùng kịch bản với worker mới (run `f8700fc5`): 0 lượt audit hết hạn (trước 4), thế hệ 8 từ 215 → 110 s,
    12–13 từ 228–237 → 138 s, audit 15/15. Máy vào lại vẫn tải lại 3 GB (1.113 s). Sau 15 phút coordinator **tự dọn**
    run này (18,53 GB, ổ 15 → 32 GiB). Bằng chứng: evidence-archive `a1d3e2b2` `fault-recheck/`.
- Mã mới trên nhánh: `4efd1596` + `099f20da` coordinator tự dọn run đã xong khi điểm mới nhất READY trên kho lab
  (`heteroes-worker clean --dry-run`, `HETEROES_KEEP_FINISHED_RUN_DATA=1` để tắt); `83480c6d` đóng lượt audit sau 30 s
  khi không còn máy nào có thể audit. Bundle worker `20261126-83480c6d`
  (`/mnt/Archive-2tb/HETEROES-LAB-KHONG-XOA/builds/20261126-83480c6d/cli`) đã phát hành và cài trên 3 máy (máy Thảo WSL
  cài tay như ghi ở mục Vận hành).
- App Worker Windows (27/11): `fdf359a3` thêm `cuda-bindings==13.4.3`, `cuda-pathfinder==1.8.3`, `nvidia-cuda-nvrtc==13.2.78`,
  `nvidia-cuda-nvdisasm==13.2.78` vào profile Windows và đặt `<python>\Lib\site-packages\nvidia\cu13\bin` lên đầu `Path`
  (`desktop/worker/electron/agent-env.cjs`); `472ef70f` cho cả hai app chừa 5 GiB trống trên ổ cài. Trên máy Quang (Windows 11,
  RTX 3060): cài từ trang tải, runtime trên `D:\HeteroES-Worker-data`, ghép + duyệt `3060-quang-windows`, qualification strict đạt,
  run `e6534a18` (app là worker duy nhất, 24/24) và `f76cdb6a` (cùng 5070 Ti, audit chéo 14/14), cài đè bản mới giữ nguyên
  thiết bị. [Bằng chứng](https://github.com/Anakonkai01/hetero-es/blob/evidence-archive/docs/evidence/2026-11-27-windows-worker-app-on-lab/README.md).
- Báo cáo cuối, slide, lời thuyết trình, clip demo và 16 video hướng dẫn (15/12) nằm trong [docs/final](final/README.md).
  Nguồn dựng báo cáo, dữ liệu kèm theo và các bản trước nằm trên nhánh `evidence-archive`:
  [nguồn](https://github.com/Anakonkai01/hetero-es/blob/evidence-archive/docs/evidence/2026-12-15-final-report-sources/README.md),
  [các bản trước](https://github.com/Anakonkai01/hetero-es/blob/evidence-archive/docs/evidence/2026-12-15-earlier-deliverables/README.md).

## Bộ notebook và hướng dẫn cài đặt ngày 14/12/2026

- [Hướng dẫn và mục lục 17 bài](guides/notebook-vi.md) có đường dẫn tải từng bài và ZIP.
  Bài 01 giữ tên `researcher.ipynb`. Bài 00 tra từng API và 36 trường `ESConfig`.
  Bài 16 chạy Qwen2 nhỏ trên CPU, so khớp trọng số cuối của lần đầu với đầu vào của lần kế tiếp.
- [Dựng lab](guides/lab-setup-vi.md) và [góp GPU](guides/quickstart-vi.md) đi cùng
  [video minh họa ba vai trò](https://raw.githubusercontent.com/Anakonkai01/hetero-es/evidence-archive/docs/evidence/2026-12-14-sdk-notebooks/heteroes-lab-coordinator-worker-vi.mp4). Web và API chạy trên lab thử, phần terminal phát lại câu hỏi
  của bộ cài. Máy GPU mô phỏng. Chưa nghiệm thu lại trên ba máy thật.
- Bài 01 và 12–15 gửi, gửi lại và mở lần cũ trong lab thử. Mỗi bài dùng cùng ID khi thử lại.
  Lab chính không có việc chạy, chờ, kiểm định hoặc giữ chỗ lúc cập nhật. Hàng đợi đã mở lại.
  Cập nhật web, SDK và bộ cài Lab Server. Giữ nguyên dịch vụ backend đang chạy cùng bản Worker đã phát hành.
- Nguồn các bài ở `runtime/notebooks/lessons/`. Chạy `python3 -I runtime/notebooks/build_researcher.py`
  từ gốc kho để tạo lại tệp và mục lục. Bộ đóng gói chỉ lấy các bài trong `catalog.json`.
  Thí nghiệm lịch sử và demo GPU vẫn tách riêng.

## Cập nhật SDK, bộ cài và web ngày 14/12/2026

[Quyết định](decisions-codex-2026-12-13.md) và [bằng chứng của bản `ad5060f2`](https://github.com/Anakonkai01/hetero-es/blob/evidence-archive/docs/evidence/2026-12-14-researcher-workflow/README.md).

- Đã triển khai các thay đổi từ [buổi thử ba máy](handoff-codex-2026-12-13.md). Người nghiên cứu tạo thí nghiệm
  bằng [notebook hoặc SDK](guides/notebook-vi.md). Mẫu mặc định 8 × 3, để vLLM tự gom câu, báo tham số sai
  và vị trí câu trùng trước khi tải dữ liệu. Có thể chọn checkpoint đã xác minh để tạo lần chạy mới.
  Muốn tải trọng số về máy vẫn cần kết nối riêng tới lab.
- Web gom ghép, duyệt và bật đóng góp ở **Máy GPU**. Chủ máy có thể ghép trước khi vào workspace.
  Cần là thành viên khi duyệt. Trong thí nghiệm, mở **Theo dõi**, **Kết quả** hoặc **Chi tiết**.
  Dữ liệu mẫu cấu hình cũ vẫn còn trong kho dữ liệu.
- Lúc phát hành không có lượt chạy, lượt chờ, kiểm định hoặc GPU giữ chỗ. Hàng đợi đã mở lại.
  Hai bộ cài Linux, hai gói nén, notebook và SDK trên tên miền công khai có mã SHA-256 khớp bản đóng gói.
  Đã kiểm tra 120 lượt hiển thị trên lab thử và 8 lượt công khai không đăng nhập.
- Đã cài cả hai bộ cài Linux từ trang công khai trong thư mục tạm, bỏ qua setup. Worker dùng bộ đệm
  đã kiểm mã băm của 185 gói và 7 tệp mô hình, cài môi trường Python mới. Bản lab cài thử đăng nhập
  được bằng SDK đi kèm trên máy cục bộ.
- Qua Quick Tunnel thật, trình duyệt nhận hai bản cập nhật bằng dữ liệu mô phỏng. Chỉ dữ liệu mô phỏng đi qua
  tunnel. Chưa chạy lại trên vast.ai hay xác minh xuất trọng số trong tình huống ba máy.

## Cập nhật 13/12/2026

- **Worker Linux/WSL2 cài sẵn vLLM 0.32.0** (`eb4f49eb`, `b26661e0`, `f6f07c7c`). File khoá `requirements-linux.txt`
  thêm 129 gói, đúng bộ gói của môi trường Worker máy nhà; 56 gói cũ giữ nguyên, profile Windows giữ nguyên từng byte
  (`build-worker-profile.py --platforms linux`). Cài bằng `pip --no-deps` vì vLLM đòi `torchaudio` không khớp torch.
  `install-worker.sh` nhận WSL2, từ chối WSL 1, nhắc cài `gcc` cho Triton. `heteroes-worker doctor` có dòng `vLLM`, tìm
  `nvidia-smi` của WSL ở `/usr/lib/wsl/lib` và không bao giờ khuyên cài driver Linux trong WSL. Đã cài sạch và tự kiểm GPU
  trên 5070 Ti và 3060 WSL2 (máy Thảo); 16 câu sinh qua `vllm_backend` cho cùng mã băm trên hai máy (mẫu nhỏ).
- **Lab Server không cửa sổ cho Linux/WSL2** (`4a120971`). `curl … install-lab.sh | bash` cài Python và gói CPU đã ghim,
  Caddy 2.11.7, cloudflared 2026.11.2 (`deploy/lab-tools.json`), rồi `heteroes-lab setup` hỏi địa chỉ LAN/Tailscale,
  admin, thư mục lưu, máy coordinator và cách vào từ ngoài (tên miền riêng trên Cloudflare → `lab.<miền>` +
  `compute.<miền>`, Quick Tunnel, hoặc chỉ mạng riêng), rồi tạo service `heteroes-labserver.service`.
  `heteroes-lab config domain|quick|private|coordinator` đổi thiết lập không cần sửa file. Lab mới tự phát bộ cài Worker.
  Kiến trúc không đổi: phần nặng vẫn qua mạng riêng. Đã thử thật trên máy nhà (thư mục và cổng riêng): cài, setup, đăng
  nhập, Quick Tunnel, chế độ chỉ mạng riêng, `doctor`; và `curl … | bash` từ địa chỉ công khai sau khi phát hành.
- **Coordinator và worker tách rõ** (`84ba17e1`, sau lần thử trên vast.ai làm chủ dự án nhầm vai): lệnh cài riêng cho
  coordinator (`HETEROES_COORDINATOR_HOST=<IP>`), setup in rõ đang ghép `WORKER` hay `COORDINATOR`, máy đã là worker mà
  chạy `setup --coordinator` thì báo `PAIRED_AS_WORKER`, không có Tailscale thì gợi ý IP của chính máy. `heteroes-lab
  connect` (cũng in ở cuối setup) cho cả hai lệnh. Trang `/install` của lab gom coordinator, worker, app Windows, Lab
  Server. App Worker Windows phát hành trên GitHub Releases (tag `worker-windows-20261127-472ef70f`, chủ dự án cho phép
  13/12), ghim ở `deploy/windows-worker.json`.
- Tài liệu cho người mới: README viết lại (hệ thống là gì, ba vai, chọn đường), [how-it-works-vi.md](guides/how-it-works-vi.md),
  [lab-setup-vi.md](guides/lab-setup-vi.md), quickstart viết lại theo bộ cài hiện tại.

## Cập nhật 12/12/2026

- Tối 12/12: notebook demo `runtime/notebooks/demo.ipynb` chạy lại được với vLLM mặc định, và có kịch bản cho người
  mới ([demo-vi.md](guides/demo-vi.md), README có mục "Try it"). Lỗi tìm ra khi chạy: `continue_from`/`derive` ghi
  tensor dùng chung của Qwen2.5-0.5B dưới tên `lm_head.weight` (cách của `safetensors.save_model`), vLLM không nạp
  embedding từ tên đó nên bộ giải mã từ chối mô hình nối tiếp. Nay `derive` ghi đúng tên như mô hình gốc, có kiểm thử.
  Extra `runtime[demo]` ghim vLLM 0.32.0, PyTorch 2.13.0, Transformers 5.19.0 (đã dry-run). Trên RTX 5070 Ti, notebook
  chạy 4–5 phút. Hai lần chạy trùng cả 9 mã băm. Tập test: số câu đúng tăng 31,3% → 52,7% sau 6 thế hệ. Mỗi lần chạy
  ghi khoảng 9 GB.
  Lần chạy cuối có trước khi hạ log vLLM xuống ERROR và thêm `ipywidgets`; sau thay đổi này notebook chưa chạy lại.
  Bằng chứng riêng ở `~/heteroes-experiments/newcomer-demo-20261212/`.
- Bản lab `29b5ae08` đã triển khai khi hàng đợi rảnh, cả ba dịch vụ hoạt động. Worker Linux bản
  `20261212-ed7162c6` lưu ở `~/.local/share/heteroes-lab/builds/20261212-ed7162c6/cli`. Đã kiểm tra mã
  băm bộ cài và gói tải công khai. Windows vẫn giữ bộ cài trước.
- Máy nhà cài riêng vLLM 0.32.0 và các thư viện bổ sung trong môi trường Worker `f4b86d49f513`.
  Không dùng gói torchaudio CUDA 13.0 với PyTorch CUDA 13.2. Khi thay môi trường, kiểm tra lại khả năng
  sinh câu, xuất và nạp lại mô hình, rồi xác nhận lab nhận `vllmVersion` từ máy.
- `check-all.sh` đạt ở `ed7162c6`. Sau khi sửa chuyển đổi bộ giải mã (`a029843c`), 123 kiểm thử frontend,
  TypeScript, ESLint, Prettier, bản dịch và kịch bản tạo thí nghiệm Chromium đều đạt.

- Nhánh `feat/vllm-main` ([ADR-015](../runtime/docs/adr/ADR-015-vllm-default-decoder.md)): bộ giải mã vLLM
  `vllm_greedy_v1` là mặc định của Recipe v3 (SDK, lab CLI, API, form web); `strict_b22_v1`, `hf_compact`, `hf_generate`
  vẫn chọn được. `hf_fp32_cpu_guard_v1` đã gỡ (chỉ còn là thí nghiệm trong bằng chứng cũ).
- Audit của run vLLM chỉ ghép hai worker cùng "lớp chấm" (loại GPU, bản vLLM/PyTorch/CUDA, cấu hình engine); không có
  cặp nào thì đóng audit ngay, không chờ 30 giây.
- Lab: mọi thiết bị được chọn phải báo `vllmVersion` trong self-test (Linux/WSL2); coordinator phải có GPU, giữ một
  engine vLLM nhỏ để kiểm định, kiểm tra và xuất mô hình. (13/12: Worker dòng lệnh Linux/WSL2 đã tự cài vLLM.)

- Kiểm tra ngày 12/12 trên một RTX 5070 Ti với hai worker cùng cấu hình khớp 16/16 lượt chấm lại. Khi thay
  tỉ lệ bộ nhớ, cả hai thế hệ đóng kiểm tra do thiếu worker phù hợp. Coordinator cập nhật trên GPU rồi xuất
  và nạp lại Qwen2.5-0.5B thành công. Mã băm, câu trả lời và điểm đều khớp trên 32 câu.
- [Số đo và giới hạn của phép thử](https://github.com/Anakonkai01/hetero-es/blob/evidence-archive/docs/evidence/2026-12-12-vllm-default/README.md).
  Giữ riêng kết quả 37/37 của tháng 11.
- [Hai máy vật lý ngày 12/12](https://github.com/Anakonkai01/hetero-es/blob/evidence-archive/docs/evidence/2026-12-12-vllm-mixed-3060/README.md).
  Dùng Worker Linux trên RTX 5070 Ti và môi trường tạm trên RTX 3060 WSL2 của Thảo, kết nối qua Tailscale.
  Không đăng ký thêm thiết bị vào lab công khai. Qwen2.5-0.5B, 30 biến thể × 200 câu, ba thế hệ.
  Trung bình hai thế hệ sau khởi động giảm từ 83,47 xuống 66,14 giây. RTX 3060 nhận 19/90 biến thể.
  Ở thế hệ đầu, 4/4 biến thể chuyển máy có điểm khác (278/800 câu trả lời khác). Không có cặp chấm lại
  cùng lớp. Lệnh `v3 eval` đã sửa ở `91f702b7` nạp đúng bộ giải mã, khớp cả 3 mã băm mỗi lượt chạy.
- Thử ngắt worker 3060 trong một lượt riêng qua managed runner. Sau 60,10 giây, 5070 Ti nhận lại việc.
  Worker 3060 khởi động lại với cache trống, xác minh hai cập nhật và chấm thêm 6 biến thể. Đủ 60/60
  kết quả, một lần hết hạn, xuất và nạp lại đạt trên 32 câu. Đã xoá môi trường tạm bên WSL2.
  Bộ kiểm thử CPU `runtime/tests/v3` đạt 437, bỏ qua 7. Bản sửa CLI đánh giá ngoại tuyến nằm trên
  `main`. Lab công khai và bộ cài giữ nguyên phiên bản ghi ở bảng trên.

## Cập nhật 10/12/2026

- Mã mới trên `main`:
  - bộ giải mã vLLM thử nghiệm `vllm_greedy_experimental` (từ 12/12 là `vllm_greedy_v1`, mặc định; `runtime/src/heteroes/eval/vllm_backend.py`): Qwen3.5-4B chạy
    được nhờ bản sao FP16 chính xác cho tensor FP32 nhỏ (`A_log`), chế độ chỉ-mô-hình-ngôn-ngữ và cấu hình sinh suy ra như
    `from_pretrained`;
  - `strict_generic` v2 (`runtime/src/heteroes/strict/generic_mode.py`, còn là spike, chậm ~80–95 lần): công thức
    LayerNorm, GELU, tanh, sigmoid, erf.
- Bằng chứng 09–10/12 (vLLM giữa các GPU, vì sao tầng trọng số phải chính xác, đo B, M1/S trên 3 đời GPU, ES phân tán
  Qwen3.5-4B R1–R4 có tắt máy giữa chừng):
  [2026-12-10-mixed-gpu-qwen35-decoders](https://github.com/Anakonkai01/hetero-es/blob/evidence-archive/docs/evidence/2026-12-10-mixed-gpu-qwen35-decoders/README.md).
- Báo cáo v2 (tiếng Việt 70 trang, tiếng Anh 105 trang, PDF + DOCX):
  [2026-12-10-final-report-v2](https://github.com/Anakonkai01/hetero-es/blob/evidence-archive/docs/evidence/2026-12-10-final-report-v2/README.md).
  Bản nộp 04/12 nằm trong [các bản trước](https://github.com/Anakonkai01/hetero-es/blob/evidence-archive/docs/evidence/2026-12-15-earlier-deliverables/README.md).
- Coordinator Qwen3.5-4B ghi 8,4 GB trọng số mỗi thế hệ và cập nhật trên CPU (~20% thời gian một thế hệ): kiểm `df -h /`
  trước run 4B; nên thêm chế độ chỉ giữ K bản mới nhất.

## Vận hành cần nhớ

- Sau khi máy 5070 Ti khởi động lại (26/11), lab trả lời bình thường nhưng một run mới nằm ở hàng chờ mà không được giao
  (hàng chờ không bị giữ, không có giữ chỗ GPU). `python3 -I ~/.local/share/heteroes-lab/app/scripts/local-lab.py restart --python ~/.local/share/heteroes-lab/venv-backend/bin/python`
  khi lab rảnh làm hàng chờ chạy lại. Nguyên nhân chưa rõ; `local-lab.py stop` rồi `boot` (04:02 26/11) không tái hiện được
  (run thử được giao trong vài giây). Lần kẹt xảy ra sau một lần khởi động máy thật và ngay sau `heteroes-worker update`.
- Triển khai lab và phát hành bộ cài (web, Worker Linux, Lab Server): [local-lab-operations.md](guides/local-lab-operations.md#releasing).
- Coordinator không tự dọn dữ liệu của run đã kết thúc: một run 1,5B giữ khoảng 20 GB (trọng số, hai điểm khôi phục, bản
  xuất). Run đã xong được chuyển tay sang `/mnt/Archive-2tb/HETEROES-LAB-KHONG-XOA/coordinator-archive-20261125/`
  (26/11: `5f0c79f0`, `6131a0ad`, `d4214933`). Ổ hệ thống cần ≥ 25 GB trống trước một run 1,5B; nên làm tự dọn sau khi
  điểm cuối đã kiểm chứng trên kho lab.
- App Worker Windows: thư mục dữ liệu là `%APPDATA%\@heteroes\worker` (cố ý: script gỡ cài và Lab Server dựa vào tên này); chọn
  ổ khác trước khi cài khi ổ C: nhỏ. Điều khiển app không cần GUI: `--remote-debugging-port` + `window.worker.call` (xem bằng chứng 27/11).
- (Máy Thảo đã trả 10/12; giữ lại ghi chú dưới đây cho máy WSL2 khác.) Máy Thảo (WSL2): bộ cài worker khi đó từ chối WSL (từ 13/12 nhận WSL2). Cập nhật tay khi đó: tải `install-worker.sh`, bỏ dòng "WSL is not supported", chạy
  với `HETEROES_WORKER_HOME=~/.local/share/heteroes-c4-cpu HETEROES_SKIP_SETUP=1`, rồi `heteroes-worker selftest` (PATH và
  LD_LIBRARY_PATH có `/usr/lib/wsl/lib`) và `heteroes-worker restart`. Đừng chạy `heteroes-worker clean` ở đó: nghiệm thu
  3060-wsl dùng Python của runtime cũ `9a553d2dfae9`. Các tệp nghiệm thu nằm đúng đường dẫn của `acceptance/hosts.py`
  (thư viện kiểm thử ở `/tmp`, mất khi WSL khởi động lại: cài lại bằng pip `--target`).
- Môi trường `ai` có PEFT 0.19.1 (bản ghim 0.21.2): 4 kiểm thử `test_v3_qualification` chạy bằng môi trường này thất bại;
  không sửa môi trường `ai`.

## Technical scope

- The accepted B-021 source is `src-c9f8f9d8dc7966ca95b8c36104cffeaf2ccc030d595fc4ed71266f9c2bb92229`.
  [Acceptance reports](acceptance/README.md) bind receipts to the source identity.
- The lab form defaults new Recipe v3 runs to `vllm_greedy_v1` (ADR-015). For strict runs, D1 permits one worker to share its coordinator's GPU
  when two estimated weight sets fit the 90% VRAM budget. `strict_int8_lora_v1` is available through the standalone
  runner and SDK. Exact parity was measured on SM86 and SM120. The B-021 short32/chat128 receipts record
  10,107.1/9,967.3 token/s on the 5070 Ti and 3,104.3/2,919.5 on the 3060 WSL.
- The product database holds lab metadata. The coordinator owns each run's ledger and update records. Model, dataset,
  and recovery bytes and metadata backup payloads have separate storage owners. See
  [data ownership and recovery](design/lab-server-architecture.md#b-q2-where-data-and-backups-live).

## Commands

```bash
python3 scripts/accept.py list
python3 scripts/accept.py report
export ACCEPT_PYTHON="$HOME/miniforge3/envs/heteroes-match/bin/python"
CUDA_VISIBLE_DEVICES='' python3 scripts/accept.py run cpu package --keep
HETEROES_GPU_ACCEPTANCE=1 python3 scripts/accept.py run mutation gpu perf faults --keep
python3 -I "$HOME/.local/share/heteroes-lab/app/scripts/local-lab.py" status
```

For remote commands, see [the acceptance guide](acceptance/README.md). WSL and native Windows share a GPU and must run
serially. Check the workstation lab before any authorized GPU work.

## Việc còn mở (15/12/2026)

- Nghiệm thu `heteroes-lab` như người mới với 3 máy (máy nhà, máy Thảo WSL2, một máy vast.ai mới): lab, coordinator và
  worker trên máy khác nhau, một run đủ. Chưa thử: tunnel theo tên miền trên tài khoản Cloudflare thật, lab trên WSL2
  (WSL phải thấy địa chỉ Tailscale), lab hoặc coordinator trong container (không systemd: `--no-service`; Tailscale chế độ
  userspace có thể không có địa chỉ `100.x`).
- Cập nhật Worker máy nhà `5070ti-nhan` khi chủ máy cho phép. Bản cài hiện có ở [Tải về](https://lab.heteroes.site/install).
- Muốn kiểm tra chấm chéo vLLM giữa hai máy, cần hai GPU cùng loại, cùng phiên bản thư viện và cấu hình engine.
- Probe `strict-e2e` phụ thuộc thời điểm khởi động worker: nên cho thế hệ 0 chờ đủ hai worker.
- Báo cáo tiếng Anh, bộ câu hỏi phản biện và poster chưa cập nhật theo báo cáo cuối 15/12.
- Chưa đo HeteroES với vLLM trên bốn GPU cùng loại để so với ES at Scale.
- `strict_generic`: tăng tốc, thêm công thức cho conv/log/GroupNorm và các phép của Qwen3.5, nối vào kiểm định của lab.
- Coordinator đã kiểm tra cập nhật GPU trên 0,5B. Còn kiểm tra 4B và giới hạn số bản trọng số đã phát hành.
