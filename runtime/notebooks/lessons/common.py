"""Shared material is copied into each notebook so a single download is sufficient."""

import ast
import json
from pathlib import Path
from textwrap import dedent


class Lesson:
    def __init__(self, number, slug, title, goal):
        self.n, self.title = number, title
        self.filename = ("researcher" if number == 1 else f"{number:02}-{slug}") + ".ipynb"
        self.cells = []
        self.count = 0
        self.md(f"# {number:02} · {title}\n\n{goal}")
        if number == 0:
            return
        extra = (
            " Bài CPU cần thêm `torch`, `transformers`, `safetensors` và `tokenizers`. "
            "Bài dùng một mô hình nhỏ khởi tạo tại chỗ."
            if number == 16
            else " Phần minh họa dùng CPU, không đăng nhập hay tải trọng số. "
            "Các ô có công tắc chỉ chạy thật sau khi bạn chủ động bật."
        )
        self.step(
            "Chuẩn bị sổ làm việc",
            "Dùng kernel Python 3.12. Trong môi trường của kernel, cài tệp SDK .whl từ **Tải về → Notebook** "
            "cùng `jupyterlab matplotlib huggingface_hub datasets`. Nếu nhận `ModuleNotFoundError`, so sánh "
            "`sys.executable` với Python dùng để cài gói, rồi khởi động lại kernel."
            + extra
            + "\n\nChạy từ trên xuống. Ô này tạo một thư mục riêng cạnh notebook để tránh ghi đè. "
            "Khi chạy lại từ đầu, giữ đường dẫn cũ nếu cần xem kết quả trước.",
            """import sys
import json
import tempfile
from pathlib import Path
from dataclasses import replace
from heteroes.sdk import ESConfig, ESTrainer, reward
from heteroes.sdk_lab import Dataset, Lab, LabError, Model

work = Path(tempfile.mkdtemp(prefix="hes-NUMBER-", dir=Path.cwd()))
print(sys.executable)
print("Thư mục của lượt này", work)""".replace("NUMBER", f"{number:02}"),
        )

    def add(self, kind, text, ident, metadata=None):
        text = dedent(text).strip()
        item = dict(cell_type=kind, id=ident, metadata=metadata or {}, source=text.splitlines(keepends=True))
        if kind == "code":
            item.update(outputs=[], execution_count=None)
        self.cells.append(item)

    def md(self, text):
        self.add("markdown", text, f"m{self.n:02}-{len(self.cells):02}")

    def step(self, title, note, code, api=""):
        self.count += 1
        label = f"b{self.n:02}-{self.count:02}"
        self.md(f"## {label} · {title}\n\n{note.strip()}")
        tree = ast.parse(dedent(code).strip())
        refs = api.split()
        for call in ast.walk(tree):
            if (
                isinstance(call, ast.Call)
                and isinstance(call.func, ast.Name)
                and call.func.id in ("ESConfig", "replace")
            ):
                refs.extend("ESConfig." + k.arg for k in call.keywords if k.arg)
        self.add("code", code, label, {"api": sorted(set(refs))} if refs else {})

    def end(self, reading, errors, task):
        self.md(f"## Đọc kết quả\n\n{reading}\n\n### Lỗi thường gặp\n\n{errors}\n\n### Bài tập\n\n{task}")

    def write(self, folder: Path):
        doc = dict(
            cells=self.cells,
            nbformat=4,
            nbformat_minor=5,
            metadata={
                "kernelspec": {"name": "python3", "display_name": "Python 3.12", "language": "python"},
                "language_info": {"name": "python", "version": "3.12"},
            },
        )
        (folder / self.filename).write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def connect(b):
    b.step(
        "Kết nối khi cần",
        """Giữ `DUNG_LAB = False` để học ngoại tuyến. Khi cần đọc dữ liệu thật, nhập đúng URL HTTPS và tên
workspace của bạn. Dùng tài khoản đăng nhập cục bộ của lab. `Lab.connect` sẽ hỏi tên và mật khẩu trong kernel.
Không dán mật khẩu vào ô. Nếu hết phiên, chạy lại ô đăng nhập rồi tạo lại đối tượng `Run` với mã đã lưu.
Kết nối chỉ mở phiên, chưa yêu cầu GPU.""",
        """DUNG_LAB = False
LAB_URL = "https://lab.heteroes.site"
WORKSPACE = ""
lab = None
if DUNG_LAB:
    if not WORKSPACE.strip():
        raise ValueError("Điền tên hoặc ID workspace để tránh chọn nhầm.")
    lab = Lab.connect(LAB_URL, workspace=WORKSPACE.strip())
    print("Workspace", lab.workspace)
    for d in lab.devices():
        print(d.name, d.gpu, d.vram_gb, "GiB", "online", d.online, "ON", d.on, "bận", d.busy)
else:
    print("Ngoại tuyến · chưa mở phiên lab")""",
        "Lab Lab.connect Lab.devices",
    )


def model_cell(b):
    b.step(
        "Chọn mô hình và khóa phiên bản",
        """Bản xem trước dùng một đối tượng `Model` minh họa, không chứa trọng số. Chỉ dùng nó để kiểm tra cấu hình.
Muốn chạy thật, cài `huggingface_hub` rồi bật `TAI_MO_HINH`. Lần đầu cần khoảng 1 GB cho Qwen2.5 0.5B.
Ghim commit để các GPU lấy đúng cùng tệp. Gửi tham chiếu Hub cho phép từng máy tự tải và kiểm tra mã băm.
Máy dùng notebook cũng cần chỗ trống để lập danh sách tệp.""",
        """TAI_MO_HINH = False
REPO = "Qwen/Qwen2.5-0.5B-Instruct"
REV = "7ae557604adf67be50417f59c2c2f167def9a775"
model = Model(REPO, "", REV, "REFERENCE", {})
if TAI_MO_HINH:
    model = Model.from_hf(REPO, revision=REV)
    print(model.id, model.revision, model.manifest_hash)
else:
    print("Xem trước cấu hình · không có trọng số")""",
        "Model Model.from_hf Model.manifest_hash",
    )


def toy(b):
    b.step(
        "Tạo dữ liệu có thể kiểm tra bằng tay",
        """Mỗi dòng chứa câu hỏi `prompt` và đáp án nguyên `answer`. Đưa ra số cuối cùng giúp bộ chấm
`last-integer` không lấy nhầm số trung gian. Giữ ba tập rời nhau. Train điều khiển cập nhật, validation giúp
chọn cấu hình, test dành cho đánh giá cuối. Đây là bài kiểm tra luồng xử lý, chưa đo khả năng suy luận.""",
        """rows = [{"prompt": f"Có {n} quả, thêm 3 quả. Trả lời bằng một số.", "answer": n + 3}
        for n in range(1, 25)]
data = Dataset.from_rows(train=rows[:16], validation=rows[16:20], test=rows[20:],
                         directory=work / "data")
scorer = {"name": "last-integer"}
print(data.counts, data.rows(limit=1))
assert sum(data.counts.values()) == 24""",
        "Dataset Dataset.from_rows Dataset.rows",
    )


def plan(b, name, tokens=64, custom=False):
    arg = "reward_func=support" if custom else "scorer=scorer"
    b.step(
        "Đọc cấu hình trước khi dùng GPU",
        """Một thế hệ tạo 8 biến thể và cho chúng làm cùng lô câu hỏi. Ba thế hệ tạo 24 lượt chấm biến thể.
`sigma` đặt biên độ nhiễu. `alpha` điều khiển bước cập nhật. `centered-rank@1` dùng thứ hạng nên ít chịu ảnh hưởng
của một điểm quá lớn. Đặt `validation_interval=1` và `backup_interval=1` để dễ xem một lần thử ngắn.
Kiểm định, validation, lưu điểm và kiểm tra chéo đều có thể tốn thêm thời gian.

Với vLLM để bộ giải mã tự gom câu. `lab_spec` kiểm tra cấu hình có thể gửi, chưa kiểm tra bộ nhớ hay quyền
trên máy thật. Ước tính dưới đây chỉ tính các câu train, chưa gồm audit và validation.""",
        f'''NAME = "{name}"
DECODER = "vllm_greedy_v1"
batch = min(8, data.counts["train"])
if lab is not None and model.manifest:
    hint = lab.suggest(model, data, decoder=DECODER, max_new_tokens={tokens})
    batch = min(batch, hint.batch_size)
    print(hint)
args = ESConfig(model=model, dataset=data, decoder=DECODER, population=8, generations=3,
                batch_size=batch, sigma=0.001, alpha=0.0005, coefficient_rule="centered-rank@1",
                max_new_tokens={tokens}, validation_interval=1, backup_interval=1)
trainer = ESTrainer(args, {arg}, code_dir=work / "code")
spec = trainer.lab_spec(name=NAME)
assert "evalChunk" not in spec and "evalChunks" not in spec
print("Lượt trả lời train", args.population * args.generations * batch)
print("Kiểu số", args.eval_dtype, "· bộ chấm", spec["scorer"]["name"])''',
        "ESConfig ESTrainer ESTrainer.lab_spec Lab.suggest",
    )


def submit(b, directory="submit"):
    b.step(
        "Gửi một lần hoặc mở lại",
        """Nhập `RUN_ID` để xem lại một lần chạy trong workspace. Khi muốn gửi mới, điền tên hoặc ID từ danh sách
ở ô kết nối và bật `GUI`. Chọn 1–10 worker được duyệt, đang online, bật đóng góp và rảnh. vLLM cần coordinator
có GPU. Việc gửi có thể kích hoạt kiểm định, tải tệp, xếp hàng và dùng GPU của người khác. Chỉ bật khi được phép.

Giữ thư mục biên nhận `lab-offer.json` riêng tư. Khi mạng đứt, thử lại với cùng đầu vào và đường dẫn biên nhận.
Một thư mục trống khác tạo lượt độc lập. Ghi lại ID ngay khi gửi xong để lần sau khỏi gửi hai lần.""",
        f'''GUI = False
RUN_ID = ""
COORDINATOR = ""
WORKERS = []
receipt = work / "{directory}"
run = None
if GUI and RUN_ID:
    raise ValueError("Chọn một việc, gửi mới hoặc mở ID có sẵn.")
if RUN_ID:
    if lab is None:
        raise ValueError("Hãy kết nối đúng workspace trước.")
    run = lab.run(RUN_ID)
elif GUI:
    if lab is None or not model.manifest or not COORDINATOR or not WORKERS:
        raise ValueError("Cần phiên lab, mô hình thật và các máy được phép dùng.")
    run = trainer.submit(lab, coordinator=COORDINATOR, workers=WORKERS, name=NAME,
                         directory=receipt, qualify=True)
if run is not None:
    print(run.id, run.url, run.status())
else:
    print("Chưa gửi. Có thể sửa cấu hình và kiểm tra lại.")''',
        "ESTrainer.submit Lab.run Run.url Run.status",
    )


def results(b):
    b.step(
        "Đọc điểm và khối lượng theo GPU",
        """Nếu đã gửi hoặc mở lại ID, chạy lại ô này để lấy ảnh chụp mới. `watch()` vẽ cho tới khi kết thúc.
Ngắt ô chỉ dừng xem. Khi chưa có ID, bảng dùng số minh họa. Chỉ số thế hệ trong SDK bắt đầu từ 0.
`rewardBest` là điểm của biến thể tốt nhất trong lô train. Nó không đo chất lượng mô hình sau cập nhật.""",
        """THEO_DOI = False
if run is None:
    print("MINH HỌA · các số dưới đây do bài học tạo")
    summary = {"status": "MINH HỌA",
               "generations": [{"generation": i, "rewardMean": m, "rewardBest": v}
                               for i, (m, v) in enumerate([(0.25, 0.5), (0.375, 0.75), (0.5, 0.75)])],
               "validation": [], "partialTimeline": False, "completedPerDevice": {"A": 16, "B": 8}}
else:
    if THEO_DOI:
        run.watch(every=5)
    summary = run.results()
print(summary["status"], "· việc đã xong", summary["completedPerDevice"])
if summary["partialTimeline"]:
    print("Lịch sử bị rút gọn. Cần ledger trên coordinator để đếm đầy đủ.")
for g in summary["generations"]:
    print(g["generation"] + 1, "· trung bình", g["rewardMean"], "· tốt nhất", g["rewardBest"])
print("Validation", summary["validation"])""",
        "Run.watch Run.results",
    )


def graph(b):
    b.step(
        "Vẽ đường điểm",
        """Trục ngang là thứ tự thế hệ. So cả hai đường để xem điểm tốt nhất có đại diện cho cả lô không.
Nếu lô thay đổi, hãy kiểm tra thêm validation trên cùng một tập cố định. Không điền số 0 vào thế hệ còn thiếu.""",
        """import matplotlib.pyplot as plt
history = summary["generations"]
if history:
    fig, ax = plt.subplots(figsize=(7, 3))
    for key, label in [("rewardMean", "Trung bình"), ("rewardBest", "Tốt nhất")]:
        ax.plot([g["generation"] + 1 for g in history], [g[key] for g in history], "o-", label=label)
    ax.set(xlabel="Thế hệ", ylabel="Điểm train", title=str(summary["status"]))
    ax.legend()
    fig.tight_layout()
    plt.show()
    plt.close(fig)
else:
    print("Chưa có thế hệ hoàn tất.")""",
    )
