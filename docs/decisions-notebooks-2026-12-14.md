# Bộ notebook HeteroES cho người nghiên cứu

**14/12/2026 · Kết luận hai vòng, tám câu hỏi. Chủ dự án đã duyệt trước khi triển khai và đồng ý phát hành khi đạt.**

## Người đọc và cách học

Viết bằng tiếng Việt từ cơ bản đến chuyên sâu cho người biết Python cơ bản. Giữ nguyên tên API tiếng Anh.
Ưu tiên laptop kết nối lab, sau đó học cách chạy trên máy cá nhân. Từng bài mở riêng được sau khi cài
các thư viện ghi trong bài. Có mục tiêu, điều kiện, dữ liệu mẫu, mã từng bước, lý do chọn tham số, cách
kiểm tra và đọc kết quả, lỗi thường gặp và bài tập. Ghi rõ nguồn của số liệu và đánh dấu dữ liệu mô phỏng.

Mục lục cho phép học theo thứ tự hoặc tìm bài theo việc cần làm. Bảng tra trỏ đến bài và ô minh họa
cho các API công khai của `heteroes.sdk`, `heteroes.sdk_lab` và cả 36 trường của `ESConfig`.
Phân biệt hàm cho người nghiên cứu, hàm hỗ trợ cấp thấp, thao tác chỉ có trên web và công cụ dòng lệnh.

## Nội dung đã chọn

| Bài | Thực hành |
| --- | --- |
| 00 | Chọn lộ trình, chuẩn bị Python và kernel, tra API theo ô. |
| 01 | Từ câu hỏi tiếng Việt đến thí nghiệm đầu tiên 8 × 3. Giữ tên tệp `researcher.ipynb`. |
| 02 | Đăng nhập, chọn workspace, đọc trạng thái, chọn coordinator và worker, phân biệt ghép máy với duyệt và bật đóng góp. |
| 03 | Dữ liệu tự tạo, CSV, JSONL, tên cột, chia tập, kiểm tra trùng và mã băm. |
| 04 | Mô hình từ Hub hoặc thư mục riêng, ghim phiên bản, kiểm định thiết bị, ước tính bộ nhớ và chọn lô. |
| 05 | Thử cả 8 bộ chấm dựng sẵn trên câu đúng, sai và sai định dạng. |
| 06 | Tự viết hàm chấm, chọn câu và tính hệ số. Kiểm tra tính độc lập và phiên bản mã. |
| 07 | Seed, cặp nhiễu đối xứng, xếp hạng, lịch thay đổi alpha và sigma, momentum. |
| 08 | Bộ giải mã, kiểu số, gom câu, cập nhật toàn bộ, theo vùng hoặc LoRA và điều kiện tương thích. |
| 09 | Gửi, gửi lại, mở lần cũ, theo dõi, chờ, hủy có xác nhận, đọc và xuất kết quả. |
| 10 | So sánh một và nhiều GPU, kiểm tra chéo, đo thời gian và giới hạn của dữ liệu lưu lại. |
| 11 | Chọn điểm lưu, tạo lần chạy mới từ checkpoint, xuất mô hình qua mạng riêng và đánh giá trên tập test tách biệt. |
| 12–15 | Bốn bài toán trọn vẹn gồm GSM8K, Countdown, trắc nghiệm và chấm theo tiêu chí riêng. |
| 16 | Tạo Qwen2 rất nhỏ tại chỗ, chạy ES thật trên CPU, đọc kết quả, lưu và chạy tiếp. Hướng dẫn cấu hình GPU khi có quyền. |

Giải thích cách so sánh khi chỉ thay một yếu tố. Mỗi bài dùng lab có đường dùng dữ liệu nhỏ hoặc mở lại
lần chạy phù hợp. Tách việc tiếp tục một lần đang tạm dừng khỏi tạo lần mới từ checkpoint và tải trọng số.

## Chạy và phát hành

- Run All mặc định chạy nhẹ, không cần tài khoản lab hoặc GPU. Bài CPU chạy thật cần thêm PyTorch và
  Transformers. Công tắc riêng cho tải lớn, gửi việc, kiểm định GPU, hủy và xuất tệp. Tránh ghi đè, không
  lưu bí mật vào notebook. Vẫn chỉ chuyển trọng số qua mạng riêng.
- Trang **Tải về → Notebook** có mục lục và liên kết tải từng bài hoặc cả bộ ZIP. Bộ cài lab mang theo
  đúng các bài và SDK. Giữ đường dẫn cũ, sửa phần gửi lab của demo cũ và giữ nguyên hồ sơ lịch sử.
- Kiểm tra các ô bằng kernel sạch trên CPU, kiểm tra ví dụ lab bằng dữ liệu thử, đối chiếu độ phủ API,
  bản đóng gói, giao diện và các bước kiểm tra của kho. Ghi riêng những gì chưa chạy trên GPU thật.
- Sau khi duyệt file này, phát hành khi kiểm tra đạt và lab rảnh. Không cần lượt duyệt giao diện khác.
  Không tự chạy GPU, ghép máy thật hoặc truy cập máy khác qua SSH.
