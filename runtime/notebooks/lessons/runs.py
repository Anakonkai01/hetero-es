from .common import Lesson, toy, model_cell, connect, plan, graph


def monitoring():
    b = Lesson(
        9,
        "theo-doi",
        "Theo dõi, mở lại và xuất kết quả",
        "Bạn đã gửi một thí nghiệm rồi đóng laptop. Dùng ID để kết nối lại, phân biệt chờ với đang chạy, vẽ điểm và xuất bảng mà không cần tải mô hình. Đoạn mô phỏng gọi chính các phương thức đọc của SDK.",
    )
    connect(b)
    b.step(
        "Đọc một lần chạy đã có",
        """Chép ID từ URL `/experiments/<ID>` vào `RUN_ID` khi dùng lab. `lab.run` chỉ tạo đối tượng, lần đọc đầu
tiên mới xác minh quyền. Đoạn ngoại tuyến thay tầng mạng bằng dữ liệu minh họa có một việc lỗi và lịch sử bị
cắt. `Run` trong cả hai nhánh là lớp thật của SDK. Chỉ in trường cần dùng, tránh chia sẻ phản hồi thô.""",
        """from heteroes.sdk_lab import Run
RUN_ID = ""
class Sample:
    url = "https://example.invalid"
    def request(self, method, path):
        assert method == "GET"
        if path.endswith("/timeline"):
            return {"history":{"partial":True},
                    "generations":[{"index":i, "doneMs":(i+1)*1000, "rewardMean":m, "rewardBest":v}
                                   for i,m,v in [(0,0.25,0.5), (1,0.375,0.75)]],
                    "jobs":[{"workerId":w, "status":s} for w,s in
                            [("a","SUCCEEDED"),("b","FAILED"),("a","SUCCEEDED"),("b","SUCCEEDED")]]}
        if "/events?" in path:
            return []
        return {"status":"COMPLETED", "completedGenerations":2,
                "studyMetrics":{"validation":[{"generation":1,"meanReward":0.5}]}}
if lab is not None and not RUN_ID.strip():
    raise ValueError("Điền ID thí nghiệm cần đọc.")
run = lab.run(RUN_ID.strip()) if lab is not None else Run(Sample(), "example")
print("MINH HỌA" if lab is None else "Lần thật", run.url)
print(run.status(), run.experiment().get("completedGenerations", 0))""",
        "Run Run.experiment",
    )
    b.step(
        "Chọn cách đợi phù hợp",
        """`status` cho biết trạng thái tại thời điểm gọi. `watch` cập nhật hình trong notebook.
`wait` chờ COMPLETED, FAILED hoặc CANCELLED. Tạm dừng chưa phải kết thúc, nên `wait` còn có thể chờ.
Khi QUEUED hãy xem điều kiện chờ ở Thí nghiệm. Khi PAUSED, người có quyền tiếp tục trên web.
Ngắt một ô theo dõi không hủy công việc trên lab.""",
        """MODE = "read"
if MODE == "watch" and lab is not None:
    run.watch(every=5)
elif MODE == "wait" and lab is not None:
    print(run.wait(every=15))
elif lab is None:
    assert run.wait() == "COMPLETED"
timeline = run.timeline()
print("Công việc còn lưu", len(timeline["jobs"]))
print("Lịch sử rút gọn", timeline.get("history", {}).get("partial"))""",
        "Run.wait Run.timeline",
    )
    b.step(
        "Kiểm tra mức đầy đủ",
        """`results()` tổng hợp thế hệ đã hoàn tất, validation và số job thành công theo worker ID.
Các lần thử hỏng không phải là câu trả lời sai. Không thể suy ra điểm 0 từ lỗi hạ tầng.
`partialTimeline` có thể đúng ngay cả khi còn mọi điểm thế hệ. Xem ledger trên coordinator khi cần đầy đủ.""",
        """summary = run.results()
if lab is None:
    summary["status"] = "MINH HỌA"
print("Điểm validation", summary["validation"])
print("Số việc thành công", summary["completedPerDevice"])
if summary["partialTimeline"]:
    print("Chỉ đếm được phần công việc còn hiển thị.")
if lab is None:
    assert sum(summary["completedPerDevice"].values()) == 3""",
    )
    graph(b)
    b.step(
        "Xuất báo cáo nhỏ",
        """Bật `GHI_BAO_CAO` khi muốn lưu. CSV giữ chỉ số gốc từ 0 để đối chiếu SDK. JSON đi cùng ghi cả
nguồn và mức đầy đủ của lịch sử. Không xuất dữ liệu đăng nhập. Dùng tệp mới vì chạy lại một ô có thể
làm mất kết quả cũ.""",
        """import csv
GHI_BAO_CAO = False
if GHI_BAO_CAO:
    dest = work / "report"
    dest.mkdir()
    with (dest / "scores.csv").open("x", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["generation", "rewardMean", "rewardBest"])
        writer.writeheader()
        writer.writerows(summary["generations"])
    with (dest / "summary.json").open("x", encoding="utf-8") as f:
        json.dump({"id":run.id,"illustration":lab is None,**summary}, f, ensure_ascii=False, indent=2)
    print(dest)""",
    )
    b.step(
        "Hủy có xác nhận riêng",
        """Chỉ thực hiện khi bạn có quyền và quyết định dừng hẳn. Trước khi hủy, đối chiếu ID trên web.
Yêu cầu hủy có thể chuyển qua CANCELLING trong khi worker thu hồi việc. Hãy đọc lại trạng thái sau đó.
Ô này yêu cầu bật công tắc và gõ lại chính xác ID thật.""",
        """HUY = False
if HUY:
    if lab is None or run.id != RUN_ID.strip() or not run.id:
        raise ValueError("Chỉ thao tác trên ID đã chọn của lab thật.")
    if run.status() not in {"RUNNING", "QUEUED", "PAUSED"}:
        raise ValueError("Kiểm tra lại trạng thái trên web.")
    print("Sắp yêu cầu hủy", run.url)
    if input("Gõ lại ID để hủy hẳn: ").strip() == run.id:
        run.cancel()
        print("Trạng thái mới nhất", run.status())
    else:
        print("Giữ nguyên lần chạy.")""",
        "Run.cancel",
    )
    b.end(
        "Trong mẫu, A xong hai việc và B xong một. Có bốn dòng vì một lượt của B hỏng. Không dùng tổng ba việc này để báo tốc độ toàn bộ lần chạy.",
        "Nếu gặp 404, kiểm tra ID và workspace. Nếu biểu đồ chưa có điểm, đợi thế hệ đầu xong. Nếu đã có tệp report, đổi thư mục hoặc giữ báo cáo cũ.",
        "Tắt riêng cờ partial trong mẫu, giữ số thế hệ hoàn tất bằng 3 và chỉ có hai thế hệ đã lưu. Kiểm tra SDK còn phát hiện thiếu lịch sử không.",
    )
    return b


def comparison():
    b = Lesson(
        10,
        "nhieu-gpu",
        "So sánh một GPU với nhiều GPU",
        "Câu hỏi nghiên cứu là thêm một worker giúp giảm bao nhiêu thời gian cho cùng khối lượng. Tách thời gian chờ hàng đợi, tổng thời gian chạy và độ chênh lệch điểm.",
    )
    connect(b)
    b.step(
        "Đo tốc độ trên hai ảnh chụp",
        """Biết tổng job vẫn chưa đủ để tính tốc độ. Cần cùng số thế hệ hoàn tất, số biến thể, lô, giới hạn sinh,
tập dữ liệu, hàm chấm, phiên bản mô hình và bộ giải mã. Dùng giây từ startedMs đến completedMs để loại thời gian xếp hàng.
Khi so sánh, giữ coordinator cố định. Thời gian này vẫn gồm khởi động, audit và lưu điểm.""",
        """def duration(timeline):
    exp = timeline["experiment"]
    start, end = exp.get("startedMs"), exp.get("completedMs")
    if exp.get("status") != "COMPLETED" or start is None or end is None or end <= start:
        raise ValueError("Cần lần chạy hoàn thành với mốc thời gian hợp lệ.")
    return (end-start)/1000

def compare(first, many, count):
    a, b = duration(first), duration(many)
    speedup = a/b
    print("Giây", a, b, "· tăng tốc", round(speedup, 3), "· tăng tốc / số worker", round(speedup/count,3))
    return speedup

def sample(seconds):
    return {"experiment":{"status":"COMPLETED","startedMs":2000,"completedMs":2000+seconds*1000}}
print("MINH HỌA")
assert compare(sample(90), sample(60), 2) == 1.5""",
    )
    b.step(
        "Dùng hai ID hoặc chuẩn bị cặp mới",
        """Dùng ID cũ khi có. Nếu muốn chạy mới, chọn hai cấu hình chỉ khác danh sách worker. Cho cả hai dùng cùng
`candidate_seed_namespace`. Với thiết bị khác nhau, kể cả cùng seed, vLLM có thể sinh văn bản khác nhau.
Nên lặp nhiều lượt, đảo thứ tự A và B, báo trung vị. Ghi cả loại GPU, phần mềm và số lượt chấm chéo.""",
        """ID_A, ID_B = "", ""
MAY_A, MAY_B = [], []
COORDINATOR = ""
pair = []
if ID_A or ID_B:
    if not lab or not ID_A or not ID_B or ID_A == ID_B:
        raise ValueError("Kết nối và điền hai ID khác nhau.")
    pair = [lab.run(i) for i in (ID_A, ID_B)]
    for run in pair:
        exp = run.experiment()
        print(run.id, exp.get("name"), exp.get("status"), exp.get("auditSummary"))""",
    )
    toy(b)
    model_cell(b)
    b.step(
        "Gửi từng cấu hình",
        """`Lab.submit(trainer, ...)` là đường tương đương `trainer.submit(lab, ...)`. Tự động kiểm định khi cần.
Bật từng lượt bằng `GUI_LUOT = "A"` hoặc `"B"`. Đợi A hoàn thành trước khi gửi B. Giữ máy đầu tiên trong B
và thêm máy vào cuối. Nhập lại hai ID ở ô trên để phân tích. Không thay đổi cấu hình giữa hai ô gửi.""",
        """args = ESConfig(model=model, dataset=data, population=8, generations=3, batch_size=8,
                max_new_tokens=32, candidate_seed_namespace="scaling-01",
                batch_seed=11, split_seed=42, audit_rate=0.05)
trainer = ESTrainer(args, scorer=scorer)
print("Cấu hình chung", trainer.lab_spec()["candidateSeedNamespace"])
GUI_LUOT = ""
if GUI_LUOT:
    if not lab or not model.manifest or not COORDINATOR or GUI_LUOT not in ("A","B"):
        raise ValueError("Kiểm tra lab, mô hình, coordinator và tên lượt.")
    if len(MAY_A) != 1 or MAY_B[:1] != MAY_A or not 2 <= len(MAY_B) <= 10 or len(set(MAY_B)) != len(MAY_B):
        raise ValueError("Chọn A gồm 1 máy và B gồm máy A cùng các worker khác nhau.")
    members = MAY_A if GUI_LUOT == "A" else MAY_B
    submitted = lab.submit(trainer, COORDINATOR, members, name="Scaling " + GUI_LUOT,
                           directory=work / GUI_LUOT)
    print(submitted.id, submitted.url)""",
        "Lab.submit",
    )
    b.step(
        "Phân biệt audit dự kiến và đã hoàn tất",
        """`audit_rate=0.05` là xác suất chọn kiểm tra. Số đã chọn có thể bằng 0 trong lần nhỏ. Với vLLM,
cần worker khác cùng lớp tương thích để chấm chéo. Thiếu máy phù hợp hoặc hết thời gian có thể khiến số hoàn tất
nhỏ hơn số đã chọn. Đừng đọc giá trị chưa biết như 0. Đối chiếu thêm mục Chi tiết trên web.""",
        """def audit(exp):
    data = exp.get("auditSummary") or {}
    picked, done = data.get("selected"), data.get("completed")
    print("Được chọn", picked, "· đã xong", done,
          "· phần đã kiểm", done/picked if picked and done is not None else "chưa tính được")
audit({"auditSummary":{"selected":2,"completed":1}})
for run in pair:
    audit(run.experiment())
    report = run.results()
    print(run.id, "lịch sử thiếu", report["partialTimeline"], report["completedPerDevice"])
    print("Điểm", [g["rewardMean"] for g in report["generations"]])""",
    )
    b.step(
        "Chốt điều kiện so sánh",
        """Mở hai cấu hình trên web, xác nhận các yếu tố cố định và điền số worker thực tế của lần B.
Một máy điều phối riêng không được tính là worker. Tốc độ chia số worker chỉ là chỉ số tham khảo khi các GPU khác loại.
Nếu quá trình bị tạm dừng, khoảng thời gian tổng sẽ gồm cả lúc dừng.""",
        """DA_DOI_CHIEU = False
SO_WORKER_B = 2
if pair and DA_DOI_CHIEU:
    timelines = [run.timeline() for run in pair]
    shape = [(t["experiment"]["maxGenerations"], t["experiment"]["candidatesPerGeneration"]) for t in timelines]
    if shape[0] != shape[1] or not 2 <= SO_WORKER_B <= 10:
        raise ValueError("Sai quy mô hoặc số worker.")
    factor = compare(*timelines, SO_WORKER_B)""",
    )
    b.end(
        "Từ 90 xuống 60 giây là nhanh gấp 1,5 lần, tiết kiệm một phần ba thời gian. Hiệu quả theo số worker là 0,75. Không suy diễn rằng cả hai GPU đều bận 75%.",
        "Một máy chậm có thể kéo dài cuối thế hệ. Xem từng thế hệ, số việc, audit và thời gian lưu điểm. Nếu lịch sử bị rút gọn, không tính tỷ lệ đóng góp toàn lần từ phần còn lại.",
        "Thử thay riêng số giây của B thành 100. Tính khi nào chi phí bổ sung lớn hơn lợi ích. So sánh với trung vị của ba cặp cùng điều kiện.",
    )
    return b


def recovery():
    b = Lesson(
        11,
        "checkpoint",
        "Chọn checkpoint và kiểm tra trên tập test",
        """Có ba việc khác nhau. Mở lại bằng ID để đọc kết quả. Dùng nút tiếp tục trên web cho cùng một lần tạm dừng.
Muốn đổi tham số và bắt đầu một lần mới từ trọng số cũ, chọn checkpoint đã xác minh. Việc tải mô hình về laptop
là thao tác riêng cần mạng riêng.""",
    )
    connect(b)
    b.step(
        "Liệt kê điểm lưu",
        """Dữ liệu giả có hai điểm READY và một điểm đang chờ. Hãy đối chiếu ba thông tin trước khi chọn:
thí nghiệm nguồn, thế hệ và trạng thái xác minh. Ô này chỉ đọc siêu dữ liệu. Không cần đưa trọng số qua Cloudflare.""",
        """from heteroes.sdk_lab import Run
SOURCE_ID = ""
class Points:
    def request(self, method, path):
        assert method == "GET" and path.endswith("/recovery-points")
        return [{"pointId": c*32, "status": s, "generation": g}
                for c,s,g in [("a","READY",1),("b","READY",2),("c","PENDING",3)]]
if lab is not None and not SOURCE_ID:
    raise ValueError("Điền ID thí nghiệm nguồn.")
source = lab.run(SOURCE_ID) if lab is not None else Run(Points(), "minh-hoa")
points = source.checkpoints()
print("MINH HỌA" if lab is None else "Lab")
for p in points:
    print(p["generation"], p["status"], p["pointId"])""",
        "Run.checkpoints",
    )
    b.step(
        "Chọn bằng validation rồi kiểm tra READY",
        """Ưu tiên điểm validation trên tập cố định. Nếu hai điểm bằng nhau, đặt trước quy tắc chọn điểm sớm hơn.
Chỉ chọn trong các điểm lưu thực sự còn sẵn. Đọc đối chiếu số thế hệ trong validation và checkpoint vì có thể
khác quy ước đếm. Nhập `POINT_ID` từ danh sách khi đã xác nhận. Nếu để trống khi đọc lab, SDK chọn điểm
READY mới nhất và có thể yêu cầu đợi nếu điểm cuối vẫn đang xác minh.""",
        """POINT_ID = ""
if lab is None:
    validation_by_point = {"a"*32:0.75, "b"*32:0.5}
    ready = [p for p in points if p["status"]=="READY" and p["pointId"] in validation_by_point]
    POINT_ID = max(ready, key=lambda p:(validation_by_point[p["pointId"]], -p["generation"]))["pointId"]
    try:
        source.checkpoint("c"*32)
    except ValueError as exc:
        print("Điểm chưa xác minh", exc)
reference = source.checkpoint(POINT_ID or None)
print("Tham chiếu đã chọn", reference)
if lab is None:
    assert reference["pointId"] == "a"*32""",
        "Run.checkpoint",
    )
    toy(b)
    model_cell(b)
    b.step(
        "Tạo một thí nghiệm mới trên lab",
        """Dùng đúng workspace, mô hình gốc và vùng trọng số của nguồn. Ví dụ chọn full. Nếu nguồn dùng subset,
chép chính xác biểu thức từ cấu hình nguồn. Luồng này chưa hỗ trợ nối LoRA. Lần mới bắt đầu lại số thế hệ,
lịch và momentum. Tham chiếu chỉ có runId và pointId. Coordinator đọc trọng số qua mạng riêng.
Laptop trên đường công khai vẫn có thể yêu cầu chạy tiếp.""",
        """args = ESConfig(model=model, dataset=data, population=8, generations=3, batch_size=8,
                weight_space={"kind":"full"}, alpha=0.00025, max_new_tokens=32, continue_from=reference)
trainer = ESTrainer(args, scorer=scorer)
assert trainer.lab_spec()["continueFrom"] == reference
GUI_TIEP = False
COORDINATOR, WORKERS = "", []
if GUI_TIEP:
    if not lab or not model.manifest or source.id != SOURCE_ID or not COORDINATOR or not WORKERS:
        raise ValueError("Kiểm tra nguồn, mô hình và các máy trước khi gửi.")
    child = trainer.submit(lab, COORDINATOR, WORKERS, name="Nối từ điểm đã chọn",
                           directory=work / "child")
    print(child.id, child.url)
else:
    print("Đã kiểm tra tham chiếu. Chưa tạo lần chạy mới.")""",
    )
    b.step(
        "Xuất về máy có đường riêng",
        """Chỉ bật khi có LAN hoặc Tailscale tới kho của lab, đủ chỗ cho bộ đệm và mô hình, có PyTorch,
Transformers và safetensors. Cần đúng thư mục gốc đã ghim. Nếu laptop không truy cập được, thực hiện trên máy
có đường riêng rồi sao chép thư mục đã xuất. Không chia sẻ URL tạm cấp để tải. Thư mục đầu ra phải chưa tồn tại.""",
        """XUAT = False
if XUAT:
    if lab is None or not model.manifest or source.id != SOURCE_ID:
        raise ValueError("Chọn lần thật và tải đúng mô hình gốc trước.")
    target = work / "export"
    if target.exists():
        raise FileExistsError(target)
    exported = source.derive_model(model.path, target, point=reference["pointId"], cache=work/"cache")
    lineage = json.loads((Path(exported)/"heteroes-lineage.json").read_text())
    print("Trọng số đã kiểm", lineage["weightsSha256"])
else:
    print("Không tải trọng số.")""",
        "Run.derive_model",
    )
    b.step(
        "Đánh giá cặp trên cùng tập test",
        """Chỉ mở test sau khi đã chốt checkpoint. Dùng cùng câu hỏi, cách sinh và luật chấm cho hai bên.
Mẫu bên dưới nhận đầu ra đã ghép theo đúng thứ tự câu hỏi. Với dữ liệu riêng, thay cả ba danh sách bằng
dữ liệu tương ứng từ cùng bộ test. Bài 16 sinh và chấm đầu ra thật từ ledger cục bộ. `Run.results()` không
tự đánh giá test cho bạn.""",
        """from heteroes.v3.scoring import score
test_rows = data.rows("test")
rule = {"kind":"declarative", "name":"last-integer", "config":{}, "version":1, "codeSha256":None}
before = ["20", "23", "24", "0"]
after = ["24", "25", "26", "0"]
a = score(rule, before, test_rows)[1]
b = score(rule, after, test_rows)[1]
diff = [y-x for x,y in zip(a,b,strict=True)]
print("MINH HỌA · đúng mới", diff.count(1), "· mất đúng", diff.count(-1))
print("Chênh lệch điểm phần trăm", 100*sum(diff)/len(diff))""",
    )
    b.end(
        "Chọn điểm a theo validation cao hơn. Bốn câu chỉ minh họa phép tính cặp. Đừng chọn lại điểm lưu sau khi đã nhìn test.",
        "Nếu không có READY hãy đợi xác minh và kiểm tra lịch sao lưu. Nếu lỗi tệp gốc, đối chiếu manifest và revision, không dùng thư mục đã qua tinh chỉnh khác. Không truyền tham chiếu lab vào train cục bộ.",
        "Đổi điểm validation của b thành 0,75, kiểm tra quy tắc hòa. Sửa ví dụ thành một câu đúng mới và một câu mất đúng. Vì sao chênh lệch 0 vẫn cần xem từng cặp?",
    )
    return b
