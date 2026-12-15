# Sản phẩm cuối kỳ HeteroES (15/12/2026)

Nhóm thực hiện: Nguyễn Trần Hoàng Nhân (523H0164) và Nguyễn Nhựt Khang (523H0145).
Giảng viên hướng dẫn: PGS.TS Lê Anh Cường.

| Cần gì | Mở ở đây |
| --- | --- |
| Báo cáo tiếng Việt, 78 trang | [PDF](report/HeteroES-Bao-cao-TDTU.pdf) · [Word](report/HeteroES-Bao-cao-TDTU.docx) |
| Slide bảo vệ, 22 slide chính và 12 slide dự phòng | [PowerPoint](slides/HeteroES-Slides.pptx) · [PDF](slides/HeteroES-Slides.pdf) |
| Lời thuyết trình theo từng slide | [loi-thuyet-trinh.md](slides/loi-thuyet-trinh.md) |
| Clip demo dùng trong slide, 2 phút 35 giây, không có tiếng | [HeteroES-Demo.mp4](slides/HeteroES-Demo.mp4) |
| 16 video hướng dẫn có giọng đọc và phụ đề, 21 phút 28 giây | [Danh sách video](videos/README.md) |
| 17 notebook tiếng Việt, từ lần đầu đến tự viết bộ chấm | [Hướng dẫn và mục lục](../guides/notebook-vi.md) · [Tải ZIP](sdk/heteroes-notebooks.zip) |
| Gói SDK để cài bằng `pip` | [heteroes-0.0.1-py3-none-any.whl](sdk/heteroes-0.0.1-py3-none-any.whl) |
| Tự chạy demo trên GPU của mình, khoảng 20 phút | [demo-vi.md](../guides/demo-vi.md) · [demo.ipynb](../../runtime/notebooks/demo.ipynb) |
| Dựng lab và cho mượn GPU | [lab-setup-vi.md](../guides/lab-setup-vi.md) · [quickstart-vi.md](../guides/quickstart-vi.md) |
| Notebook và kết quả các thí nghiệm huấn luyện | [runtime/notebooks/experiments](../../runtime/notebooks/experiments/README.md) |
| Giải thích hệ thống | [how-it-works-vi.md](../guides/how-it-works-vi.md) |

GitHub có thể không phát trực tiếp tệp MP4. Khi đó, bấm nút tải về rồi mở bằng trình phát trên máy.

## Số liệu và bản cũ

Hai thư mục dưới đây nằm trên nhánh `evidence-archive`.

- [Nguồn của báo cáo và slide](https://github.com/Anakonkai01/hetero-es/blob/evidence-archive/docs/evidence/2026-12-15-final-report-sources/README.md):
  nội dung gốc, chương trình vẽ hình, dữ liệu kèm báo cáo và bảng chỉ nguồn của từng số đo.
- [Các bản trước](https://github.com/Anakonkai01/hetero-es/blob/evidence-archive/docs/evidence/2026-12-15-earlier-deliverables/README.md):
  báo cáo giữa kỳ, bản nộp 27/11 và 04/12, poster A1, video giải thích 32 phút, báo cáo tiếng Anh, bộ câu hỏi phản biện.
  Số liệu và cách trình bày ở các bản này khác bản cuối. Khi trích dẫn, hãy dùng báo cáo ở trên.

[Mục lục toàn bộ bằng chứng](../EVIDENCE-INDEX.md)

## Giới hạn

- Chưa đo HeteroES với vLLM trên bốn GPU cùng loại, nên chưa có phép so với ES at Scale ở cấu hình này.
- Bản tiếng Anh và bộ câu hỏi phản biện chưa cập nhật theo báo cáo cuối, nên được xếp vào các bản trước.
- Các số cũ trong video 08 và 14 có ghi rõ là số đo lịch sử. Video 01 dùng GPU mô phỏng.

Giọng đọc trong 16 video do Piper tổng hợp từ dữ liệu [VAIS-1000](https://ieee-dataport.org/documents/vais-1000-vietnamese-speech-synthesis-corpus),
giấy phép [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
