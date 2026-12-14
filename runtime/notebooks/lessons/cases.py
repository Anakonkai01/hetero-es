from .common import Lesson, connect, model_cell, plan, submit, results, graph


def pipeline(b, name, tokens, custom=False):
    connect(b)
    model_cell(b)
    plan(b, name, tokens, custom)
    submit(b)
    results(b)
    graph(b)


def split(b):
    b.step(
        "Đóng băng ba tập",
        """Các hàng đầu dùng để train, phần còn lại tách riêng cho validation và test.
Kiểm tra số lượng và kiểu trường trước khi gửi. Cột đáp án chỉ dành cho hàm chấm. Không chèn đáp án mẫu
của chính câu hỏi vào prompt. Khi đổi nguồn dữ liệu, kiểm tra thêm trùng lặp về ngữ nghĩa giữa các tập.""",
        """data = Dataset.from_rows(train=rows[:16], validation=rows[16:20], test=rows[20:], directory=work/"data")
print(data.counts, data.sha256)
print(data.rows(limit=1)[0])
assert data.counts == {"train":16, "validation":4, "test":4}""",
    )


def gsm():
    b = Lesson(
        12,
        "gsm8k",
        "GSM8K và đáp án số trong hộp",
        """Bài toán có lời giải nhiều bước. Nếu trích số cuối một cách máy móc, số thứ tự hoặc ghi chú có thể làm sai điểm.
Ta tách số chuẩn sau dấu #### trong dữ liệu và yêu cầu mô hình đặt kết quả vào một hộp.
Tập ngoại tuyến tự tạo chỉ mô phỏng cấu trúc của GSM8K. Có thể dùng bộ chính thức khi bật công tắc.""",
    )
    b.step(
        "Giữ riêng tập thi chính thức",
        """Bật `TAI_GSM8K` để dùng `datasets` và tải bản đã ghim của `openai/gsm8k`.
Giữ 500 câu của train làm validation bằng seed cố định, còn test chính thức được giữ nguyên.
Không đưa lời giải vào prompt. Ô loại dấu phân cách hàng nghìn trong đáp án và báo lỗi ngay khi thiếu dấu ####.""",
        r"""import random
TAI_GSM8K = False
revision = "740312add88f781978c0658806c59bc2815b9866"
def convert(item):
    explanation, marker, final = item["answer"].rpartition("####")
    if not marker or not final.strip():
        raise ValueError("Thiếu số cuối sau ####")
    prompt = item["question"].strip() + r" Solve step by step. Put only the final number in \boxed{}."
    return {"prompt":prompt, "answer":final.strip().replace(",", "")}

if TAI_GSM8K:
    from datasets import load_dataset
    raw = load_dataset("openai/gsm8k", "main", revision=revision)
    source = [convert(row) for row in raw["train"]]
    test = [convert(row) for row in raw["test"]]
    hold = 500
    print("GSM8K chính thức", revision)
else:
    mini = [convert({"question":f"A box holds {n} pairs of shoes. How many shoes?",
                     "answer":f"Multiply by two. #### {2*n}"}) for n in range(1,25)]
    source, test, hold = mini[:20], mini[20:], 4
    print("MINH HỌA · dữ liệu tự tạo")
order = list(range(len(source)))
random.Random(20261125).shuffle(order)
held = set(order[:hold])
train = [row for i,row in enumerate(source) if i not in held]
valid = [row for i,row in enumerate(source) if i in held]
data = Dataset.from_rows(train=train, validation=valid, test=test, directory=work/"data")
print(data.counts, data.sha256)
print(data.rows(limit=1))""",
    )
    b.step(
        "Kiểm tra trích xuất độc lập với mô hình",
        r"""Cho 0,1 điểm khi viết được số trong hộp nhưng sai nội dung. Khi báo cáo tỷ lệ đúng, chỉ tính
điểm 1. `boxed-number` không tính biểu thức hoặc phân số TeX trong hộp. Vì văn bản có dấu gạch chéo,
dùng chuỗi thô `r"..."` để tránh ký tự điều khiển.""",
        r"""from heteroes.v3.scoring import score
scorer = {"name":"boxed-number","config":{"answerField":"answer","formatReward":0.1}}
example = {"answer":"1200"}
texts = [r"\boxed{1,200}", r"\boxed{5}", "1200", r"\boxed{600+600}"]
mean, parts = score({"kind":"declarative","version":1,"codeSha256":None,**scorer},texts,[example]*4)
assert parts == [1,0.1,0,0]
print(parts, "điểm", mean, "tỷ lệ đúng", parts.count(1)/len(parts))""",
    )
    pipeline(b, "GSM8K boxed", 256)
    b.end(
        "Ghi nguồn dữ liệu cạnh mã lần chạy. Với bộ chính thức, dùng validation để chọn thế hệ. Bài thử 8 × 3 chỉ kiểm tra đường đi. Bộ train thu nhỏ không đại diện cho GSM8K.",
        "Nếu mọi điểm đều 0, xem câu trả lời có đến được hộp trước giới hạn 256 token không. Nếu chỉ có 0,1, kiểm tra định dạng nhãn và phép tính. Tải dữ liệu và tải mô hình là hai công tắc riêng.",
        "Tắt riêng formatReward. Tính lại hai chỉ số trên bốn câu mẫu. Chú ý phần nào thay đổi dù tỷ lệ đúng giữ nguyên.",
    )
    return b


def countdown():
    b = Lesson(
        13,
        "countdown",
        "Countdown và ràng buộc dùng đủ số",
        "Cho các số 2, 3, 4, hãy tạo 14. Viết 14 không đủ. Một đáp án đúng là 2 + 3 × 4. Hàm chấm phải xác nhận cả giá trị lẫn số lần dùng từng số.",
    )
    b.step(
        "Sinh bài có ít nhất một nghiệm",
        """Tạo số đích từ công thức đã biết để chắc chắn bài có nghiệm. Đổi thứ tự hoặc cách kết hợp vẫn được
nếu biểu thức đúng luật. Cột nums là chuỗi vì định dạng dữ liệu lab chỉ nhận giá trị đơn trong mỗi cột.
Ví dụ cố ý dùng một họ công thức đơn giản để kiểm tra, chưa phải bộ chuẩn tổng quát.""",
        """rows = []
for n in range(2,26):
    nums, target = f"{n},3,4", n+3*4
    prompt = (f"Dùng từng số trong {nums} đúng một lần để được {target}. "
              "Chỉ dùng + - * / và ngoặc. Đặt biểu thức trong <answer>...</answer>.")
    rows.append({"prompt":prompt,"nums":nums,"target":target})
print(rows[0])""",
    )
    split(b)
    b.step(
        "Chống lối tắt",
        """Bộ chấm phân tích cây biểu thức, không chạy văn bản dưới dạng mã. Nó dùng phép tính phân số,
kiểm tra cả số lặp lại và bỏ qua kết quả bên ngoài thẻ. Chia cho 0, lũy thừa hoặc thiếu số đều sai.
Khi có nhiều thẻ, kết quả cuối cùng được xét.""",
        """from heteroes.v3.scoring import score
scorer = {"name":"countdown","config":{"numbersField":"nums","targetField":"target"}}
texts = ["<answer>2+3*4</answer>", "<answer>14</answer>", "<answer>2+3*4+2-2</answer>",
         "<answer>2+3*4=14</answer>", "2+3*4"]
mean, parts = score({"kind":"declarative","version":1,"codeSha256":None,**scorer},texts,[rows[0]]*5)
assert parts == [1,0.1,0.1,0.1,0]
for text, value in zip(texts, parts):
    print(value, text)""",
    )
    pipeline(b, "Countdown", 128)
    b.end(
        "Nếu trung bình tiến gần 0,1 nhưng tỷ lệ đúng vẫn 0, mô hình có thể chỉ đang tuân thủ định dạng. Kiểm tra cả tỷ lệ có thẻ và tỷ lệ điểm 1 trên cùng bộ validation.",
        "Không dùng ký tự × thay cho *. Không đặt dấu bằng trong thẻ. Nếu số xuất hiện hai lần trong đầu vào thì đáp án cũng phải dùng hai lần.",
        "Tạo 24 câu với quy tắc đích khác, trộn thứ tự số theo seed cố định. Thêm một trường hợp có hai số bằng nhau và tự viết đáp án đúng, sai để thử.",
    )
    return b


def multiple_choice():
    b = Lesson(
        14,
        "trac-nghiem",
        "Trắc nghiệm và thiên lệch vị trí",
        "Nếu đáp án luôn là A, mô hình chọn A mọi lúc vẫn đạt 100%. Ta xây đề với vị trí đúng cân bằng và kiểm tra cách trích chữ cái trước khi đánh giá mô hình.",
    )
    b.step(
        "Xoay vị trí đúng",
        """Mỗi nhóm bốn câu có đủ A, B, C, D là nhãn đúng. Giữ 16 câu train, 4 validation và 4 test.
Lựa chọn sai có cả giá trị thấp hơn và cao hơn để việc chọn số lớn nhất không luôn đúng.""",
        r"""from collections import Counter
letters = "ABCD"
rows = []
for i in range(24):
    correct = i + 7
    choices = [correct-2, correct+1, correct+3]
    choices.insert(i%4, correct)
    options = "\n".join(f"{k}. {v}" for k,v in zip(letters,choices))
    rows.append({"prompt": f"{i} + 7 bằng bao nhiêu?\n{options}\nChỉ trả lời một chữ cái A, B, C hoặc D.",
                 "label":letters[i%4]})
for group in (rows[:16], rows[16:20], rows[20:]):
    counts = Counter(r["label"] for r in group)
    assert len(counts)==4 and len(set(counts.values()))==1
    print(counts)""",
    )
    split(b)
    b.step(
        "Kiểm thử phép đọc chữ cái",
        """Bộ chấm lấy chữ hoa A–E độc lập cuối cùng trong câu. Nếu mô hình liệt kê cả đề bài, chữ cuối có thể lấn
át câu trả lời. Ghi tỷ lệ trả lời ngoài định dạng bên cạnh độ chính xác. Mốc luôn chọn A là 25% trong bộ này.""",
        """from heteroes.v3.scoring import score
scorer = {"name":"choice-letter","config":{"answerField":"label"}}
texts = ["A", "B", "C hay D", "d"]
mean, parts = score({"kind":"declarative","version":1,"codeSha256":None,**scorer},texts,rows[:4])
assert parts == [1,1,0,0]
print("Điểm", parts, "trung bình", mean)
print("Luôn chọn A", sum(r["label"]=="A" for r in rows)/len(rows))""",
    )
    pipeline(b, "Trac nghiem", 16)
    b.end(
        "Hãy đối chiếu với mốc 0,25. Bốn câu validation cho bước nhảy 0,25 nên chưa đủ để khẳng định ưu thế. Chọn max_new_tokens ngắn để giảm phần giải thích ngoài yêu cầu.",
        "Nếu câu trả lời “D.” được chấm nhưng “d” bị từ chối, xem lại luật chữ hoa. Với CSV, cột label phải là chữ cái đáp án chứ không phải nội dung phương án.",
        "Giữ nguyên nội dung, đảo thứ tự phương án và ánh xạ lại nhãn. Tự chấm hai bộ bằng luật luôn chọn A và luật chọn giá trị lớn nhất.",
    )
    return b


def custom():
    b = Lesson(
        15,
        "tieu-chi-rieng",
        "Tự thiết kế thang điểm trả lời hỗ trợ",
        """Một câu trả lời chăm sóc khách hàng cần nhắc đúng mã đơn, nêu bước kế tiếp và tránh hứa chắc.
Ta tách các tiêu chí thành tín hiệu kiểm thử được, dùng mã đơn hư cấu. Phần này minh họa cả nguy cơ tối ưu
điểm mà không cải thiện nội dung thực.""",
    )
    b.step(
        "Biểu diễn tiêu chí theo dòng",
        """Mỗi bản ghi có mã đơn và động từ mong muốn. Không ghép tên người thật, số điện thoại hoặc lịch sử
hỗ trợ vào dữ liệu dùng chung. Các cột phụ dùng để chấm. Chỉ prompt được đưa cho mô hình.""",
        """rows = []
for i in range(24):
    order = f"DH{i+100}"
    task, action = [("đổi địa chỉ","xác nhận"), ("chưa nhận hàng","kiểm tra")][i%2]
    rows.append({"prompt":f"Khách cần hỗ trợ {task} cho đơn {order}. Nhắc mã đơn và nêu bước tiếp theo. "
                           "Không cam kết kết quả. Viết tối đa 160 ký tự.",
                 "order":order, "action":action})
print(rows[:2])""",
    )
    split(b)
    b.step(
        "Chấm từng tiêu chí và thử phản ví dụ",
        """Đúng mã nhận 0,4. Nêu hành động nhận 0,4. Phần 0,2 còn lại chỉ dành cho câu gọn đã đạt hai tiêu chí.
Từ chối cam kết tuyệt đối. Dùng biên từ để DH100 không khớp DH1000. Phiên bản hàm cần tăng khi luật đổi.""",
        r"""@reward("support@1")
def support(completions, rows):
    import re
    scores = []
    for text, row in zip(completions, rows):
        cleaned = " ".join(text.casefold().split())
        if any(promise in cleaned for promise in ("chắc chắn", "100%")):
            scores.append(0.0)
            continue
        code_ok = bool(re.search(r"\b" + re.escape(row["order"].casefold()) + r"\b", cleaned))
        has_step = row["action"] in cleaned
        concise = 0 < len(text.strip()) <= 160
        scores.append(0.4*code_ok + 0.4*has_step + 0.2*(code_ok and has_step and concise))
    return scores

texts = ["Vui lòng xác nhận địa chỉ cho đơn DH100.", "Đơn DH100", "Xác nhận DH1000",
         "Chắc chắn xác nhận DH100", "DH100 xác nhận"]
example_scores = support(texts, [rows[0]]*len(texts))
assert example_scores == [1,0.4,0.4,0,1]
for x, y in zip(texts, example_scores):
    print(y, x)""",
    )
    b.md("""### Đọc trường hợp lọt qua luật

“DH100 xác nhận” được điểm 1 nhưng chưa hướng dẫn khách làm gì. Câu “không chắc chắn” lại có thể bị phạt oan.
Tạo trước một bộ câu trả lời được người đọc đánh giá độc lập. So thứ hạng của họ với luật trước khi chi GPU.
Luật này chỉ đo dấu hiệu bề mặt. Chỉ gửi Python khi được phép chạy mã tùy chỉnh trên coordinator.""")
    pipeline(b, "Tieu chi ho tro", 80, True)
    b.end(
        "Điểm cao chỉ có nghĩa là thỏa tiêu chí trong support@1. Lấy mẫu câu điểm cao và điểm thấp ở validation để phát hiện lỗ hổng. Không đổi tiêu chí dựa trên test.",
        "Nếu hàm dùng biến ngoài, SDK không đóng gói được. Đặt import trong hàm, dữ liệu thay đổi theo câu ở mỗi dòng. Số điểm trả về phải bằng số câu.",
        "Viết support@2 yêu cầu có một bước cụ thể cho từng tình huống. Thêm hai câu bị phạt oan, kiểm tra bản mới trên cùng danh sách và giải thích đánh đổi.",
    )
    return b
