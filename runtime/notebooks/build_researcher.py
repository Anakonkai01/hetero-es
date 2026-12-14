"""Rebuild the Vietnamese course and its cell-level API index using only Python 3.12."""

import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from lessons import basics, research, runs, cases, local
from lessons.common import Lesson


def contents(books):
    index = Lesson(
        0,
        "muc-luc",
        "Học HeteroES theo việc cần làm",
        """**Lần đầu dùng lab** · Mở bài 01. Làm được trên laptop, chưa cần tài khoản. Khi muốn chạy thật,
tạo hoặc tham gia workspace trên web rồi dùng bài 02 để kiểm tra thiết bị. Khi chỉ muốn xem lại, đi thẳng bài 09.
Mỗi tệp đã chứa các ô chuẩn bị của riêng mình. Các liên kết tương đối bên dưới hoạt động sau khi giải nén cả bộ.

**Cài đặt một lần** · Dùng Python 3.12 trong môi trường riêng. Lấy tệp .whl từ cùng lab với notebook.
Trong thư mục chứa tệp, chạy các lệnh sau ở terminal của môi trường đó.

```bash
python -m pip install ./heteroes-0.0.1-py3-none-any.whl huggingface_hub datasets matplotlib jupyterlab
python -m jupyter lab
```

Chọn kernel của môi trường vừa cài. Bài 16 cần thêm PyTorch và Transformers. Các bài còn lại
không cần thư viện GPU. Khi đã cài SDK, thử **Restart Kernel and Run All Cells** trước khi chỉnh.
Mặc định không kết nối lab, không yêu cầu mật khẩu, không lấy mô hình lớn và không dùng GPU.
Đọc nhãn **MINH HỌA**. Chỉ số đo sau khi chạy thật mới mô tả máy của bạn.

### Từ câu hỏi đến kết quả

| Bạn muốn làm gì? | Mở bài |
|---|---|
| Gửi thí nghiệm đầu hoặc thay dữ liệu và mô hình | 01 → 02 → 03 → 04 |
| Viết luật chấm, điều khiển cách học | 05 → 06 → 07 → 08 |
| Hiểu việc chờ, đo tốc độ, chọn điểm lưu | 09 → 10 → 11 |
| Tìm mẫu để sửa theo bài toán riêng | 12, 13, 14 hoặc 15 |
| Huấn luyện thật trên máy không có GPU | 16 |

**Các đơn vị cần phân biệt** · Một dòng là một câu. Một biến thể là một bộ trọng số có nhiễu.
Mỗi thế hệ chấm cả quần thể trên cùng một lô câu rồi cập nhật. Một lần chạy gồm nhiều thế hệ.
Checkpoint giữ một điểm có thể phục hồi. Ledger trên máy điều phối ghi lịch sử chi tiết.""",
    )
    index.step(
        "Kiểm tra đúng kernel",
        """Nếu import thất bại, mở terminal của kernel đang dùng để cài SDK.
Bảng dưới xác nhận các trường cấu hình mà bản SDK trong kernel đang cung cấp.""",
        """import sys
from dataclasses import fields
from heteroes.sdk import ESConfig
print(sys.executable)
print("Số trường ESConfig", len(fields(ESConfig)))
print(", ".join(f.name for f in fields(ESConfig)))""",
    )
    index.md("## Danh mục tệp\n\n" + "\n".join(f"- [{b.n:02} · {b.title}]({b.filename})" for b in [index, *books]))
    refs = defaultdict(list)
    for b in books:
        for cell in b.cells:
            for symbol in cell["metadata"].get("api", []):
                refs[symbol].append(f"[{cell['id']}]({b.filename})")
    index.md("""## Tra cứu theo mã ô

Bấm mã để mở bài, rồi tìm mã trong tiêu đề ngay trên ô code. Ví dụ `b01-02` là ô thực hành thứ hai của bài 01.
Các mã dẫn tới nơi giới thiệu hoặc sử dụng cụ thể, không liệt kê mọi lần lặp lại. `Lab.upload`,
`Lab.request`, `safe_view` và `self_contained` là công cụ cấp thấp. Người dùng thông thường nên bắt đầu
với `ESTrainer.submit`. Việc tạm dừng và tiếp tục cùng một lần chạy được thực hiện trên web.
`evaluate` ở bài 16 là hàm bổ trợ của runtime, ngoài hai mô-đun SDK.""")
    for title, select in [
        ("Đối tượng và phương thức", lambda s: not s.startswith("ESConfig.") or s == "ESConfig.to_config"),
        ("Tất cả tham số ESConfig", lambda s: s.startswith("ESConfig.") and s != "ESConfig.to_config"),
    ]:
        table = [f"### {title}", "", "| API | Bài và ô |", "|---|---|"]
        table.extend(f"| `{key}` | {', '.join(refs[key])} |" for key in sorted(refs) if select(key))
        index.md("\n".join(table))
    index.md("""## Trước khi gửi

- Chọn đúng workspace, người điều phối và worker. Không gửi dữ liệu hoặc mã chưa được phép chia sẻ.
- Xem `lab_spec()`. Kiểm tra tổng số câu train và chi phí của các lần validation, sao lưu, audit.
- Ghi lại ID, commit mô hình, mã băm dữ liệu, seed và phiên bản luật chấm. Giữ kín tệp phiên và biên nhận.
- Muốn dùng lại kết quả, giữ ID. Muốn chạy độc lập, chọn thư mục biên nhận mới. Muốn lấy trọng số, cần mạng riêng.
- Lỗi giữa chừng có thể để lại trạng thái trong kernel. Khởi động lại, giữ các công tắc tắt rồi chạy từng bước.
  Khi chia sẻ bài, xóa đầu ra, tên máy, ID của lab và mọi đường dẫn riêng trước.""")
    return index


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT)
    out = parser.parse_args().out
    out.mkdir(exist_ok=True, parents=True)
    books = [
        make()
        for make in (
            basics.first,
            basics.access,
            basics.dataset,
            basics.model,
            research.scoring,
            research.functions,
            research.parameters,
            research.engines,
            runs.monitoring,
            runs.comparison,
            runs.recovery,
            cases.gsm,
            cases.countdown,
            cases.multiple_choice,
            cases.custom,
            local.cpu,
        )
    ]
    books.insert(0, contents(books))
    english = [
        "Learning paths and SDK index",
        "Your first 8 × 3 experiment",
        "Sign in and choose lab devices",
        "Import CSV and JSONL data",
        "Register models and estimate memory",
        "Test all eight built-in scorers",
        "Write rewards, samplers and coefficients",
        "Design reproducible experiments",
        "Match decoders to weight spaces",
        "Monitor, reopen and export results",
        "Compare one GPU with several GPUs",
        "Select a checkpoint and evaluate on held-out data",
        "GSM8K and boxed answers",
        "Countdown with number constraints",
        "Multiple choice and position bias",
        "A custom customer support rubric",
        "Train and continue a tiny model on CPU",
    ]
    catalog = []
    for i, b in enumerate(books):
        assert b.n == i
        b.write(out)
        catalog.append(dict(file=b.filename, title=b.title, en=english[i]))
    (out / "catalog.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
