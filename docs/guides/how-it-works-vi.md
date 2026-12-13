# HeteroES chạy thế nào (bản dễ hiểu)

Tài liệu này giải thích hệ thống cho người mới, không cần đọc code. Muốn đi sâu: [hợp đồng số học](../../runtime/docs/numerical-contract.md),
[các ADR](../../runtime/docs/adr), [kiến trúc backend](../design/lab-server-architecture.md).

## 1. ES là gì, và vì sao cần nhiều GPU

Evolution Strategies (ES) cải thiện một mô hình mà không cần tính gradient:

1. Từ trọng số hiện tại, tạo nhiều **biến thể** (candidate). Mỗi biến thể là trọng số cộng một nhiễu ngẫu nhiên, sinh ra
   từ một con số gọi là *seed*.
2. Cho mỗi biến thể làm bài (ví dụ giải toán) và **chấm điểm**.
3. Dịch trọng số về phía các biến thể điểm cao. Đó là một **thế hệ**.

Bước 2 chiếm gần hết thời gian, và các biến thể độc lập với nhau, nên chia được cho nhiều GPU. HeteroES cho phép các GPU
đó **khác loại, khác chủ, khác mạng**, vào và ra bất kỳ lúc nào, mà run vẫn đúng và chạy lại được.

## 2. Ba vai

| Vai | Làm gì | Cần gì |
| --- | --- | --- |
| **Lab Server** | Trang web, tài khoản, duyệt máy GPU, hàng đợi thí nghiệm, kho lưu điểm khôi phục | Máy Linux/WSL2, không cần GPU |
| **Coordinator** | Điều phối một thí nghiệm: phát biến thể, nhận điểm, cập nhật trọng số, kiểm toán, giữ trọng số | Một máy GPU có Worker, VRAM ≥ 11 GB |
| **Worker** | Nhận biến thể, chấm điểm, gửi kết quả | Máy GPU NVIDIA có Worker |

Một máy có thể giữ nhiều vai, ví dụ lab chính: máy 5070 Ti vừa chạy Lab Server, vừa là coordinator, vừa là worker.

## 3. Một thế hệ diễn ra thế nào

1. Coordinator ghi danh sách biến thể của thế hệ vào **sổ cái** (ledger). Mỗi biến thể chỉ là một mô tả nhỏ: thế hệ,
   số thứ tự, seed.
2. Worker hỏi việc và nhận một **lease**: quyền chấm một biến thể đến một hạn chót. Quá hạn mà chưa có kết quả thì biến
   thể được phát lại cho máy khác. Sổ cái bảo đảm mỗi biến thể chỉ được tính **một** lần, kể cả khi kết quả gửi trùng.
3. Worker tự sinh nhiễu từ seed (trên CPU, cùng kết quả trên mọi máy), cộng vào bản mô hình của nó, chấm điểm rồi gửi.
4. Đủ điểm của mọi biến thể thì coordinator tính cập nhật. **Bản ghi cập nhật** chỉ gồm seed và hệ số, vài KB.
5. Worker tải bản ghi đó rồi tự áp lên bản mô hình của mình (**replay**), nên không phải tải lại vài GB trọng số.
6. Khoảng 5% biến thể (mặc định, chỉnh được) được một máy khác chấm lại (**kiểm toán**). Kết quả lệch thì bị ghi lại.
   Máy lệch 3 lần thì bị cách ly cho người quản trị xem.
7. Cứ 10 thế hệ, coordinator gửi một **điểm khôi phục** về kho của lab.

## 4. Dữ liệu đi đường nào

| Dữ liệu | Kích thước | Đường đi |
| --- | --- | --- |
| Trang web, API, đăng nhập | nhỏ | Trình duyệt → `lab.<miền>` → Cloudflare tunnel → Lab Server |
| Việc, kết quả, nhịp tim, bản ghi cập nhật | vài KB | Worker ↔ coordinator: mạng riêng trước, không được thì `compute.<miền>` |
| Mô hình gốc | vài GB | Mỗi worker tải từ Hugging Face |
| Toàn bộ trọng số hiện tại | vài GB | Chỉ qua **mạng riêng** (LAN hoặc Tailscale) |
| Điểm khôi phục | vài GB | Coordinator → kho của lab, qua mạng riêng |

Vì thế máy lab chỉ chuyển lưu lượng nhỏ, và đặt trên laptop cũ cũng được. Worker ở mạng khác, không có Tailscale, vẫn
làm được nhờ replay. Nhưng nếu nó tụt quá 64 bản cập nhật, hoặc cần cả bộ trọng số, nó dừng và báo
`needs_private_route`. Khi đó cài Tailscale cho máy đó.

## 5. Vì sao kết quả "giống nhau từng bit" quan trọng

GPU khác loại tính số thực hơi khác nhau. Nhiễu nhỏ đó có thể làm mô hình sinh ra **câu trả lời khác**, nên cùng một
biến thể có thể được hai điểm khác nhau. HeteroES có hai bộ giải mã (decoder):

| Decoder | Ưu | Nhược |
| --- | --- | --- |
| `vllm_greedy_v1` (mặc định) | Nhanh nhất | Chỉ Linux/WSL2; GPU khác loại có thể cho điểm khác, nên chỉ kiểm toán chéo giữa máy cùng loại GPU và cùng phiên bản thư viện |
| `strict_b22_v1` | **Cùng chuỗi token trên mọi GPU NVIDIA được hỗ trợ** (đã đo trên RTX 3060 và 5070 Ti), nên máy nào cũng kiểm toán được máy nào | Chậm hơn vLLM |

Phần cập nhật trọng số luôn tính chính xác như nhau trên mọi máy, nên replay luôn ra đúng một bộ trọng số. Giá trị của
việc này là **tái lập** (chạy lại ra đúng kết quả), **chịu lỗi** (máy chết thì máy khác làm tiếp mà không lệch) và **phát
hiện lỗi** (máy hỏng phần cứng hay cài sai sẽ lộ ra ở kiểm toán). Dự án giả định mọi máy là máy tin cậy: mục tiêu không
phải chống gian lận.

## 6. Khi có sự cố

| Sự cố | Hệ thống làm gì |
| --- | --- |
| Worker tắt hoặc mất mạng giữa chừng | Lease hết hạn, biến thể được phát cho máy khác; máy quay lại thì replay để bắt kịp |
| Thêm máy giữa run | Máy mới tải mô hình gốc, replay tới thế hệ hiện tại (hoặc tải trọng số qua mạng riêng) rồi nhận việc |
| Coordinator hỏng | Run dừng; khôi phục từ điểm khôi phục gần nhất trong kho của lab |
| Lab Server khởi động lại | Worker giữ kết quả cục bộ rồi gửi lại khi lab trả lời. Nếu lúc tắt đang có run, hàng đợi bị giữ cho tới khi người quản trị mở |
| Kết quả kiểm toán lệch | Ghi lại; máy lệch lặp lại thì bị cách ly |

## 7. Đọc tiếp

- Tự chạy thử trên GPU của bạn: [demo-vi.md](demo-vi.md).
- Cho lab mượn GPU: [quickstart-vi.md](quickstart-vi.md).
- Dựng lab riêng: [lab-setup-vi.md](lab-setup-vi.md).
- Review code: [REVIEW-GUIDE.md](../REVIEW-GUIDE.md).
