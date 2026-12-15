# HeteroES · 16 video hướng dẫn

[Mở trình xem ngoại tuyến](index.html) · [Danh sách phát](HeteroES.m3u8) · 21:28 · 50 chương · 215 cảnh · MP4 Full HD, giọng tổng hợp và phụ đề tiếng Việt

Tải cả repo về máy (`git clone`), giữ nguyên cấu trúc thư mục rồi mở `docs/final/videos/index.html` bằng trình duyệt hỗ trợ H.264 và AAC. Tìm theo tên việc, lệnh hoặc mã ô. Bấm mốc trong bản chép lời để quay lại cảnh và mở mã. Mỗi video có phụ đề trên hình và một tệp SRT riêng để tra cứu. Nếu trình phát tự nạp SRT trùng với phụ đề trên hình, hãy tắt phụ đề rời.

- **Muốn dùng lab đã có** · Xem 03, 04, 06 rồi 09.
- **Muốn chạy thật trên máy cá nhân** · Xem 04, 05 và 10. Bài CPU dùng thêm PyTorch và Transformers.
- **Phụ trách lab** · Xem 01 rồi 12. Đọc [hướng dẫn dựng lab](../../guides/lab-setup-vi.md) và [cài worker](../../guides/quickstart-vi.md).
- **Làm bài riêng** · Xem 07, 11 rồi chọn 13–16. Đối chiếu 08 nếu cần so sánh tốc độ.

| Video | Thời lượng | Notebook | Phụ đề |
| --- | ---: | --- | --- |
| [01 · Dựng lab và ghép hai máy GPU](01-cai-lab.mp4) | 2:20 | [02](../../../runtime/notebooks/02-ket-noi.ipynb) | [SRT](01-cai-lab.srt) |
| [02 · Một thế hệ ES diễn ra thế nào?](02-nguyen-ly-es.mp4) | 1:13 | [01](../../../runtime/notebooks/researcher.ipynb) · [07](../../../runtime/notebooks/07-tham-so.ipynb) · [06](../../../runtime/notebooks/06-ham-python.ipynb) | [SRT](02-nguyen-ly-es.srt) |
| [03 · Từ tài khoản đến workspace](03-su-dung-lab.mp4) | 1:12 | [02](../../../runtime/notebooks/02-ket-noi.ipynb) · [01](../../../runtime/notebooks/researcher.ipynb) | [SRT](03-su-dung-lab.srt) |
| [04 · Chạy notebook đầu tiên](04-notebook-dau-tien.mp4) | 1:16 | [01](../../../runtime/notebooks/researcher.ipynb) · [00](../../../runtime/notebooks/00-muc-luc.ipynb) | [SRT](04-notebook-dau-tien.srt) |
| [05 · Huấn luyện Qwen2 trên CPU](05-huan-luyen-cpu.mp4) | 1:18 | [16](../../../runtime/notebooks/16-cpu.ipynb) | [SRT](05-huan-luyen-cpu.srt) |
| [06 · Gửi thí nghiệm bằng Python SDK](06-gui-bang-sdk.mp4) | 1:10 | [01](../../../runtime/notebooks/researcher.ipynb) · [02](../../../runtime/notebooks/02-ket-noi.ipynb) · [04](../../../runtime/notebooks/04-mo-hinh.ipynb) · [09](../../../runtime/notebooks/09-theo-doi.ipynb) | [SRT](06-gui-bang-sdk.srt) |
| [07 · Tự viết dữ liệu và hàm chấm](07-du-lieu-va-ham-cham.mp4) | 1:09 | [03](../../../runtime/notebooks/03-du-lieu.ipynb) · [05](../../../runtime/notebooks/05-bo-cham.ipynb) · [06](../../../runtime/notebooks/06-ham-python.ipynb) | [SRT](07-du-lieu-va-ham-cham.srt) |
| [08 · Đo hiệu quả của nhiều GPU](08-so-sanh-gpu.mp4) | 1:13 | [10](../../../runtime/notebooks/10-nhieu-gpu.ipynb) · [07](../../../runtime/notebooks/07-tham-so.ipynb) | [SRT](08-so-sanh-gpu.srt) |
| [09 · Đọc điểm và so sánh thí nghiệm](09-doc-ket-qua.mp4) | 1:12 | [09](../../../runtime/notebooks/09-theo-doi.ipynb) · [10](../../../runtime/notebooks/10-nhieu-gpu.ipynb) | [SRT](09-doc-ket-qua.srt) |
| [10 · Chọn điểm lưu và chạy tiếp](10-checkpoint.mp4) | 1:06 | [11](../../../runtime/notebooks/11-checkpoint.ipynb) · [16](../../../runtime/notebooks/16-cpu.ipynb) | [SRT](10-checkpoint.srt) |
| [11 · Từ hạt giống đến LoRA](11-tinh-chinh-es.mp4) | 1:23 | [07](../../../runtime/notebooks/07-tham-so.ipynb) · [08](../../../runtime/notebooks/08-bo-giai-ma.ipynb) · [04](../../../runtime/notebooks/04-mo-hinh.ipynb) | [SRT](11-tinh-chinh-es.srt) |
| [12 · Khi máy hoặc thí nghiệm đứng yên](12-go-loi.mp4) | 1:18 | [01](../../../runtime/notebooks/researcher.ipynb) · [02](../../../runtime/notebooks/02-ket-noi.ipynb) · [03](../../../runtime/notebooks/03-du-lieu.ipynb) · [07](../../../runtime/notebooks/07-tham-so.ipynb) · [08](../../../runtime/notebooks/08-bo-giai-ma.ipynb) | [SRT](12-go-loi.srt) |
| [13 · GSM8K • chấm đáp số cuối](13-gsm8k.mp4) | 1:20 | [12](../../../runtime/notebooks/12-gsm8k.ipynb) | [SRT](13-gsm8k.srt) |
| [14 · Countdown • ghép số đúng luật](14-countdown.mp4) | 1:25 | [13](../../../runtime/notebooks/13-countdown.ipynb) | [SRT](14-countdown.srt) |
| [15 · Trắc nghiệm • kiểm tra lệch đáp án](15-trac-nghiem.mp4) | 1:26 | [14](../../../runtime/notebooks/14-trac-nghiem.ipynb) | [SRT](15-trac-nghiem.srt) |
| [16 · Tự chấm câu trả lời hỗ trợ khách](16-tieu-chi-rieng.mp4) | 1:26 | [15](../../../runtime/notebooks/15-tieu-chi-rieng.ipynb) · [06](../../../runtime/notebooks/06-ham-python.ipynb) | [SRT](16-tieu-chi-rieng.srt) |

## Tài liệu và thực hành

[Tải SDK](../sdk/heteroes-0.0.1-py3-none-any.whl) · [17 notebook](../sdk/heteroes-notebooks.zip) · [Tra API](../../../runtime/notebooks/00-muc-luc.ipynb) · [Hướng dẫn notebook](../../guides/notebook-vi.md)

Số video và số notebook khác nhau. Tên tệp và mã ô bên dưới mỗi video dẫn đến bài thực hành tương ứng. Để thử từ đầu, mở notebook bằng JupyterLab. Mã ô lấy từ nguyên bản đi kèm và có thể cần các biến từ những ô trước. Mặc định các thao tác gửi, tải mô hình lớn và hủy đều tắt. Dùng địa chỉ và quyền của nhóm bạn. Địa chỉ mạng, tài khoản và máy trên hình chỉ là ví dụ.

## Phạm vi và nguồn

- Bài 01 dùng bản ghi rút gọn của lab thử và GPU mô phỏng. Bản này có thêm lời đọc. Các bản cũ vẫn được giữ riêng.
- Bài 02–16 kết hợp ảnh chụp màn hình giao diện thử và JupyterLab, mã nguồn, sơ đồ và minh họa có chuyển động. Một số giao diện được chụp khi máy đã duyệt nhưng ngoại tuyến. Xem video 01 để theo dõi trình tự ghép và duyệt.
- Đã thực thi 17 notebook với 130 ô mã trên CPU. Bài 05 và phần CPU của bài 10 dùng kết quả huấn luyện Qwen2 nhỏ và đối chiếu mã băm. Điểm kiểm định không tăng. Các bộ chấm trong 13–16 chạy với câu trả lời mẫu. Nhánh gửi của notebook 01 và 12–15 đã thử trên hệ thống cô lập có thiết bị và mô hình mô phỏng, đến trạng thái chờ. Chưa chạy huấn luyện GPU mới.
- Số đo lịch sử E4 ở video 08 và 14 lấy từ `runtime/notebooks/experiments/results/e4-countdown-qwen15.json` của dự án. E4 dùng Qwen2.5-1.5B. Các nhóm tốc độ có số thế hệ khác nhau. Ví dụ trong notebook nhỏ chỉ dùng để thử quy trình.
- Lời đọc tiếng Việt được tổng hợp bằng Piper với giọng `vi_VN-vais1000-medium`, chỉnh nhịp và cân âm cho từng cảnh. Dữ liệu giọng [VAIS-1000 Vietnamese Speech Synthesis Corpus](https://ieee-dataport.org/documents/vais-1000-vietnamese-speech-synthesis-corpus) theo [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
