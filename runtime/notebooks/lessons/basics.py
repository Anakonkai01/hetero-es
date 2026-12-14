from .common import Lesson, toy, connect, model_cell, plan, submit, results, graph


def first():
    b = Lesson(
        1,
        "",
        "Từ một câu hỏi đến lần chạy 8 × 3",
        """Bạn phụ trách mô hình, câu hỏi và luật tính điểm. Máy điều phối (coordinator) tạo kế hoạch, gom điểm
và cập nhật trọng số. Các worker chạy thử những biến thể trên GPU. Mục tiêu của bài là kiểm tra một vòng
đầy đủ trước khi tăng quy mô. Bạn có thể xem trước tất cả bước mà không cần GPU.

**Hãy thử đoán.** Nếu mô hình trả lời “Ban đầu có 1, thêm 3 nên được 4” thì nên lấy số nào?
Bắt đầu từ một phép tính mà chính bạn có thể chấm bằng tay.""",
    )
    toy(b)
    b.step(
        "Thử bộ chấm trước khi gửi",
        """`last-integer` đọc số nguyên cuối cùng, đối chiếu với cột `answer` kiểu số nguyên.
Một biến thể nhận trung bình điểm trên mọi câu trong lô. Dòng thứ hai đúng phép cộng nhưng có số thừa ở cuối.
Đây là lỗi giao ước đầu ra. Việc tăng số GPU không giúp bộ chấm hiểu đúng hơn.""",
        """from heteroes.v3.scoring import score
rule = {"kind":"declarative", "version":1, "codeSha256":None, "config":{}, **scorer}
texts = ["1 + 3 = 4", "5. Bước 2", "Không biết"]
mean, parts = score(rule, texts, data.rows(limit=3))
print(parts, "trung bình", round(mean, 3))
assert parts == [1.0, 0.0, 0.0]""",
    )
    b.md("""### Một thế hệ ES làm gì?

1. Lấy cùng lô câu hỏi cho các biến thể để việc so sánh công bằng.
2. Từ trọng số hiện tại, tạo một biến thể bằng nhiễu có seed và biên độ `sigma`. Worker sinh câu trả lời.
3. Coordinator chấm các câu, chuyển điểm thành hệ số rồi cộng các hướng nhiễu có trọng số với bước `alpha`.
4. Bắt đầu thế hệ sau từ trọng số đã cập nhật. Biến thể thắng một lô không tự động trở thành mô hình kế tiếp.

Nếu muốn xem thay đổi trọng số thật ngay trên máy cá nhân, mở bài 16. Muốn dùng GPU của lab,
chọn workspace trên web, xem **Máy GPU** rồi bật các ô kết nối, lấy mô hình và gửi dưới đây.""")
    connect(b)
    model_cell(b)
    plan(b, "So hoc tieng Viet")
    submit(b)
    results(b)
    graph(b)
    b.end(
        "Tám biến thể × ba thế hệ × tám câu là 192 câu train. Một GPU có thể nhận nhiều việc hơn GPU khác. Kiểm tra xem cả ba thế hệ đã xong rồi mới cộng việc. Với 4 câu validation, chỉ đổi một câu đúng đã làm tỷ lệ thay đổi 25 điểm phần trăm.",
        "Nếu không thấy máy, kiểm tra đúng workspace và quyền đóng góp ở Máy GPU. Nếu chờ lâu, xem lý do ở Thí nghiệm. Nếu mất mạng sau gửi, giữ biên nhận và kiểm tra ID trước khi tạo mới.",
        "Đổi câu trả lời thứ hai thành `Bước 2. Kết quả 5`. Dự đoán trung bình mới rồi kiểm lại. Sau đó tăng riêng `batch_size` lên 16 và tính số câu cần chấm.",
    )
    return b


def access():
    b = Lesson(
        2,
        "ket-noi",
        "Đăng nhập và chọn máy cho lab",
        """Bạn có laptop, chủ máy đã ghép GPU, nhưng máy chưa nhận việc. Bài này tách ba câu hỏi.
Bạn đang ở workspace nào? Máy đã được duyệt và bật chưa? Máy nào có thể điều phối?""",
    )
    b.md("""### Từ ghép đến nhận việc

| Người thực hiện | Việc cần làm | Dấu hiệu |
|---|---|---|
| Chủ máy | Cài worker từ đúng lab. Lấy mã ở Máy GPU | Mã dùng một lần, hết hạn sau 10 phút |
| Chủ máy | Nhận lời mời hoặc xin vào workspace | Có thể ghép trước, cần tư cách thành viên khi duyệt |
| Quản trị lab | Duyệt chính thiết bị tại Máy GPU | Trạng thái đã duyệt |
| Chủ máy | Bật đóng góp | Online và ON, chưa bị giữ chỗ |
| Quản trị lab | Xem hàng đợi trong Quản trị | Hàng đợi cho phép điều phối |

Không nhập mã ghép vào notebook. Tạo workspace cho quản trị viên vẫn chưa cấp quyền cho chủ máy.""")
    connect(b)
    b.step(
        "Phiên lưu sẵn và vòng đời đăng nhập",
        """Có thể dùng `Lab.from_session` thay cho ô trước nếu bạn đã dùng `scripts/lab-login.py` trong bản mã nguồn.
Chỉ trỏ tới tệp riêng của bạn. Khi SDK nhận 401, phương thức này có thể đọc lại phiên mới đã lưu cho cùng lab.
Với `Lab.connect`, đăng nhập lại khi hết phiên. Không in đối tượng phản hồi đăng nhập hoặc chia sẻ tệp phiên.
`Lab.request` là lối gọi cấp thấp. Ở đây chỉ đọc danh sách worker, rồi đếm số dòng.""",
        """DOC_PHIEN = False
if DOC_PHIEN:
    lab = Lab.from_session()
    print("Workspace từ tệp", lab.workspace)
if lab is not None:
    try:
        raw = lab.request("GET", "/api/v1/workers")
        print("Số mục trả về", len(raw))
    except LabError:
        print("Kiểm tra lại phiên và quyền workspace trước khi thử lại.")""",
        "Lab.from_session Lab.request LabError",
    )
    b.step(
        "Đọc một thiết bị",
        """`Device.of` chuyển một bản ghi API thành đối tượng Python. Dữ liệu dưới đây do bài tạo.
Các cờ online, bật đóng góp và bận độc lập. `qualified_for` trả danh sách mã băm mô hình đã được kiểm định theo
phiên bản bộ sinh nhiễu. Kiểm định cho strict có định danh riêng. Danh sách trống chưa khẳng định máy hỏng.""",
        """from heteroes.sdk_lab import Device
from heteroes.noise.contracts import ENGINE_V2
def example(name, enabled, coordinator=False):
    return Device.of({"workerId": name, "deviceId": "id-" + name, "connectionStatus":"ONLINE",
                      "contributionEnabled":enabled, "profile":{"gpuName":"GPU minh họa",
                      "vramTotalMb":12288, "coordinator": coordinator}})
devices = [example("a", True, True), example("b", False)] if lab is None else lab.devices()
for d in devices:
    print(d.name, d.worker_id, d.device_id, "điều phối", d.coordinator,
          "số mô hình đã kiểm định", len(d.qualified_for(ENGINE_V2)))""",
        "Device Device.of Device.qualified_for",
    )
    b.step(
        "Lập danh sách ngắn",
        """Tra một máy bằng `lab.device` với tên hoặc ID. Tên trùng thì dùng worker ID.
Chọn 1–10 worker. vLLM và strict cần coordinator GPU. Nếu muốn một GPU vừa điều phối vừa làm worker,
phải còn đủ bộ nhớ và được lab chấp nhận. Khi chỉ có một máy, kiểm tra cách phân vai trước khi gửi.""",
        """available = [d for d in devices if d.online and d.on and not d.busy and not d.cpu_only]
print("Có thể xem xét", [d.worker_id for d in available])
print("Có vai trò điều phối", [d.name for d in available if d.coordinator])
if lab is not None and available:
    chosen = lab.device(available[0].worker_id)
    print("Đã tra lại", chosen.name, chosen.gpu)
if lab is None:
    assert [d.worker_id for d in available] == ["a"]""",
        "Lab.device",
    )
    b.end(
        "Ở mẫu, máy b vẫn online nhưng chủ máy đã tắt đóng góp. Danh sách ngắn là ảnh chụp hiện tại. Chỉ lab mới quyết định máy có được nhận công việc lúc gửi.",
        "Nếu có 401, làm mới phiên. Nếu có 403, kiểm tra quyền chứ đừng gửi liên tục. Nếu ghép mã lần hai bị từ chối, lấy một mã mới từ đúng lab.",
        "Cho b bật đóng góp rồi đặt `devices[1].busy = True` trong ví dụ ngoại tuyến. Dự đoán máy còn được chọn hay không. Giải thích điều gì sẽ xảy ra khi chủ máy rời workspace.",
    )
    return b


def dataset():
    b = Lesson(
        3,
        "du-lieu",
        "Đưa CSV và JSONL vào thí nghiệm",
        "Tạo hai tệp có cùng nội dung, xử lý khác biệt kiểu dữ liệu, phát hiện rò rỉ giữa các tập rồi chứng minh hai cách nhập cho cùng dấu vân tay.",
    )
    b.step(
        "Đổi tệp ngoài thành các dòng Python",
        """Bộ đọc CSV luôn trả chuỗi. Bộ đọc JSONL giữ số nguyên. Nếu quên đổi `dap_an`, phép so sánh với số nguyên có thể trả sai.
Dùng UTF-8 và `newline=""` khi mở CSV. Với dữ liệu thật, chỉ thay hai đường dẫn ở ô kế tiếp, tránh ghi vào tệp gốc.""",
        r"""import csv
raw = [{"cau": f"{i} nhân 2 bằng bao nhiêu?", "dap_an": 2*i, "nhom": "nhân"} for i in range(20)]
csv_path = work / "mau.csv"
jsonl_path = work / "mau.jsonl"
with csv_path.open("x", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=list(raw[0]))
    writer.writeheader()
    writer.writerows(raw)
with jsonl_path.open("x", encoding="utf-8") as f:
    for row in raw:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
print(raw[0])""",
    )
    b.step(
        "Chuẩn hóa và kiểm tra định danh",
        """Dùng `prompt_field` nếu cột câu hỏi có tên khác. Mỗi cột phụ nên là chuỗi, số hữu hạn, boolean hoặc null.
Tách hoặc mã hóa danh sách thành chuỗi. Mã băm phụ thuộc nội dung và thứ tự. Tránh đưa thông tin cá nhân
vào dữ liệu, vì cả cột phụ cũng được gửi đi.""",
        """with csv_path.open(encoding="utf-8-sig", newline="") as f:
    a = list(csv.DictReader(f))
with jsonl_path.open(encoding="utf-8") as f:
    b = [json.loads(line) for line in f if line.strip()]
def adapt(r):
    return {"cau": r["cau"].strip(), "answer": int(r["dap_an"]), "nhom": r["nhom"]}
x = Dataset.from_rows(map(adapt, a), prompt_field="cau", directory=work / "csv")
y = Dataset.from_rows(map(adapt, b), prompt_field="cau", directory=work / "jsonl")
assert x.sha256 == y.sha256
print(x.sha256, x.rows(limit=2))
print("Ước lượng độ dài", x.prompt_tokens(sample=20))""",
        "Dataset.prompt_tokens",
    )
    b.step(
        "Chia tự động hoặc chỉ định trước",
        """Tệp chung cần ít nhất 10 câu để bộ chạy chia 80/10/10. `Dataset.rows()` trên tệp chung chỉ đọc tệp gốc.
Dùng cùng `split_seed` để tái lập phép chia. Khi có tập thi chính thức, truyền đủ ba tập để không xáo trộn chúng.
Trong ví dụ này, các câu liền nhau cùng dạng nên cách chia tuần tự chỉ để minh họa.""",
        """from heteroes.v3.data import build, read_rows
auto = build(read_rows(x.files["all"], "cau"), split_seed=42)
print("Cách tự chia", {k: len(v) for k, v in auto["splits"].items()})
rows = list(map(adapt, a))
given = Dataset.from_rows(train=rows[:16], validation=rows[16:18], test=rows[18:],
                          prompt_field="cau", directory=work / "given")
print("Cách chỉ định", given.counts, given.rows("validation", limit=1))
assert given.rows("test") == rows[18:]""",
    )
    b.step(
        "Bắt câu trùng trước khi tải lên",
        """Cùng câu khác khoảng trắng vẫn là trùng. Thử cố tình đưa câu đầu của train vào test.
SDK báo hai vị trí tính từ 1. Kiểm tra cả người dùng, chủ đề hoặc tài liệu gốc vì hai cách diễn đạt
gần giống nhau vẫn có thể lọt qua kiểm tra trùng chính xác.""",
        """bad = dict(rows[0], cau="  " + rows[0]["cau"].replace(" ", "   "))
try:
    Dataset.from_rows(train=rows[:16], validation=rows[16:18], test=[bad],
                      prompt_field="cau", directory=work / "bad")
except ValueError as exc:
    assert "train row 1" in str(exc) and "test row 1" in str(exc)
    print("Lỗi được tạo chủ động", exc)
else:
    raise AssertionError("Mẫu trùng phải bị từ chối.")
assert not (work / "bad").exists()""",
    )
    b.end(
        "Hai mã băm bằng nhau chứng minh nội dung sau chuẩn hóa giống nhau. Kiểm tra thêm số câu theo nhóm và phân bố độ dài ở từng tập. Ước lượng token không thay thế tokenizer của mô hình.",
        "Dùng utf-8-sig nếu tên cột đầu có ký tự BOM. Với JSONL, mỗi dòng phải là một đối tượng. Khi dùng bộ chấm số nguyên, đổi chuỗi số sang int trước khi gửi.",
        "Đảo thứ tự hai dòng và so mã băm. Tạo một tệp có câu trống để xem lỗi nằm ở bước nào. Thử giữ một chủ đề chỉ ở test.",
    )
    return b


def model():
    b = Lesson(
        4,
        "mo-hinh",
        "Đăng ký mô hình và ước tính bộ nhớ",
        "Bạn đang chọn giữa mô hình Hub và mô hình đã tinh chỉnh trong thư mục riêng. Học cách xác minh nguồn, xem số đo của GPU và chọn kích thước lô trước khi gửi.",
    )
    model_cell(b)
    b.step(
        "Thư mục riêng và tệp an toàn",
        """Để dùng mô hình riêng, điền đường dẫn tới bản safetensors có cấu hình và tokenizer. `Model.from_path`
chỉ băm tệp tại chỗ. Khi gửi, loại UPLOAD cần đường riêng tới lab. `safe_view` là hàm hỗ trợ lọc snapshot Hub
có cả tệp mã và pickle. Không dùng nó để bỏ qua lỗi xác minh mô hình riêng.
Bài tạo thư mục thử chỉ có JSON và văn bản, không chứa mô hình.""",
        """from heteroes.sdk_lab import safe_view
folder = work / "snapshot"
folder.mkdir()
(folder / "config.json").write_text("{}", encoding="utf-8")
assert safe_view(folder) == folder
THU_MUC_RIENG = ""
if THU_MUC_RIENG:
    model = Model.from_path(THU_MUC_RIENG, "my-team/my-model")
    print(model.source, model.manifest_hash, len(model.manifest["files"]))
else:
    try:
        Model.from_path(folder, "demo/incomplete")
    except ValueError as exc:
        print("Ví dụ thiếu trọng số", exc)""",
        "safe_view Model.from_path",
    )
    b.step(
        "Vì sao hai GPU nhận chunk khác nhau?",
        """`batch_size` là số câu một biến thể phải trả lời. `eval_chunk` là số câu giao cho một lượt sinh.
Đầu tiên giữ batch bằng nhau giữa các biến thể. Sau đó cân đối chunk theo từng GPU. Hàm `suggest` cấp thấp
dùng số đo nếu có, nếu thiếu sẽ ước lượng theo VRAM. Mẫu giả lập hai GPU 8 và 16 GiB, đưa 16, 32, 64
vào danh sách giá trị tương thích HF FP32. Quan sát phần bộ nhớ vượt mức nền tăng theo độ dài.""",
        """from heteroes.sdk_lab import Device, Suggestion, suggest
devices = [Device.of({"workerId": k, "deviceId": k, "profile": {"vramTotalMb": v * 1024}})
           for k, v in [("A", 8), ("B", 16)]]
gib = 1024**3
sample = {"A":{"baseBytes": 2*gib, "totalBytes": 8*gib, "promptTokens":128, "newTokens":128,
               "chunks":[{"chunk":c, "peakBytes":p*gib, "ran":True} for c,p in [(16,4),(32,6),(64,9)]]}}
for length in (256, 512):
    hint = suggest(devices, sample, [16,32,64], tokens=length, train_rows=100)
    assert isinstance(hint, Suggestion)
    print("MINH HỌA", length, hint.batch_size, hint.per_device, hint.eval_chunks, hint.notes)
assert hint.per_device["A"] == 16""",
        "suggest Suggestion",
    )
    connect(b)
    b.step(
        "Xem đăng ký và kiểm định có chủ đích",
        """`model_asset` tìm đăng ký khớp mã băm. Chưa có thì dùng quy trình gửi ở bài 01, tự đăng ký và kiểm định.
`qualify` thủ công chỉ dành cho mô hình đã đăng ký. Việc này có thể chiếm GPU vài phút.
Chọn máy rảnh đã bật, đúng bộ giải mã, rồi kiểm tra `measurements`. Một số mô hình chưa có số đo.
vLLM tự gom câu, vì vậy để trống cả hai tham số chunk dù máy có nhiều VRAM.""",
        """KIEM_DINH = False
MAY = []
if KIEM_DINH and (lab is None or not model.manifest or not MAY):
    raise ValueError("Cần kết nối, mô hình thật và danh sách máy.")
if lab is not None and model.manifest:
    asset = lab.model_asset(model)
    print("Đã đăng ký", asset is not None)
    if KIEM_DINH:
        if asset is None:
            raise ValueError("Đăng ký qua submit trước.")
        lab.qualify(model, MAY, decoder="hf_generate", timeout=1800, every=10)
    print("Máy có số đo", list(lab.measurements(model)))
    print(lab.suggest(model, devices=MAY or None, prompt_tokens=128, decoder="hf_generate"))
    print(lab.suggest(model, decoder="vllm_greedy_v1"))""",
        "Lab.model_asset Lab.qualify Lab.measurements",
    )
    b.step(
        "Khi SDK chuyển một tệp",
        """Thông thường `submit` tự lấy kế hoạch, kiểm tra dữ liệu rồi gọi `Lab.upload`. Hàm cấp thấp dưới đây minh họa
giao diện khi viết tích hợp riêng. Chỉ dùng kế hoạch do đúng lab cấp cho chính tệp đó. Không in URL ký sẵn,
không lưu header vào notebook. Ô này chỉ định nghĩa hàm. Không tự viết URL tải trọng số lên đường công khai.""",
        """def send_planned_file(session, plan_from_lab, path):
    if not Path(path).is_file():
        raise FileNotFoundError(path)
    session.upload(plan_from_lab, Path(path))

print("Chưa gửi tệp nào.")""",
        "Lab.upload",
    )
    b.end(
        "Ở 256 token, A chọn 32 vì đỉnh 6 GiB dưới 90% của 8 GiB. Khi tăng gấp đôi, ước tính của chunk 32 là 10 GiB, nên A lùi xuống 16. B chưa đo nên chỉ có gợi ý.",
        "Nếu không thấy đăng ký, kiểm tra revision và workspace. Khi hết VRAM, giảm số token và đo lại trước khi đổi số biến thể. Với đường truyền riêng bị mất, nối LAN/Tailscale tới lab.",
        "Giữ mọi số đo, chỉ tăng totalBytes của A lên 16 GiB. Thử thêm train_rows=20. Giải thích vì sao batch có thể nhỏ hơn gợi ý cho một thiết bị.",
    )
    return b
