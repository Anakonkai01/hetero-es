# Dựng một lab HeteroES của riêng bạn (Linux hoặc WSL2)

Hướng dẫn này dành cho người chưa từng dựng lab. Làm xong, bạn có một trang web lab của riêng mình. Ở đó bạn tạo tài
khoản, duyệt máy GPU và chạy thí nghiệm. Các máy GPU (của bạn hoặc mượn bạn bè) nối vào lab bằng lệnh có sẵn trên
trang **Tải về** của lab.

[Xem demo cài ba vai trò và ghép máy (MP4, phụ đề tiếng Việt)](https://raw.githubusercontent.com/Anakonkai01/hetero-es/evidence-archive/docs/evidence/2026-12-14-sdk-notebooks/heteroes-lab-coordinator-worker-vi.mp4)

| Mốc trong video | Thao tác |
| --- | --- |
| 00:07 | Cài Lab Server, chọn IP, ổ lưu và cách kết nối. |
| 00:50 | Cài coordinator, ghép máy, duyệt và bật đóng góp. |
| 01:49 | Thêm worker bằng mã riêng. |
| 02:36 | Kiểm tra hai máy, mở hàng đợi và lấy notebook. |

Muốn bản ngắn có giọng đọc, xem [video 01](../final/videos/01-cai-lab.mp4) trong [bộ 16 video](../final/videos/README.md).

Video dùng bản web và API trong một lab thử. Terminal phát lại các câu hỏi của bộ cài. Địa chỉ mạng,
GPU và dịch vụ nền của hai máy đóng góp được mô phỏng. Mật khẩu và mã ghép đã che.

## Lab gồm những máy nào

| Vai                 | Cần gì                                              | Ví dụ                 |
| ------------------- | --------------------------------------------------- | --------------------- |
| **Máy lab**         | Linux x86_64 hoặc WSL2, không cần GPU, chạy lâu dài | laptop cũ, mini PC    |
| **Máy coordinator** | Linux hoặc WSL2, GPU NVIDIA từ 11 GB VRAM | máy mạnh nhất của bạn |
| **Máy worker**      | GPU NVIDIA, có cài Worker                           | máy của bạn bè        |

Máy lab và máy coordinator có thể là một máy. Trang web, API và lưu lượng nhỏ đi qua địa chỉ công khai. Phần nặng
(tải nguyên trọng số cho worker, gửi điểm khôi phục về kho của lab) đi qua mạng riêng. Vì vậy mọi máy nên ở **chung LAN
hoặc cùng một mạng Tailscale** (miễn phí, cài theo <https://tailscale.com/download>).

## Bước 1. Cài

Mở [Tải về → Máy chủ lab](https://lab.heteroes.site/install?section=lab) rồi bấm **Sao chép lệnh**.
Dán vào terminal của máy làm lab. Trên Windows, mở Ubuntu trong WSL2. Lệnh trên lab chính là

```bash
curl -fsSL 'https://lab.heteroes.site/downloads/install-lab.sh' | HETEROES_DOWNLOADS='https://lab.heteroes.site/downloads' bash
```

Lệnh tải Python riêng, các gói CPU của lab, Caddy và cloudflared. Mọi tệp được kiểm SHA-256 với bản đã ghim. Lệnh không
cần mật khẩu quản trị và không đụng tới Python hay driver của máy. Mọi thứ nằm trong `~/.local/share/heteroes-labserver`.
Nếu thiếu PATH, dùng lệnh `export PATH=...` in ra cho terminal hiện tại. Bộ cài hỏi trước khi sửa cấu hình cho các lần sau.
Cài xong, lệnh tự chạy `heteroes-lab setup`.

## Bước 2. Trả lời các câu hỏi của `heteroes-lab setup`

Ví dụ, máy lab dùng `192.168.1.10`, coordinator dùng `192.168.1.20` và worker dùng `192.168.1.30`.
Thay các IP này bằng IP của nhóm. Khi chỉ có một địa chỉ phù hợp, bộ cài có thể tự chọn.

1. **Địa chỉ của lab:** chọn địa chỉ Tailscale (`100.x.y.z`) hoặc LAN. Worker và coordinator dùng địa chỉ này.
2. **Tài khoản quản trị:** tên (mặc định `admin`) và mật khẩu ít nhất 8 ký tự. Lab chỉ lưu bản băm Argon2 của mật khẩu.
3. **Thư mục lưu checkpoint và dataset:** mặc định trong thư mục của lab. Có thể chọn ổ khác.
4. **Máy coordinator:** địa chỉ LAN/Tailscale của máy GPU sẽ điều phối run. Mặc định là chính máy lab (cổng 8765). Nếu tách máy như ví dụ, nhập `192.168.1.20:8765`.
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

Từ đây, mở địa chỉ **lab vừa tạo**, ví dụ `http://192.168.1.10:8002`. Các lệnh cài GPU lấy từ
trang này trỏ về đúng lab của nhóm. Kiểm tra địa chỉ sau `HETEROES_DOWNLOADS` trước khi chạy.
Nếu máy đã có tài khoản ở lab khác, tài khoản đó không tự chuyển sang lab mới.

### Trên máy coordinator

1. Vào **Tải về → Coordinator** của lab mới, ví dụ `http://192.168.1.10:8002/install?section=coordinator`.
   Điền riêng **IPv4 của coordinator** là `192.168.1.20`, bỏ cổng và `http://`. Đối chiếu với kết quả
   `heteroes-lab connect` trên máy lab. Nếu cần đổi IP đã khai, xem mục đổi thiết lập bên dưới.
2. Bấm **Sao chép lệnh** dưới ô IP. Dán vào terminal **trên máy điều phối**. Với ba IP ví dụ ở trên, lệnh sẽ là

   ```bash
   curl -fsSL 'http://192.168.1.10:8002/downloads/install-worker.sh' | HETEROES_DOWNLOADS='http://192.168.1.10:8002/downloads' HETEROES_COORDINATOR_HOST=192.168.1.20 bash
   ```

3. Chờ cài và kiểm tra GPU. Bước 4/6 phải ghi `pairing as the COORDINATOR`. Xác nhận địa chỉ lab,
   đặt tên dễ nhận ra như `may-dieu-phoi`, rồi thực hiện quy trình ghép bên dưới. Nếu thấy `a WORKER`,
   nhấn Ctrl+C trước khi nhập mã và lấy lại lệnh có `HETEROES_COORDINATOR_HOST`.

### Trên từng máy worker

Vào **Tải về → Máy GPU** của lab vừa dựng. Dán lệnh Linux/WSL2 trên máy chấm, ví dụ máy `192.168.1.30`.

```bash
curl -fsSL 'http://192.168.1.10:8002/downloads/install-worker.sh' | HETEROES_DOWNLOADS='http://192.168.1.10:8002/downloads' bash
```

Bước 4/6 phải ghi `pairing as a WORKER`. Đặt tên riêng như `may-cham`. Tạo **mã mới** cho mỗi máy.
Trên Windows, ứng dụng Worker hỗ trợ strict và Hugging Face. Muốn chạy vLLM thì dùng WSL2.
Xem [hướng dẫn cho chủ máy](quickstart-vi.md) để kiểm tra driver, dung lượng và ứng dụng Windows.

### Ghép, duyệt và bật cho mỗi máy

| Ai làm | Làm ở đâu | Dấu hiệu để đi tiếp |
| --- | --- | --- |
| Chủ máy | Đăng nhập lab của nhóm. Vào **Máy GPU → Thêm GPU** hoặc **Máy của tôi**. Khi terminal hỏi mã, bấm **Tạo mã ghép máy** và **Sao chép mã**. | Dán vào terminal của đúng máy. Ký tự được ẩn. Mỗi mã dùng cho một máy, một lần, trong 10 phút. |
| Chủ máy | Vào **Không gian làm việc** để nhận lời mời hoặc xin vào nhóm. Có thể ghép trước. | Chủ máy đã là thành viên của không gian cần dùng. Nếu chưa, quản trị chưa thể duyệt máy vào đó. |
| Quản trị lab | Vào **Máy GPU → Duyệt máy GPU**, đối chiếu chủ máy, tên máy, chọn đúng không gian rồi bấm **Duyệt máy**. | Máy hiện **Đã duyệt**. Đóng góp ban đầu vẫn tắt. |
| Chủ máy | Vào **Máy GPU → Máy của tôi → Bật đóng góp** khi sẵn sàng. | Đợi máy xác nhận. Trong **Cụm GPU của không gian**, máy hiện trực tuyến, đã duyệt và bật. |

Nếu mã hết hạn hoặc ghép lỗi, chạy `heteroes-worker setup` rồi tạo mã mới khi terminal hỏi. Bộ cài nhớ
lab, tên máy và vai đã chọn. Nếu thiếu systemd, làm theo thông báo ở bước 5/6 và chạy
`heteroes-worker run` trong tmux. Kiểm tra với `heteroes-worker status` và `heteroes-worker doctor`.

Nếu đã ghép nhầm vai, `PAIRED_AS_WORKER` nghĩa là máy vẫn đang ghép với vai worker. Tắt đóng góp và
đợi hết việc trước khi bỏ ghép bằng `heteroes-worker forget`. Nhờ quản trị viên gỡ đúng bản ghi cũ trong
**Máy GPU** rồi chạy lệnh coordinator và ghép lại. Giữ nguyên gói cài và kết quả tự kiểm tra.

## Bước 4. Mở hàng đợi và chạy thử

Quản trị viên kiểm tra hai máy trong cùng không gian, vào **Quản trị → Vận hành**, đánh dấu ô xác nhận
đã kiểm tra cấu hình rồi bấm **Mở hàng đợi**. Nếu hàng đợi đã mở, biểu mẫu này biến mất.
Người nghiên cứu lấy [bài 01](notebook-vi.md) ở **Tải về → Notebook** của lab mới và đặt `LAB_URL`
theo địa chỉ lab đó. Thử 8 biến thể × 3 thế hệ khi được phép dùng GPU.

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
