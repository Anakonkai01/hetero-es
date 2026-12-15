# Video demo lab HeteroES (quay 26/11/2026, 02:00)

`HeteroES-demo-lab-20261126.mp4`, 4 phút 58 giây, 1600×900, không lời, có màn hình tiêu đề 4 giây và chú thích tiếng Việt ở chân hình. Quay tự động bằng Playwright trên lab thật
`https://lab.heteroes.site` (chỉ xem, không thay đổi gì). Lúc quay, các máy mượn đã tắt nên trang Máy GPU chỉ có
5070ti-nhan online; run đang chạy là run đo tốc độ `e4-speed-backup10-1gpu` (cấu hình E4, 1 GPU). Phần E4 (bốn GPU)
là run đã xong `e4-countdown-qwen15-segment-02`.

| Thời điểm | Nội dung |
|---|---|
| 0:00 | Màn hình tiêu đề |
| 0:04 | Đăng nhập lab |
| 0:14 | Bảng điều khiển |
| 0:52 | Các máy GPU |
| 1:04 | Danh sách thí nghiệm |
| 1:12 | Run đang chạy: tổng quan |
| 1:26 | Run đang chạy: trực tiếp |
| 2:21 | Run đang chạy: các thế hệ |
| 2:31 | E4 (4 GPU): tổng quan, audit, điểm khôi phục |
| 2:48 | E4: phát lại (replay) |
| 3:21 | E4: các thế hệ |
| 3:29 | E4: chi tiết một thế hệ |
| 3:39 | E4: cấu hình |
| 3:49 | Mô hình |
| 3:58 | Vận hành lab |
| 4:08 | Notebook thí nghiệm E4 |

Quay lại: `HETEROES_ADMIN_PASSWORD=… NODE_PATH=~/projects/heteroes/node_modules node ../src/demo_video.cjs <thư mục mới> <run đang chạy> <run đã xong> [notebook.html]`, rồi thêm tiêu đề và chú thích bằng ffmpeg (`raw-20261126/captions/`: `title.png`, `filter.txt`).

# Video thử chịu lỗi (quay 26/11/2026, 11:24–12:03)

`HeteroES-demo-chiu-loi-20261126.mp4`, 2 phút 3 giây, 1600×900, không lời, màn hình tiêu đề 4 giây và chú thích tiếng Việt.
Run `e4-speed-fault-demo` (`94d9b883…`, cấu hình E4, 16 thế hệ, 5070 Ti máy Nhân + 5070 Ti máy Nhựt). Script
`~/heteroes-experiments/borrowed-20261126/fault_controller.py` thao tác trên máy Nhựt: thế hệ 3 `kill -9` worker, thế hệ 8
`heteroes-worker off`, thế hệ 11 `heteroes-worker on` + thêm lại vào run; trình duyệt tự động quay trang lab
(`../src/fault_demo_video.cjs`). Video thô 39 phút và các đoạn cắt: `raw-fault-20261126/` (`clip/segs.tsv`: thời điểm cắt
và chú thích). Kết quả: run xong 16/16 thế hệ, audit 12/12 khớp (báo cáo mục 5.13.9).
