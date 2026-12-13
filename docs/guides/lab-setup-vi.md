# Dựng một lab HeteroES của riêng bạn (Linux hoặc WSL2)

Hướng dẫn này dành cho người chưa từng dựng lab. Làm xong, bạn có một trang web lab của riêng mình. Ở đó bạn tạo tài
khoản, duyệt máy GPU và chạy thí nghiệm. Các máy GPU (của bạn hoặc mượn bạn bè) nối vào lab bằng lệnh có sẵn trên
trang chủ của lab.

## Lab gồm những máy nào

| Vai                 | Cần gì                                              | Ví dụ                 |
| ------------------- | --------------------------------------------------- | --------------------- |
| **Máy lab**         | Linux x86_64 hoặc WSL2, không cần GPU, chạy lâu dài | laptop cũ, mini PC    |
| **Máy coordinator** | GPU NVIDIA, có cài Worker                           | máy mạnh nhất của bạn |
| **Máy worker**      | GPU NVIDIA, có cài Worker                           | máy của bạn bè        |

Máy lab và máy coordinator có thể là một máy. Trang web, API và lưu lượng nhỏ đi qua địa chỉ công khai. Phần nặng
(tải nguyên trọng số cho worker, gửi điểm khôi phục về kho của lab) đi qua mạng riêng. Vì vậy mọi máy nên ở **chung LAN
hoặc cùng một mạng Tailscale** (miễn phí, cài theo <https://tailscale.com/download>).

## Bước 1. Cài

Mở terminal trên máy lab (trên Windows thì mở Ubuntu trong WSL2) và dán lệnh ở mục _Host a lab → Linux_ trên trang
chủ của một lab HeteroES, ví dụ:

```bash
curl -fsSL https://lab.heteroes.site/downloads/install-lab.sh | bash
```

Lệnh tải Python riêng, các gói CPU của lab, Caddy và cloudflared. Mọi tệp được kiểm SHA-256 với bản đã ghim. Lệnh không
cần mật khẩu quản trị và không đụng tới Python hay driver của máy. Mọi thứ nằm trong `~/.local/share/heteroes-labserver`.
Nếu thiếu PATH, dùng lệnh `export PATH=...` in ra cho terminal hiện tại. Bộ cài hỏi trước khi sửa cấu hình cho các lần sau.
Cài xong, lệnh tự chạy `heteroes-lab setup`.

## Bước 2. Trả lời các câu hỏi của `heteroes-lab setup`

1. **Địa chỉ của lab:** chọn địa chỉ Tailscale (`100.x.y.z`) hoặc LAN. Worker và coordinator dùng địa chỉ này.
2. **Tài khoản quản trị:** tên (mặc định `admin`) và mật khẩu ít nhất 8 ký tự. Lab chỉ lưu bản băm Argon2 của mật khẩu.
3. **Thư mục lưu checkpoint và dataset:** mặc định trong thư mục của lab. Có thể chọn ổ khác.
4. **Máy coordinator:** địa chỉ LAN/Tailscale của máy GPU sẽ điều phối run. Mặc định là chính máy lab (cổng 8765).
5. **Cách vào lab từ bên ngoài:**
   - _Tên miền riêng trên Cloudflare_ (khuyên dùng). Bạn gõ tên miền gốc, ví dụ `example.com`. Chọn hai tên con khác nhau cho web và compute hoặc nhấn Enter để dùng
     `https://lab.example.com` và `https://compute.example.com`. Lần đầu, cloudflared in ra một đường link: mở link đó
     trên trình duyệt bất kỳ, đăng nhập Cloudflare và chọn tên miền. Setup tự tạo tunnel và bản ghi DNS.
     Không cần mở cổng router.
   - _Địa chỉ tạm `trycloudflare.com`_: không cần tài khoản, nhưng địa chỉ đổi mỗi lần khởi động lại. Chỉ hợp để thử.
   - _Chỉ mạng riêng_: lab chỉ mở trên địa chỉ LAN/Tailscale.

Setup tạo service systemd (`heteroes-labserver.service`), khởi động lab và in địa chỉ. Mở địa chỉ đó và đăng nhập bằng
tài khoản quản trị. Hàng đợi bắt đầu ở trạng thái **giữ**: duyệt máy GPU xong thì mở hàng đợi ở mục Quản trị → Vận hành.

## Bước 3. Nối máy GPU: coordinator trước, rồi worker

Mỗi lab có **đúng một coordinator** (máy GPU chạy thí nghiệm, Linux/WSL2, VRAM ≥ 11 GB) và bao nhiêu **worker** cũng được.
Hai vai dùng **hai lệnh khác nhau**. Setup in sẵn cả hai lệnh ở cuối; lúc nào cũng xem lại được bằng:

```bash
heteroes-lab connect
```

1. **Coordinator.** Chạy lệnh có `HETEROES_COORDINATOR_HOST=<địa chỉ>` **trên máy coordinator**. Địa chỉ đó là địa chỉ
   coordinator đã khai cho lab (dòng `privateComputeUrl` trong `heteroes-lab config`; mặc định là chính máy lab).
   ```bash
   curl -fsSL '<lab>/downloads/install-worker.sh' | HETEROES_DOWNLOADS='<lab>/downloads' HETEROES_COORDINATOR_HOST=<địa chỉ> bash
   ```
   Khi setup hỏi mã ghép cặp, tạo mã ở trang *Máy GPU* của lab. Một mã chỉ dùng một lần cho một thiết bị, trong 10 phút. Setup in rõ `4/6 pairing as the COORDINATOR`.
2. **Worker.** Trên mỗi máy GPU khác: mở trang **Tải về** của lab (`<lab>/install`) hoặc trang chủ → *Góp GPU → Cài worker*, dán
   lệnh Linux/WSL2 (không có `HETEROES_COORDINATOR_HOST`). Máy Windows tải app Worker cho Windows ở cùng trang (chỉ
   strict/Hugging Face); muốn vLLM thì dùng WSL2.
3. Trên trang *Máy GPU*: chủ máy phải thuộc workspace đích. Quản trị viên lab duyệt từng máy, sau đó chủ máy tự bật ON. Mở hàng đợi ở *Quản trị → Vận hành*.

Máy đã ghép nhầm thành worker thì `heteroes-worker setup --coordinator` sẽ báo `PAIRED_AS_WORKER` thay vì bỏ qua: chạy
`heteroes-worker forget`, xoá thiết bị cũ trên *Máy GPU*, rồi chạy lại lệnh coordinator (gói đã cài và self-test được giữ).

Không có systemd (container như vast.ai): setup dừng ở bước 5/6 và bảo chạy `heteroes-worker run` trong `tmux`.

## Bước 4. Chạy thí nghiệm

Mở hàng đợi ở **Quản trị → Vận hành**, rồi tạo thí nghiệm bằng notebook trên máy của bạn: [notebook-vi.md](notebook-vi.md).

## Đổi thiết lập sau này

| Muốn                                     | Lệnh                                                                                       |
| ---------------------------------------- | ------------------------------------------------------------------------------------------ |
| Xem thiết lập                            | `heteroes-lab config`                                                                      |
| Dùng tên miền khác                       | `heteroes-lab config domain example.org` (thêm `--overwrite-dns` nếu tên đó đã có bản ghi) |
| Tên con khác `lab`/`compute`             | `heteroes-lab config domain example.org --web-host es --compute-host es-compute`           |
| Chuyển sang địa chỉ tạm / chỉ mạng riêng | `heteroes-lab config quick` / `heteroes-lab config private`                                |
| Đổi máy coordinator                      | `heteroes-lab config coordinator 100.101.102.103`                                          |
| Xem tình trạng, tìm lỗi                  | `heteroes-lab status`, `heteroes-lab doctor`, `heteroes-lab logs -f`                       |
| Dừng / chạy lại                          | `heteroes-lab stop`, `heteroes-lab start`, `heteroes-lab restart`                          |

Mỗi lệnh `config` tự dừng lab, đổi thiết lập rồi chạy lại. Lệnh từ chối khi đang có run chạy hoặc đang giữ GPU.

## Khi gặp lỗi

| Thấy                                    | Làm                                                                                |
| --------------------------------------- | ---------------------------------------------------------------------------------- |
| `doctor` báo địa chỉ không còn trên máy | Tailscale hoặc wifi đã đổi. Nối lại, hoặc dựng lại lab trên địa chỉ mới            |
| Cloudflare báo tên đã có bản ghi        | `heteroes-lab config domain <miền> --overwrite-dns`                                |
| Không có systemd (container)            | Thêm `--no-service` khi setup; sau mỗi lần khởi động máy chạy `heteroes-lab start` |
| Muốn lab chạy cả khi chưa ai đăng nhập  | `sudo loginctl enable-linger $USER` (một lần)                                      |

Bí mật của lab (cấu hình, cơ sở dữ liệu, khoá ký, chứng chỉ Cloudflare) nằm trong
`~/.local/share/heteroes-labserver/private` (quyền 0700). Không gửi thư mục này cho ai.
