# Cho lab mượn GPU — hướng dẫn nhanh (tiếng Việt)

Bạn có máy GPU NVIDIA và muốn góp sức cho một lab HeteroES (lab chính là <https://lab.heteroes.site>, hoặc lab của
nhóm bạn). Muốn tự dựng lab thì đọc [lab-setup-vi.md](lab-setup-vi.md). Muốn hiểu hệ thống trước thì đọc
[how-it-works-vi.md](how-it-works-vi.md).

## 1. Đăng ký và chọn cách cài

1. Vào đúng địa chỉ lab của nhóm, chọn **Đăng nhập → Tạo tài khoản**, đặt mật khẩu từ 8 ký tự. Tài khoản chờ quản trị viên duyệt.
2. Mở trang **Tải về** của lab (`<lab>/install`), trang chủ (mục *Góp GPU*) hoặc liên kết trên trang *Máy GPU*, chọn cách cài:

| Máy của bạn | Nên dùng | Nhận được loại run nào |
| --- | --- | --- |
| Linux (64-bit) | Dòng lệnh *Linux or WSL2* | vLLM (mặc định), strict, Hugging Face |
| Windows 10/11 | **WSL2 với Ubuntu**, rồi dòng lệnh như Linux | vLLM, strict, Hugging Face |
| Windows, không muốn dùng WSL2 | App *HeteroES Worker* cho Windows | chỉ strict và Hugging Face (không có vLLM) |

Cần: driver NVIDIA mới (580 trở lên), khoảng 25 GB trống, Internet cho lần cài đầu.

## 2. Linux và WSL2 (dòng lệnh)

Mở **Tải về → Máy GPU** trên lab bạn muốn góp máy. Nếu đây là máy điều phối, mở
**Tải về → Coordinator** và [điền IP máy điều phối](lab-setup-vi.md#trên-máy-coordinator).
[Xem demo ghép và duyệt từng máy](https://raw.githubusercontent.com/Anakonkai01/hetero-es/evidence-archive/docs/evidence/2026-12-14-sdk-notebooks/heteroes-lab-coordinator-worker-vi.mp4).

Dán dòng lệnh Linux/WSL2 vào terminal máy GPU. Dưới đây là ví dụ cho **worker của lab chính**.
Nếu góp máy cho nhóm riêng, sao chép lệnh trên lab của nhóm để tránh ghép nhầm.

```bash
curl -fsSL 'https://lab.heteroes.site/downloads/install-worker.sh' | HETEROES_DOWNLOADS='https://lab.heteroes.site/downloads' bash
```

Một lệnh làm hết: kiểm tra máy, cài Python và thư viện đã ghim (có vLLM 0.32.0), tự kiểm GPU, hỏi mã ghép cặp (tạo ở
*Máy GPU → Thêm GPU*), chạy nền như một service, chờ quản trị viên duyệt, rồi hỏi có bật ON không.

- vLLM cần trình biên dịch C: `sudo apt install gcc`. Thiếu `gcc` thì máy chỉ nhận run strict/Hugging Face, và
  `heteroes-worker doctor` chỉ cách sửa.
- Trên WSL2: cài driver NVIDIA **trên Windows**, đừng cài driver Linux trong WSL. WSL 1 không có GPU nên bị từ chối.
- Mỗi mã dùng một lần cho một thiết bị trong 10 phút. Nếu ghép lỗi, chạy lại
  `heteroes-worker setup` rồi tạo mã mới khi terminal hỏi. Lệnh nhớ lab, tên máy và vai đã chọn. Dùng `--no-coordinator` để đổi về worker trước khi ghép.
- Có thể ghép trước. Chủ máy phải vào workspace đích thì quản trị viên lab mới duyệt được trên **Máy GPU**.
  Quản trị lab vào **Duyệt máy GPU**. Khi đã duyệt, chủ máy vào **Máy của tôi → Bật đóng góp**. Nếu không có systemd, chạy `heteroes-worker run` trong tmux.
- Nếu thiếu PATH, dán lệnh `export PATH=...` bộ cài in ra vào terminal hiện tại. Chỉ đồng ý ghi cấu hình
  nếu muốn thêm đường dẫn cho các lần mở sau. Khi gỡ, các cache dùng chung và linger của tài khoản được giữ lại.

| Lệnh | Làm gì |
| --- | --- |
| `heteroes-worker status` | Máy đang làm gì: đã duyệt chưa, ON/OFF, đang trong run nào, GPU |
| `heteroes-worker on [--keep-after-reboot]` / `off` | Cho mượn / thôi cho mượn GPU |
| `heteroes-worker logs -f` | Xem log |
| `heteroes-worker doctor` | Kiểm tra driver, vLLM, đĩa, service, mạng tới lab, đồng hồ |
| `heteroes-worker update` | Cài bản mới nhất của lab |
| `heteroes-worker forget` / `uninstall` | Bỏ ghép cặp / gỡ hẳn |

Lệnh trên cài máy làm **worker**. Máy làm **coordinator** của lab (đúng một máy, Linux/WSL2, VRAM ≥ 11 GB) dùng lệnh riêng
có thêm `HETEROES_COORDINATOR_HOST=<địa chỉ LAN/Tailscale của máy đó>`: lấy ở trang **Tải về** (`<lab>/install`) hoặc
lệnh `heteroes-lab connect` trên máy lab. Xem [lab-setup-vi.md](lab-setup-vi.md#bước-3-nối-máy-gpu-coordinator-trước-rồi-worker).

## 3. App Windows

1. Tải file `.exe` ở trang **Tải về** của lab, hoặc ở mục
   [Releases trên GitHub](https://github.com/Anakonkai01/hetero-es/releases) (kèm mã SHA-256). Bộ cài **chưa ký số**: khi Windows báo "Windows protected your PC", bấm
   *More info* → *Run anyway*. Báo thiếu DLL thì cài *Microsoft Visual C++ x64 runtime* (app có đường dẫn).
2. Nhập địa chỉ lab, đăng nhập.
3. Bấm **Install isolated runtime** (chỉ lần đầu), rồi **Run compatibility check**: máy chạy thử GPU và so với kết quả
   chuẩn. Lỗi thì giữ OFF và gửi báo cáo cho quản trị viên.
4. Đặt tên máy, ghép cặp, chờ quản trị viên duyệt.
5. Bật ON khi muốn cho mượn GPU. Mỗi lần mở lại app, trạng thái về OFF.
6. Trước khi tắt máy: **Stop safely**, chờ app báo đã dừng, rồi **Quit safely**.

Thư mục dữ liệu là `%APPDATA%\@heteroes\worker`. Ổ C: nhỏ thì chọn ổ khác trước khi cài; app chừa lại 5 GB trống.

## 4. Máy ở mạng khác với lab

Không bắt buộc Tailscale. Nếu không thấy đường mạng riêng của lab, worker dùng địa chỉ công khai và **bắt kịp bằng
replay**: chỉ tải vài KB mỗi thế hệ thay vì vài GB trọng số. Nếu máy tụt quá 64 bản cập nhật, hoặc cần tải cả bộ trọng
số, worker dừng và báo `needs_private_route`. Khi đó cài Tailscale (hoặc vào cùng mạng với lab) rồi bật lại.

## 5. Lỗi thường gặp

| Hiện tượng | Cách xử lý |
| --- | --- |
| Windows chặn bộ cài | *More info* → *Run anyway* (bộ cài chưa ký) |
| Worker báo OFFLINE | Kiểm tra địa chỉ lab; mở thử bằng trình duyệt; chạy `heteroes-worker doctor` |
| Self-test lỗi | Cập nhật driver NVIDIA (trên Windows nếu dùng WSL2), giữ OFF và gửi báo cáo |
| Run vLLM không giao việc cho máy | Máy là app Windows, hoặc thiếu `gcc`: xem `heteroes-worker doctor` |
| Lab cũ không còn | Tắt đóng góp, chờ dừng hẳn, **Forget this pairing** (hoặc `heteroes-worker forget`), rồi ghép với lab mới |

Thiết bị đã bị thu hồi không tự được duyệt lại: cần ghép cặp mới.
