from .common import Lesson, model_cell, toy


def scoring():
    b = Lesson(
        5,
        "bo-cham",
        "Chọn đúng bộ chấm cho câu trả lời",
        """Đừng để một lỗi định dạng khiến cả thí nghiệm báo điểm thấp. Ta thử tám luật ở vị trí coordinator,
mỗi luật với ba câu trả lời cho cùng một đáp án. Cột đầu đúng, cột giữa sai nội dung,
cột cuối thiếu định dạng hoặc không thể trích xuất. Không phải chạy mô hình.""",
    )
    b.step(
        "Tạo bàn thử",
        """`ESTrainer(..., scorer=...)` nhận tên và cấu hình. Để chấm ngay, ta gọi thêm hai hàm ở
`heteroes.v3.scoring` với mô tả đầy đủ. `codeSha256=None` vì luật đã có trong SDK.
Kết quả là điểm trung bình của một biến thể và danh sách điểm từng dòng. Bản thử lặp một dòng ba lần
để so câu trả lời, không dùng ba dòng trùng nhau này làm tập train.""",
        """from heteroes.v3.scoring import score, validate_spec
scores = {}
def check(name, row, texts, **options):
    spec = dict(kind="declarative", name=name, version=1, config=options, codeSha256=None)
    validate_spec(spec)
    mean, parts = score(spec, texts, [row]*len(texts))
    scores[name] = parts
    print(f"{name:25} {parts}  trung bình {mean:.3f}")
    assert parts[0] == 1 and parts[1] < 1 and parts[2] == 0

print("Sẵn sàng thử ba trường hợp cho mỗi luật.")""",
    )
    b.step(
        "Số nguyên và số thập phân",
        """`last-integer` lấy số nguyên cuối cùng, kể cả số dùng để đánh số bước.
`answer-line-integer` ưu tiên số nguyên sau `Answer:`. `answer-line-last-number` hỗ trợ dấu thập phân,
trả về chuỗi số chuẩn hóa. Cả hai luật Answer có thể lấy số cuối nếu thiếu nhãn. Với thập phân,
tránh dùng `last-integer` vì 3.5 sẽ bị đọc thành 5.""",
        """check("last-integer", {"answer": 12}, ["3 × 4 = 12", "12 bước 2", "?"])
check("answer-line-integer", {"answer": 12}, ["Answer: 12 (bước 2)", "Answer: 2", "?"])
check("answer-line-last-number", {"answer": "3.5"}, ["Answer: 3.50", "3.05", "?"])""",
    )
    b.step(
        "Chuỗi, biểu thức chính quy và trắc nghiệm",
        """Chọn `exact-string` khi cần đúng toàn bộ chuỗi. `strip` bỏ khoảng trắng đầu cuối,
`casefold` chuẩn hóa hoa thường. `regex` lấy kết quả khớp cuối cùng, ưu tiên nhóm bắt đầu tiên.
`choice-letter` lấy chữ A–E viết hoa độc lập cuối cùng. Đáp án kiểu “B vì C sai” sẽ bị hiểu thành C.""",
        r"""check("exact-string", {"label": "đúng"}, [" ĐÚNG ", "sai", ""],
      answerField="label", strip=True, casefold=True)
check("regex", {"label": "42"}, ["Mã=42", "Mã=41", "42"], pattern=r"Mã=(\d+)", answerField="label")
check("choice-letter", {"label": "B"}, ["Chọn B", "B vì C sai", "b"], answerField="label")""",
    )
    b.step(
        "Định dạng có thưởng một phần",
        r"""`boxed-number` đọc số trong `\boxed{...}` cuối cùng. Đáp án số sai nhưng đúng khuôn có thể
nhận `formatReward`. `countdown` đòi dùng đủ mỗi số đúng số lần đã cho, với phép cộng, trừ, nhân hoặc chia.
Một biểu thức sai trong thẻ được 0,1. Không có thẻ được 0. Đừng diễn giải điểm trung bình của hai luật
này là tỷ lệ trả lời đúng khi có thưởng một phần.""",
        r"""check("boxed-number", {"gold": "2.5"}, [r"\boxed{2.50}", r"\boxed{9}", "2.5"],
      answerField="gold", formatReward=0.2)
check("countdown", {"nums":"2,3,4", "goal":14},
      ["<answer>2+3*4</answer>", "<answer>14</answer>", "2+3*4"],
      numbersField="nums", targetField="goal")
assert len(scores) == 8
for name, values in scores.items():
    print(name, "· tỷ lệ đúng", sum(x == 1 for x in values)/len(values))""",
    )
    b.step(
        "Đưa một luật vào trainer",
        """Ví dụ cấu hình gọn cho trắc nghiệm với tên cột `label`. Kiểm tra `config()` trước khi gửi.
Nếu cần một luật chấm có điều kiện phức tạp hơn, xem bài 06.""",
        """args = ESConfig(model_path="example/model", model_id="demo/model", train_dataset="questions.jsonl")
trainer = ESTrainer(args, scorer={"name":"choice-letter", "config":{"answerField":"label"}})
print(trainer.config()["scorer"])""",
        "ESTrainer.config",
    )
    b.end(
        "Nếu cột sai vẫn nhận 1, xem lại kiểu của nhãn và quy tắc trích xuất. Nếu ba cột giống nhau, dừng trước khi gửi. Nên lưu thêm những câu trả lời thật để kiểm thử hồi quy bộ chấm.",
        "Nếu báo sai khóa config, chỉ truyền các trường của luật đã chọn. Khi câu trả lời dài bị cắt trước nhãn cuối, thử tăng max_new_tokens riêng hoặc rút gọn yêu cầu.",
        "Tạo đáp án đúng nhưng bị bộ chấm từ chối và đáp án sai vẫn được chấp nhận. Sửa câu lệnh gửi mô hình hoặc thay luật rồi thử lại. Giữ nguyên bộ thử để đo tác động.",
    )
    return b


def functions():
    b = Lesson(
        6,
        "ham-python",
        "Tự viết hàm chấm, chọn câu và tính hệ số",
        "Thay ba quyết định độc lập trong ES. Một hàm trả điểm mỗi câu, một hàm chọn hàng dữ liệu, hàm còn lại biến các điểm của quần thể thành hướng cập nhật. Thử riêng từng hàm trước khi ghép.",
    )
    toy(b)
    model_cell(b)
    b.step(
        "Đặt tên và phiên bản cho hàm chấm",
        """`@reward` đặt định danh `tên@phiên_bản`. Dùng hàm cấp cao nhất trong ô Python, đặt import bên trong
và tránh biến toàn cục. Coordinator chỉ nhận nguồn hàm đã cố định. Một lỗi thực thi hoặc số không hữu hạn
làm hỏng bước chấm. Câu trả lời sai định dạng là kết quả hợp lệ và có thể nhận 0.""",
        r"""from heteroes.sdk import self_contained
@reward("integer-only@1")
def integer_only(completions, rows):
    import re
    return [float(bool(re.fullmatch(r"-?[0-9]{1,12}", text.strip())) and
                  int(text) == row["answer"]) for text, row in zip(completions, rows)]

values = integer_only(["4", "đáp án 5", "6"], rows[:3])
assert values == [1, 0, 1]
print(values)
print(self_contained(integer_only, "reward"))""",
        "reward self_contained",
    )
    b.step(
        "Chọn lô theo chương trình học",
        """Sắp các câu dễ trước. `train_rows` là số lượng dòng, không phải danh sách.
Hàm trả đúng `size` chỉ số trong đoạn từ 0 đến `train_rows - 1`. Dùng cửa sổ tuần tự, quay về đầu khi hết dữ liệu.
Hàm này cố ý không dùng seed. Nếu cần ngẫu nhiên hãy khởi tạo bộ sinh riêng từ seed và thế hệ.""",
        """def windows(generation, size, train_rows, seed):
    start = generation * size
    return [(start + i) % train_rows for i in range(size)]

for generation in range(4):
    ids = windows(generation, 5, 16, 11)
    assert len(ids) == 5 and all(0 <= i < 16 for i in ids)
    print(generation, ids)""",
    )
    b.step(
        "Từ điểm thành hệ số",
        """Mỗi biến thể trả một điểm trung bình. Trừ trung bình toàn nhóm rồi chia cho biên độ lớn nhất để hạn chế
độ lớn của bước. Điểm bằng nhau thì mọi hệ số bằng 0. So với xếp hạng, luật này giữ thông tin về khoảng cách
giữa hai điểm và dễ bị ảnh hưởng nếu có một điểm rất xa nhóm còn lại.""",
        """def scaled(rewards):
    center = sum(rewards) / len(rewards)
    diffs = [r - center for r in rewards]
    scale = max(map(abs, diffs)) or 1.0
    return [x / scale for x in diffs]

assert scaled([0.2, 0.2]) == [0, 0]
weights = scaled([0, 0.25, 0.75, 1])
assert abs(sum(weights)) < 1e-8
print(weights)""",
    )
    b.step(
        "Đóng gói ba hàm",
        """Cho các tệp nguồn vào thư mục riêng. Đổi nội dung một hàm cũng có thể đổi định danh của thí nghiệm.
`to_config` chuyển riêng tham số và scorer thành cấu hình. `trainer.config()` ghép thêm hai hàm tùy chỉnh.
Dùng `lab_spec()` để kiểm tra định dạng lab, sau đó có thể sử dụng quy trình gửi của bài 01 với mô hình thật.
Chỉ dùng code đã đọc và được phép chạy trên coordinator.""",
        """args = ESConfig(model=model, dataset=data, population=8, generations=3, batch_size=5)
trainer = ESTrainer(args, reward_func=integer_only, sampler_func=windows, coefficient_func=scaled,
                    code_dir=work / "frozen")
original = args.to_config(trainer.scorer)
config = trainer.config()
print("Trước", original["coefficientRule"], original["data"]["sampler"])
print("Sau", config["coefficientRule"]["function"], config["data"]["sampler"]["function"])
print("Bộ chấm đã ghim", trainer.lab_spec()["scorer"]["name"])""",
        "ESConfig.to_config",
    )
    b.step(
        "Tìm biến vô tình lấy từ notebook",
        """Cố tình viết một hàm phụ thuộc biến ngoài để xem lỗi. Đưa hằng số vào trong hàm hoặc vào từng dòng
nếu nó thay đổi theo câu. Nếu định nghĩa trong tệp .py, giữ cả tệp nhỏ và không chứa bí mật.""",
        """threshold = 3
def broken(texts, rows):
    return [float(len(t) > threshold) for t in texts]

try:
    self_contained(broken, "reward")
except ValueError as exc:
    print("Lỗi dự kiến", exc)
    assert "threshold" in str(exc)""",
    )
    b.end(
        "Câu “đáp án 5” biểu đạt đúng ý nhưng luật chỉ nhận con số. Cửa sổ thứ tư quay từ 15 về 0. Hệ số âm đẩy cập nhật ra xa hướng nhiễu của ứng viên dưới trung bình.",
        "Lambda hoặc hàm lồng nhau không đóng gói được. Không truyền cả scorer và reward_func. sampler trả sai số phần tử sẽ làm lần chạy dừng.",
        "Tạo integer-only@2 cho phép một dấu chấm cuối câu. So kết quả trên cùng bộ ba. Sau đó giữ nguyên reward để thử riêng sampler ngẫu nhiên có seed.",
    )
    return b


def parameters():
    b = Lesson(
        7,
        "tham-so",
        "Thiết kế thí nghiệm có thể lặp lại",
        "Phân biệt ba nguồn ngẫu nhiên, thử cặp nhiễu đối xứng và đo tác động của một thay đổi. Một cấu hình được chấp nhận chưa nói lên chất lượng học.",
    )
    toy(b)
    model_cell(b)
    b.step(
        "Khóa các nguồn ngẫu nhiên",
        """`split_seed` điều khiển cách chia một tệp chung. Với ba tập có sẵn, thành viên từng tập đã cố định.
`batch_seed` chọn lô trong train. `candidate_seed_namespace` cho các lần có ID khác nhau cùng dãy seed ứng viên
khi trùng chỉ số thế hệ và ứng viên. Đặt cùng namespace khi so một và nhiều worker. Không hứa rằng văn bản
sinh ra giống nhau nếu GPU hoặc phiên bản bộ giải mã khác nhau.""",
        """from heteroes.v3.data import build, batch
pool = build(rows, split_seed=42)
for sampler in ["sha256-python-random-sample-v1", "epoch-shuffle@1"]:
    selected = batch(pool, generation=0, size=4, seed=11, sampler=sampler)
    assert selected == batch(pool, generation=0, size=4, seed=11, sampler=sampler)
    print(sampler, str(selected)[:140])
baseline = ESConfig(model=model, dataset=data, population=8, generations=3, batch_size=8,
                    batch_seed=11, split_seed=42, candidate_seed_namespace="comparison-01",
                    sampler="epoch-shuffle@1", noise_engine="cpu", audit_rate=0.05)
print("Câu mỗi thế hệ", baseline.batch_size)""",
    )
    b.step(
        "Đổi đúng một yếu tố",
        """Mỗi ứng viên đánh giá trọng số gốc cộng nhiễu nhân `sigma`. `antithetic=True` ghép +ε và −ε theo cùng seed,
nên cần số ứng viên chẵn. `zscore@1` chuẩn hóa độ lệch điểm, `centered-rank@1` lấy thứ hạng chuẩn hóa
trừ 0,5 và cho điểm hòa cùng hạng. Hai luật có thể cho độ lớn bước khác nhau với cùng alpha.""",
        """from dataclasses import fields
variants = {
    "đối xứng": replace(baseline, antithetic=True),
    "thứ hạng": replace(baseline, coefficient_rule="centered-rank@1"),
    "lấy mẫu": replace(baseline, sampler="sha256-python-random-sample-v1"),
    "kiểm tra chéo": replace(baseline, audit_rate=0.2),
}
for label, option in variants.items():
    changed = [f.name for f in fields(option) if getattr(baseline, f.name) != getattr(option, f.name)]
    assert len(changed) == 1
    print(label, changed, ESTrainer(option, scorer=scorer).lab_spec()["population"])""",
    )
    b.step(
        "So sánh hai lịch thay đổi",
        """Điều chỉnh độ rộng tìm kiếm bằng sigma và bước cập nhật bằng alpha. Lab hỗ trợ sigma không đổi hoặc
cosine. Alpha có thêm linear. Đặt minimum dương, không vượt giá trị đầu. Bảng tính dưới đây minh họa
hình dạng lịch, chỉ dùng để chọn tham số. Chọn lịch cosine giảm nhanh ở giữa khi muốn thay đổi êm ở hai đầu.""",
        """import math
schedule = replace(baseline, generations=5, alpha=0.001, alpha_schedule="linear", alpha_minimum=0.0002,
                   sigma=0.002, sigma_schedule="cosine", sigma_minimum=0.0005)
for g in range(schedule.generations):
    t = g / (schedule.generations - 1)
    alpha = schedule.alpha + (schedule.alpha_minimum - schedule.alpha) * t
    sigma = schedule.sigma_minimum + (schedule.sigma - schedule.sigma_minimum) * (1+math.cos(math.pi*t))/2
    print(g+1, f"α={alpha:.6f}  σ={sigma:.6f}")
print(ESTrainer(schedule, scorer=scorer).lab_spec()["sigma"])""",
    )
    b.step(
        "Giới hạn trí nhớ cập nhật",
        """Momentum của HeteroES dùng lại hướng cập nhật trong một cửa sổ hữu hạn. Hướng cách a thế hệ có trọng số
β mũ a. Cửa sổ bao gồm thế hệ hiện tại. Chọn 2–8, ví dụ 4. `beta` nằm giữa 0 và 1, phải biểu diễn
chính xác dưới dạng float32, nên thử 0.875. Tăng cửa sổ tăng công việc dựng lại nhiễu.""",
        """momentum = replace(baseline, momentum_beta=0.875, momentum_window=4)
print([momentum.momentum_beta**age for age in range(momentum.momentum_window)])
print(ESTrainer(momentum, scorer=scorer).lab_spec()["momentum"])""",
    )
    b.step(
        "Cố tình vượt giới hạn",
        """Đưa cấu hình sai vào `lab_spec` trước khi tìm máy. Population 2–256, generations 1–1.000, batch 1–1.024
và không vượt số dòng train, max_new_tokens 1–2.048. Kiểm tra độ dài lô với dữ liệu của bạn vì
bộ xác thực cấu hình không thay thế khâu đọc dữ liệu.""",
        """for bad in [replace(baseline, population=257), replace(baseline, population=7, antithetic=True),
            replace(baseline, max_new_tokens=2049), replace(baseline, momentum_beta=0.9)]:
    try:
        ESTrainer(bad, scorer=scorer).lab_spec()
    except ValueError as exc:
        print("Lỗi dự kiến", exc)
    else:
        raise AssertionError("Cần kiểm tra giới hạn đã thay đổi.")""",
    )
    b.end(
        "Chọn cấu hình bằng validation. Ghi tên mô hình, commit, hash dữ liệu, ba seed, luật chấm và danh sách thiết bị. Ghi cả số lần audit thực hiện được vì audit_rate chỉ là tỷ lệ chọn.",
        "Dễ nhầm epoch và thế hệ. Một epoch cần nhiều thế hệ và lô cuối có thể ngắn. Không đổi sampler cùng lúc với sigma khi muốn đo riêng sigma.",
        "Giữ cùng baseline, đổi riêng batch_seed. Xem thành viên của hai lô đầu. Với population 8, có bao nhiêu cặp ± khi bật đối xứng?",
    )
    return b


def engines():
    b = Lesson(
        8,
        "bo-giai-ma",
        "Ghép bộ giải mã với vùng trọng số",
        """Bạn muốn tiết kiệm bộ nhớ mà vẫn biết nhóm tham số nào thay đổi. Tạo cấu hình, kiểm tra tổ hợp hợp lệ và xem lỗi ngay trên laptop. Chưa nạp trọng số thật vào GPU.

| Bộ giải mã | Kiểu số khi gửi lab | Khi nên thử |
|---|---|---|
| `vllm_greedy_v1` | FP16 | Mặc định Linux/WSL2 có NVIDIA, tự gom câu, không LoRA |
| `hf_generate` | FP32 | Cần đường Hugging Face chuẩn, có thể chạy cục bộ trên CPU |
| `hf_compact` | FP32 | Thử gom các câu chưa kết thúc, đo lại tốc độ trên cùng lô |
| `strict_b22_v1` | FP16 | Ưu tiên tính lặp lại trên phần cứng và kiến trúc đã kiểm |
| `strict_int8_lora_v1` | Chỉ cục bộ | GPU tương thích, nền int8 cố định và adapter LoRA |""",
    )
    toy(b)
    model_cell(b)
    b.step(
        "Chat và văn bản thô",
        """Với chat, tokenizer chèn mẫu hội thoại và chỉ dẫn hệ thống. Với raw, chính dữ liệu phải chứa
mọi chỉ dẫn cần thiết. Không kết hợp raw với system_prompt. Khi đổi decoder, tạo lại ESConfig để chọn lại
kiểu số. `replace` giữ cả kiểu số đã được suy ra trước đó.""",
        """chat = ESConfig(model=model, dataset=data, system_prompt="Trả lời một số nguyên.", prompt_format="chat")
raw = replace(chat, prompt_format="raw", system_prompt=None)
for option in (chat, raw):
    print(option.prompt_format, option.eval_dtype, ESTrainer(option, scorer=scorer).lab_spec()["decoder"])""",
    )
    b.step(
        "Điều khiển chunk khi được hỗ trợ",
        """Lab sử dụng bộ sinh nhiễu CPU. HF FP32 cho phép 16, 32, 64. Strict B22 hỗ trợ 1, 2, 4, 8, 16, 32, 64.
`eval_chunks` phải chứa `eval_chunk`. Chọn theo bài 04. Với lô chỉ 16 câu, chunk lớn hơn không làm tăng
số câu. vLLM bỏ cả hai trường. Hãy so điểm trước khi so tốc độ vì bộ giải mã có thể làm đổi văn bản.""",
        """options = [
    ESConfig(model=model, dataset=data, batch_size=16, decoder="vllm_greedy_v1"),
    ESConfig(model=model, dataset=data, batch_size=16, decoder="hf_generate", eval_dtype="float32",
             eval_chunk=16, eval_chunks=[16]),
    ESConfig(model=model, dataset=data, batch_size=16, decoder="hf_compact", eval_chunk=16),
    ESConfig(model=model, dataset=data, batch_size=16, decoder="strict_b22_v1", eval_dtype="float16",
             eval_chunk=4, eval_chunks=[4,8,16]),
]
for config in options:
    preview = ESTrainer(config, scorer=scorer).lab_spec()
    print(config.decoder, config.eval_dtype, preview.get("evalChunks"), preview.get("evalChunk"))""",
    )
    b.step(
        "Toàn bộ, một phần hoặc LoRA",
        r"""Full thay đổi tham số trong toàn bộ lược đồ huấn luyện. Subset áp biểu thức chính quy lên tên tham số.
LoRA đóng băng nền và cập nhật hai ma trận nhỏ trên mô-đun đích. Rank 4 giảm số phần tử cần huấn luyện.
`alpha` trong LoRA là hệ số của adapter, khác với bước ES. Cần PEFT tương thích trên máy chạy.
Đây chỉ là kiểm tra định dạng. Kiểm tra mô hình thật có `q_proj` và `v_proj` trước khi chạy.""",
        r"""import re
spaces = [{"kind":"full"}, {"kind":"subset", "include":[r"layers\.0\."]},
          {"kind":"lora", "rank":4, "alpha":8, "targetModules":["q_proj","v_proj"]}]
names = ["model.layers.0.self_attn.q_proj.weight", "model.layers.1.self_attn.q_proj.weight"]
print("Minh họa subset", [n for n in names if re.search(spaces[1]["include"][0], n)])
for space in spaces:
    config = replace(options[1], weight_space=space)
    print(ESTrainer(config, scorer=scorer).lab_spec()["weightSpace"])""",
    )
    b.step(
        "Phân biệt chạy trực tiếp với lab",
        """`config()` mô tả lần chạy tại máy. `lab_spec()` kiểm tra thêm giới hạn của lab.
Cấu hình int8 LoRA ở đây chỉ để đọc. Để huấn luyện trên GPU riêng phải kiểm tra máy và thư viện trước.
Dùng `train` với dữ liệu và mô hình thực theo bài 16.""",
        """local = ESConfig(model=model, dataset=data, decoder="strict_int8_lora_v1", weight_space=spaces[2])
print(ESTrainer(local, scorer=scorer).config()["decoder"])
for bad in [local, replace(options[0], weight_space=spaces[2]), replace(raw, system_prompt="X"),
            replace(options[1], eval_chunks=[32])]:
    try:
        ESTrainer(bad, scorer=scorer).lab_spec()
    except ValueError as exc:
        print("Lỗi dự kiến", exc)
    else:
        raise AssertionError("Tổ hợp cần được kiểm tra lại.")""",
    )
    b.end(
        "Bộ giải mã, trọng số huấn luyện và cách gom câu giải quyết ba vấn đề khác nhau. Đặt cấu hình so sánh sao cho chỉ một yếu tố thay đổi và giữ nguyên dữ liệu.",
        "Nếu subset không có tham số, in tên tham số từ mô hình gốc rồi thử regex. Nếu HF nhận FP16 khi đổi từ vLLM, tạo ESConfig mới. Nếu bị từ chối LoRA, kiểm tra backend và PEFT.",
        "Thay riêng biểu thức subset để chỉ đụng q_proj ở tầng 0. Thử đổi eval_chunk của strict thành 3 và giải thích kết quả.",
    )
    return b
