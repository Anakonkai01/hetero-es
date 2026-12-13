# HeteroES · Quyết định về SDK, bộ cài và giao diện web

**13/12/2026 · Chủ dự án đã duyệt sau 4 vòng trao đổi.**

Kết luận 4 vòng trao đổi, 22 câu hỏi, dựa trên [buổi thử ba máy](handoff-codex-2026-12-13.md)
ở `f1574811` (gồm L9). Đây là phạm vi mong muốn, chưa phải kết quả kiểm thử.

**Thứ tự ưu tiên (Q1, Q5, Q6)** — SDK và notebook → bộ cài → toàn bộ web trên máy tính và điện thoại.
Ứng dụng desktop để riêng. Hướng thiết kế là công cụ làm việc gọn, giữ nhận diện HeteroES.
Mỗi màn hình cho thấy việc cần làm tiếp, trạng thái và cách xử lý khi có lỗi. Dùng bảng dễ quét,
chỉ mở thông tin kỹ thuật khi cần. Người dùng thấy rõ khi đang tải, chưa có dữ liệu hoặc bị mất kết nối.

## 1. Ba lối vào lab (Q2, Q3, Q8, Q11, Q12, Q15)

- **Chạy thí nghiệm.** Chọn hoặc tham gia workspace, tạo nếu có quyền → lấy SDK và notebook của lab →
  sửa dữ liệu, mô hình, hàm chấm và cấu hình → gửi → xem tiến độ, điểm và kết quả ngay trong notebook.
  Mở liên kết trên web để theo dõi, quản lý hoặc xem lại, không phải nhập lại cấu hình.
- **Góp GPU.** Cài worker → mở **Máy GPU** để ghép → kiểm tra tư cách thành viên của chủ máy →
  quản trị viên lab duyệt tại đó → chủ máy tự bật đóng góp. Cho phép ghép trước khi có workspace.
  Ngay từ đầu phải chỉ rõ cách xin vào nhóm hoặc nhận lời mời. Tạo workspace cho riêng quản trị viên
  vẫn chưa đủ. Chính chủ máy phải thuộc workspace đích.
- **Dựng lab.** Lấy bộ cài lab → thiết lập địa chỉ và máy điều phối (coordinator) → chuẩn bị workspace và
  thành viên → ghép, duyệt máy → kiểm tra cấu hình và mở hàng đợi. Luôn ghi rõ bước nào do ai làm.

Giữ lối vào đã chọn qua bước đăng ký và đăng nhập. Nếu vào thẳng lab, tài khoản đã được duyệt và có
workspace sẽ tới **Thí nghiệm**. Chưa có workspace thì tới **Workspace**. Tài khoản đang chờ duyệt
thấy trạng thái và bước tiếp theo. Giữ phân quyền của chủ máy, quản trị workspace và quản trị lab.

## 2. SDK và notebook (Q4, Q7, Q13, Q17, Q18)

- **S1.** Gợi ý cách gom câu theo bộ giải mã và kiểu số. Với vLLM mặc định, để vLLM tự gom câu.
  Không áp gợi ý FP32 cho FP16. Cả notebook mẫu và ví dụ còn lại trên web phải gửi được cấu hình hợp lệ.
- **S2.** Trước khi gửi yêu cầu của lần chạy, kiểm tra các giới hạn của lab từ cùng nguồn với backend.
  Ví dụ 2–256 biến thể mỗi thế hệ, 1–1.000 thế hệ, 1–1.024 câu mỗi lô và tối đa 2.048 token mới.
  Phát hiện câu trùng ngay khi tạo dữ liệu, kể cả khác khoảng trắng hoặc nằm ở hai tập khác nhau.
  Chỉ rõ hai vị trí, tên tập và câu liên quan để người dùng tự sửa. Không tự xóa câu hay đổi tham số.
- **S3.** Giữ trọng số trên mạng riêng. Không mở đường tải qua Cloudflare. Khi cần mạng riêng,
  web và SDK nói rõ cách kết nối LAN/Tailscale tới lab hoặc xuất trên máy có đường tới lab rồi chép về.
  Laptop chỉ dùng đường công khai vẫn xem được kết quả và yêu cầu lab chạy tiếp.
- **S4.** Mẫu mặc định **8 biến thể × 3 thế hệ**. Giải thích cách tăng quy mô. Hiện tiến độ, biểu đồ điểm
  theo thế hệ và bảng công việc theo từng GPU. Ghi rõ khi dữ liệu theo dõi chỉ bao phủ một phần lần chạy.
  Cập nhật [hướng dẫn notebook](guides/notebook-vi.md) cùng mẫu.

| Người dùng muốn | Cách làm đã chọn |
| --- | --- |
| Mở lại lần chạy đã gửi | Dùng mã thí nghiệm để xem tiếp. Gửi lại cùng cấu hình trong cùng thư mục có thể trả về lần cũ. |
| Chạy độc lập từ đầu | Dùng notebook làm mẫu và gửi với thư mục mới. |
| Tạo lần chạy mới từ checkpoint | Chọn thí nghiệm nguồn và điểm lưu đã xác minh trong SDK hoặc notebook. Máy điều phối lấy trọng số trong mạng riêng. Giữ điều kiện của lab về quyền, workspace, mô hình và vùng trọng số tương thích. |
| Tiếp tục lần đang tạm dừng | Giữ thao tác trên web cho chính lần chạy đó. |
| Xuất mô hình về máy | Dùng đường riêng theo S3. Không yêu cầu laptop tải trọng số để tạo lần chạy từ checkpoint trên lab. |

## 3. Bộ cài và dòng lệnh (Q8–Q10)

| Mục | Hành vi đã chọn |
| --- | --- |
| L1 | Lab mới phát đúng notebook và gói SDK tương ứng. Đường dẫn tệp tải bị thiếu trả 404, tránh trả HTML thành công. |
| L2 | Ghép lỗi rồi chạy lại setup vẫn nhớ lab, vai worker hoặc coordinator và địa chỉ của lần cài dở. Không lưu mã ghép. |
| L3 | Chỉ đúng lab và trang Máy GPU. Mỗi mã dùng một lần cho một lượt ghép thiết bị, hết hạn sau 10 phút. Báo đã nhận mã, giữ kín nội dung. |
| L4 | Phân biệt trạng thái dịch vụ hệ thống với worker chạy thủ công, kể cả trong tmux. Cho biết lần liên lạc gần nhất khi có. |
| L5 | In lệnh dùng được ngay trong terminal hiện tại. Hỏi trước khi thêm `~/.local/bin` vào cấu hình cho những lần mở sau. |
| L6 | Cho chọn riêng tên miền con của web và compute ngay khi setup, vẫn có mặc định. |
| L7 | Trang Tải về hiển thị lệnh và tên tệp đúng định dạng ở cả hai ngôn ngữ, không lộ dấu backtick. |
| L8 | Chỉ rõ điều kiện thành viên trước khi duyệt, cho ghép trước và hướng dẫn ngay trên trang Máy GPU. |
| L9 | Tách cache riêng của HeteroES. Gỡ chỉ tự dọn phần riêng của worker. Liệt kê và giữ phần dùng chung hoặc chưa rõ nguồn gốc, kể cả cache GPU, dữ liệu đo điện và chế độ duy trì dịch vụ sau đăng xuất nếu dùng chung. `doctor` chỉ đọc. |

## 4. Web (W2, Q5–Q6, Q8, Q11–Q21)

| Trang hoặc chức năng hiện tại | Quyết định |
| --- | --- |
| Home, đăng ký, đăng nhập | Giữ và làm gọn theo ba lối vào ở mục 1. |
| Get started, Explain | Bỏ cả hai trang. Đưa hướng dẫn bắt đầu vào đúng bước. |
| Install | Giữ **Tải về** làm nơi duy nhất trên web cung cấp bộ cài, SDK và notebook. Các lối vào khác dẫn tới đúng phần ở đây. |
| Dashboard | Bỏ trang riêng. Chuyển trạng thái lần chạy về Thí nghiệm, điện năng và tình trạng GPU về Máy GPU. |
| Workspace, Profile | Giữ Workspace để chọn, tạo, xin vào, nhận lời mời, quản lý thành viên và coordinator mặc định. Giữ Hồ sơ cho tài khoản. |
| Workers và chi tiết máy | Giữ **Máy GPU**. Ghép, chờ duyệt, duyệt và bật đóng góp tại một nơi, theo quyền. Chi tiết máy cho biết tình trạng, sự kiện, theo dõi và hủy kiểm định theo quyền. |
| Models | Bỏ trang và nhập thủ công trên web. SDK đăng ký mô hình và gửi dữ liệu. Chi tiết thí nghiệm cho biết mô hình và dữ liệu đã dùng. |
| Experiments, tạo mới | Giữ danh sách, trạng thái, vị trí hàng đợi và lý do chờ. Nút **Chạy bằng notebook** dẫn tới hướng dẫn và tệp của lab. Bỏ form web, nút chạy lại, tạo lần mới từ checkpoint trên web và lưu mẫu. Giữ dữ liệu đã lưu. |
| Compare | Giữ so sánh điểm và cấu hình của 2–5 lần chạy. Chỉ hiện nút sau khi chọn ít nhất hai dòng. |
| Chi tiết thí nghiệm | Gộp sáu tab thành ba mục như bên dưới. Giữ xuất bảng điểm và biểu đồ. |
| Chi tiết thế hệ, biến thể | Bỏ hai trang riêng. Mở tại chỗ trong bảng thế hệ để xem seed, GPU, điểm và thông tin kỹ thuật. |
| Artifacts, Events | Bỏ cả hai trang và tra cứu xuyên nhiều thí nghiệm. Xem tệp, sự kiện và chi tiết tại nơi phát sinh. Giữ riêng nhật ký quản trị workspace và lab đúng quyền. |
| Operations | Giữ **Quản trị** cho tài khoản, vận hành, sao lưu và nhật ký lab. Duyệt máy ở Máy GPU. Đưa nút mở hàng đợi ra khỏi phần sao lưu, giữ xác nhận của quản trị viên. Giải thích tình trạng, ảnh hưởng và việc cần làm bằng từ thông dụng. |
| Thanh trên, Present | Bỏ chế độ trình chiếu và trạng thái Control API thường trực. Tự cập nhật, hiện cảnh báo và nút thử lại khi gặp sự cố. Giữ tùy chọn Việt/Anh, sáng/tối và cỡ chữ. |

**Ba mục trong một thí nghiệm**

1. **Theo dõi** — tiến độ, điểm, hoạt động trực tiếp và xem lại.
2. **Kết quả** — tệp, checkpoint, bảng thế hệ và từng biến thể mở tại chỗ.
3. **Chi tiết** — cấu hình, mô hình, dữ liệu và nhật ký.

**W1.** Theo dõi phải hiện dữ liệu khi thí nghiệm còn chạy, kể cả qua Quick Tunnel. Khi luồng cập nhật
im lặng, bị ngắt hoặc hết hạn mà thí nghiệm vẫn chạy, web phải tiếp tục lấy dữ liệu định kỳ.
Giữ dữ liệu gần nhất và báo rõ khi kết nối gián đoạn.

## 5. Điều đã kiểm và giới hạn

- Đọc mã nguồn cho thấy kho cục bộ dùng địa chỉ tải của lab (`bulkApiUrl`). Đường web công khai
  có thể bị chặn ngay lúc xin vé tải. Cần phân biệt với địa chỉ riêng của coordinator.
  Chưa thử xuất mô hình trên cấu hình ba máy.
- [Cloudflare xác nhận Quick Tunnel không hỗ trợ SSE](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/#limitations).
  Backend đã gửi dữ liệu ngay lượt đầu. Web hiện có thể chờ mãi khi kết nối mở mà không có dữ liệu.
  Chưa tái hiện trực tiếp nguyên nhân của lần trắng trang trên vast.ai.
- Gỡ trang phải gỡ cả route, thành phần, chuỗi dịch, liên kết, lệnh nhanh và kiểm thử riêng của chức năng đó.
  Kiểm thử hành vi được giữ ở nơi mới. Chỉ gỡ API sau khi kiểm tra SDK, worker và các nơi khác không còn dùng.
  Không xóa dữ liệu người dùng.

## 6. Duyệt và phát hành (Q22)

Chủ dự án đã duyệt file này trước khi lập kế hoạch và sửa mã. Sau đó **không cần duyệt giao diện lần nữa**.
Chỉ phát hành khi kiểm tra đạt và xác nhận lab chính đang rảnh theo
[hướng dẫn vận hành](guides/local-lab-operations.md). Không khởi động lại lab đang bận.

Viết kiểm thử trước thay đổi. Kiểm tra CPU và đóng gói theo [AGENTS.md](../AGENTS.md), gồm
`scripts/check-all.sh`, kiểm thử backend, runtime, frontend, TypeScript, ESLint, bản dịch và trình duyệt.
Kiểm tra các luồng chính ở kích thước máy tính và điện thoại, cả tiếng Việt và tiếng Anh.
Phân biệt mô phỏng kết nối với thử Quick Tunnel thật. Ghi rõ phần chưa kiểm được.
Không chạy GPU hoặc truy cập máy khác qua SSH nếu chưa được phép riêng.
