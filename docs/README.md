# Tài liệu HeteroES — đọc gì, ở đâu

Mới tới? Đọc [README](../README.md) (hệ thống là gì, chọn đường), rồi [hệ thống chạy thế nào](guides/how-it-works-vi.md).

## 0. Theo người đọc

| Bạn là | Đọc theo thứ tự |
| --- | --- |
| Người đọc báo cáo, xem slide và demo | [Sản phẩm cuối kỳ](final/README.md) |
| Người muốn xem video hướng dẫn | [16 video tiếng Việt](final/videos/README.md) |
| Người muốn thử ES trên GPU của mình | [demo-vi.md](guides/demo-vi.md) |
| Chủ máy GPU cho lab mượn | [quickstart-vi.md](guides/quickstart-vi.md) → [how-it-works-vi.md](guides/how-it-works-vi.md) §4 |
| Nhóm muốn dựng lab riêng | [Video cài lab, coordinator, worker](https://raw.githubusercontent.com/Anakonkai01/hetero-es/evidence-archive/docs/evidence/2026-12-14-sdk-notebooks/heteroes-lab-coordinator-worker-vi.mp4) → [how-it-works-vi.md](guides/how-it-works-vi.md) → [lab-setup-vi.md](guides/lab-setup-vi.md) → [quickstart-vi.md](guides/quickstart-vi.md) (nối máy GPU) |
| Nhà nghiên cứu chạy thí nghiệm | [17 notebook](guides/notebook-vi.md) → [Tra API theo ô](../runtime/notebooks/00-muc-luc.ipynb) → [runtime/README.md](../runtime/README.md) (SDK) → [plan-sdk-lab-bridge.md](design/plan-sdk-lab-bridge.md) → [thí nghiệm mẫu](../runtime/notebooks/experiments/README.md) |
| Người review hoặc sửa code | [REVIEW-GUIDE.md](REVIEW-GUIDE.md) → [AGENTS.md](../AGENTS.md) → [hợp đồng số học](../runtime/docs/numerical-contract.md) → [HANDOFF.md](HANDOFF.md) |
| Người vận hành lab chính | [local-lab-operations.md](guides/local-lab-operations.md) → [HANDOFF.md](HANDOFF.md) |

## 1. Trạng thái và review

Xem [quyết định đã duyệt về SDK, bộ cài và web](decisions-codex-2026-12-13.md) để đối chiếu với [bàn giao ban đầu](handoff-codex-2026-12-13.md).

| File | Là gì |
| --- | --- |
| [HANDOFF.md](HANDOFF.md) | Phiên bản đang chạy, bộ cài đã phát hành, kết quả gần nhất và việc còn mở. |
| [decisions-notebooks-2026-12-14.md](decisions-notebooks-2026-12-14.md) | Phạm vi 17 notebook đã duyệt, từ lab tới huấn luyện trên CPU. |
| [decisions-codex-2026-12-13.md](decisions-codex-2026-12-13.md) | Quyết định đã duyệt về notebook, bộ cài và giao diện web. |
| [handoff-codex-2026-12-13.md](handoff-codex-2026-12-13.md) | Lỗi tìm thấy khi thử 3 máy 13/12 (SDK, bộ cài, web) và cách làm việc với owner. |
| [REVIEW-GUIDE.md](REVIEW-GUIDE.md) | Hướng dẫn cho người review: thứ tự đọc, bản đồ module, bất biến không được phá. |
| [review/](review) | Kết quả review tháng 10 (FINDINGS-A, FINDINGS-B). |
| [acceptance/](acceptance/README.md) | Biên bản nghiệm thu M0–M6 của cây nguồn cuối kỳ `src-e1f1527a…` (37/37 cặp). |

## 2. Hướng dẫn dùng và vận hành — [guides/](guides)

| File | Là gì |
| --- | --- |
| [how-it-works-vi.md](guides/how-it-works-vi.md) | Hệ thống chạy thế nào: ba vai, một thế hệ, dữ liệu đi đường nào, vì sao cần giống từng bit, khi có sự cố. |
| [demo-vi.md](guides/demo-vi.md) | Tự cài và chạy một thí nghiệm ES trên GPU của mình trong khoảng 20 phút, không cần lab. |
| [quickstart-vi.md](guides/quickstart-vi.md) | Cho lab mượn GPU: Linux/WSL2 bằng một dòng lệnh, hoặc app Windows. |
| [notebook-vi.md](guides/notebook-vi.md) | Cài SDK, chọn bài, gửi lần đầu, mở lại và nối từ checkpoint. |
| [lab-setup-vi.md](guides/lab-setup-vi.md) | Dựng lab riêng trên Linux/WSL2 bằng một lệnh, tên miền Cloudflare riêng (`heteroes-lab`). |
| [worker-desktop-guide.md](guides/worker-desktop-guide.md) | App Worker cho Windows (strict/Hugging Face). |
| [server-desktop-guide.md](guides/server-desktop-guide.md) | App Lab Server Electron (chỉ dùng cho phát triển; không còn phát hành). |
| [local-lab-operations.md](guides/local-lab-operations.md) | Vận hành và phát hành lab chính `lab.heteroes.site`. |
| [frontend/README.md](../frontend/README.md) | Chạy web UI với backend phát triển hoặc lab thử nghiệm CPU. |
| [runtime/README.md](../runtime/README.md) | Điểm vào CLI, SDK, notebook và lệnh kiểm tra runtime. |
| [runtime/scripts/README.md](../runtime/scripts/README.md) | Các script chạy worker, xử lý dữ liệu, kiểm tra và phục hồi. |

## 3. Thiết kế và quyết định — [design/](design)

| File | Là gì |
| --- | --- |
| [lab-server-architecture.md](design/lab-server-architecture.md) | Năm chế độ backend, các lớp mã nguồn và nơi lưu dữ liệu. |
| [container-configuration.md](design/container-configuration.md) | Các chế độ triển khai và cấu hình từ môi trường. |
| [oidc-authentication.md](design/oidc-authentication.md) | Đăng nhập local và OIDC. |
| [s3-storage.md](design/s3-storage.md) | Lưu object bằng S3/MinIO và luồng truyền riêng. |
| [postgres-metadata-backup.md](design/postgres-metadata-backup.md) | Sao lưu và khôi phục metadata PostgreSQL. |
| [observability.md](design/observability.md) | Liveness, readiness, metrics và log của backend. |
| [operations-decisions-2026-10-23.md](design/operations-decisions-2026-10-23.md) | Quyết định vận hành (oomd, soak, UI chạy dài). |
| [resource-monitoring-design.md](design/resource-monitoring-design.md) | Thiết kế theo dõi tài nguyên. |
| [plan-sdk-lab-bridge.md](design/plan-sdk-lab-bridge.md) | Cách SDK gửi run vào lab và dùng notebook nghiên cứu. |
| [strict-integer-projection-design.md](design/strict-integer-projection-design.md) | Thiết kế phép chiếu số nguyên của engine strict. |
| [STRICT-PERFORMANCE-VLLM.md](design/STRICT-PERFORMANCE-VLLM.md) | So sánh tốc độ engine strict với vLLM (mục tiêu 80% đã đóng, không đạt). |

## 4. Ghi chú còn lại ở gốc `docs/`

- [SECURITY-NOTES.md](SECURITY-NOTES.md): ghi chú bảo mật (backend và giao diện nhắc tới tên file này).
- [RUNTIME-TODO.md](RUNTIME-TODO.md) lưu backlog nghiên cứu đầu tháng 10. Việc đang mở được ghi trong [HANDOFF.md](HANDOFF.md).
- [EVIDENCE-INDEX.md](EVIDENCE-INDEX.md): mục lục chứng cứ, sinh tự động từ nhánh `evidence-archive` bằng `scripts/build-evidence-index.py`. Đừng sửa tay.

Bản thân chứng cứ (hàng nghìn file) không nằm trên `main` mà ở nhánh `evidence-archive`. Các file cũ gỡ khỏi `main` ngày 12/12/2026 (kế hoạch review tháng 10, ghi chú phát hành 28/10, biên bản nghiệm thu của các cây nguồn cũ) nằm ở [đây](https://github.com/Anakonkai01/hetero-es/blob/evidence-archive/docs/archive/main-cleanup-2026-12-12/README.md).
