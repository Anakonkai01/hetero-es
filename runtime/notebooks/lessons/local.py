from .common import Lesson


def cpu():
    b = Lesson(
        16,
        "cpu",
        "Chạy ES và nối tiếp trên CPU",
        """**Đích đến** · Xây một mô hình Qwen2 tí hon, huấn luyện trên máy, đánh giá rồi chứng minh lần B bắt đầu từ
trọng số cuối của A. Tất cả số bên dưới đến từ lần chạy của bạn. Mô hình ngẫu nhiên chỉ kiểm tra cơ chế ES.
Không dùng điểm của nó để kết luận mô hình đã học toán.

Cài trước trong môi trường riêng bằng `python -m pip install torch transformers safetensors tokenizers numpy`
và SDK của lab. Bộ thư viện đã thử gồm PyTorch 2.13 và Transformers 5.17. Cần cho phép tiến trình Python
mở cổng trên loopback. Không cần Internet sau khi cài. Chạy cả bài bằng CPU kể cả khi máy có GPU.""",
    )
    b.step(
        "Dựng bộ tách token riêng",
        """Một mô hình cần biết cách biến chữ thành số. Ta học từ điển BPE từ hai câu ngắn và giữ bảng byte để
mã hóa cả ký tự chưa gặp. `chat_template` đặt ranh giới giữa câu hỏi và phần trả lời. Dùng cùng
tokenizer cho mọi thế hệ để so sánh cùng một nhiệm vụ.""",
        r"""import torch
import transformers as hf
from tokenizers import Tokenizer, decoders, models, pre_tokenizers, trainers

torch.set_num_threads(1)
torch.manual_seed(7)
bpe = Tokenizer(models.BPE())
bpe.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
bpe.decoder = decoders.ByteLevel()
special = ["<|endoftext|>", "<|im_start|>", "<|im_end|>"]
bpe.train_from_iterator(["Một cộng hai bằng mấy?", "Trả lời bằng một số."] * 10,
    trainers.BpeTrainer(vocab_size=300, special_tokens=special, show_progress=False,
                        initial_alphabet=pre_tokenizers.ByteLevel.alphabet()))
tok = hf.PreTrainedTokenizerFast(tokenizer_object=bpe, eos_token=special[2], pad_token=special[0])
tok.chat_template = (
    "{% for m in messages %}<|im_start|>{{ m['role'] }}\n{{ m['content'] }}<|im_end|>\n{% endfor %}"
    "{% if add_generation_prompt %}<|im_start|>assistant\n{% endif %}"
)
print(len(tok), tok.encode("2 + 3"))""",
    )
    b.step(
        "Khởi tạo trọng số",
        """Hai lớp, chiều ẩn 32 và bốn đầu chú ý giữ chi phí thấp. `manual_seed` ở trên cố định khâu khởi tạo.
Trọng số công bố ở FP16, còn `hf_generate` đánh giá ở FP32. Ghi vào thư mục mới để bảo vệ mô hình gốc.""",
        """base = work / "tiny"
base.mkdir()
cfg = hf.Qwen2Config(vocab_size=len(tok), hidden_size=32, intermediate_size=64,
                     num_hidden_layers=2, num_attention_heads=4, num_key_value_heads=2,
                     max_position_embeddings=256, tie_word_embeddings=True,
                     eos_token_id=tok.eos_token_id, pad_token_id=tok.pad_token_id)
net = hf.Qwen2ForCausalLM(cfg).half()
net.generation_config.eos_token_id = tok.eos_token_id
net.generation_config.pad_token_id = tok.pad_token_id
net.save_pretrained(base, safe_serialization=True)
tok.save_pretrained(base)
pinned = Model.from_path(base, "tutorial/tiny")
print(sum(p.numel() for p in net.parameters()), "tham số", pinned.manifest_hash[:16])""",
        "Model.from_path",
    )
    b.step(
        "Chọn tín hiệu thưởng dễ quan sát",
        """Mô hình chưa học tiếng Việt nên tất cả điểm đúng/sai có thể bằng 0. Để nhìn thấy thay đổi, ta chấm độ
đa dạng ký tự của câu trả lời ngắn. Đây là mục tiêu nhân tạo, câu vô nghĩa vẫn có thể nhận điểm cao.
Ta chọn nhiễu lớn hơn ví dụ thực tế để quan sát được trên mô hình ngẫu nhiên. Đừng sao chép các giá trị này sang Qwen 0.5B.""",
        r"""path = work / "questions.jsonl"
rows = [{"question": f"{i} + 3 = ?", "answer": i + 3} for i in range(20)]
with path.open("x", encoding="utf-8") as f:
    for row in rows:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")

@reward("diversity@1")
def diversity(completions, rows):
    return [len(set(text)) / 50 for text in completions]

args = ESConfig(model_path=str(base), model_id=pinned.id, train_dataset=str(path),
                prompt_field="question", population=4, generations=2, batch_size=4, max_new_tokens=8,
                decoder="hf_generate", sigma=0.1, alpha=0.05, audit_rate=0)
trainer = ESTrainer(args, reward_func=diversity, code_dir=work / "code")
print(trainer.config()["decoder"], diversity(["aaaa", "abcd"], rows[:2]))""",
    )
    b.step(
        "Lần A · hai thế hệ",
        """`train` tạo coordinator và worker trên máy, chờ đến khi xong rồi trả về danh sách tóm tắt.
Một worker đủ cho bài này. Đặt `audit_rate=0` vì không có worker độc lập để chấm chéo. Nhật ký ledger
lưu câu trả lời, điểm và bước cập nhật. Giữ riêng tư nếu dữ liệu có thông tin cá nhân.""",
        """run_a = work / "run-a"
if run_a.exists():
    raise FileExistsError("Đã có lượt A. Dùng lại kết quả hoặc chạy từ đầu trong thư mục mới.")
history = trainer.train(run_a, device="cpu", workers=1, timeout_seconds=180)
assert len(history) == 2
print("Số thế hệ", len(history))
print("Tệp của lần A", sorted(p.name for p in run_a.iterdir()))""",
        "ESTrainer.train",
    )
    b.step(
        "Đánh giá trên validation",
        """Hàm bổ trợ `heteroes.v3.evaluation.evaluate` cần cả thư mục chạy và mô hình gốc. Nó dựng lại cập nhật,
kiểm tra mã băm rồi sinh câu trả lời. Chỉ số −1 chỉ mô hình gốc. Chọn thế hệ bằng validation trước khi xem
test. Với 20 câu, validation chỉ có hai câu nên một thay đổi nhỏ cũng gây dao động lớn.""",
        """from heteroes.v3.evaluation import evaluate
scoring = {"scorer_path": trainer.scorer["path"], "scorer_function": trainer.scorer["function"]}
val = evaluate(run_a, base, [-1, 0, 1], "validation", device="cpu", **scoring)
for row in val["checkpoints"]:
    print(row["generation"], "điểm", row["meanReward"], "số câu", row["count"])
chosen = max(val["checkpoints"][1:], key=lambda row: row["meanReward"])["generation"]
print("Chọn để đánh giá", chosen)""",
    )
    b.step(
        "Đánh giá cuối và xuất mô hình",
        """Giữ nguyên tập test cho một lần đối chiếu giữa mô hình gốc và thế hệ đã chọn. Tách mục tiêu đánh giá
này khỏi bài tập nối tiếp bên dưới. `continue_from` của SDK cục bộ xuất **thế hệ cuối** của A, kể cả khi
validation chọn thế hệ khác. Giữ thư mục nguồn, tokenizer và tệp `heteroes-lineage.json`.""",
        """from heteroes.sdk import continue_from
test = evaluate(run_a, base, [-1, chosen], "test", device="cpu", **scoring)
for row in test["checkpoints"]:
    print(row["generation"], "điểm đa dạng", row["meanReward"], "· cắt ngắn", row["truncated"])
derived = work / "after-a"
if derived.exists():
    raise FileExistsError("Hãy dùng lại bản đã xuất hoặc chọn thư mục mới.")
continue_from(run_a, base, derived)
lineage = json.loads((derived / "heteroes-lineage.json").read_text())
print("Trọng số cuối A", lineage["weightsSha256"])""",
        "continue_from",
    )
    b.step(
        "Lần B · kiểm tra nguồn gốc bằng hai mã băm",
        """Lần B dùng mô hình vừa xuất. Giảm một nửa bước cập nhật, đặt một thế hệ để kiểm tra.
Số thế hệ và trạng thái tối ưu bắt đầu lại. Đọc ledger ở chế độ chỉ đọc rồi so sánh **trọng số đầu** của B
với **trọng số cuối** của A. Nếu khác nhau, dừng phân tích và kiểm tra lại đường dẫn.""",
        """import sqlite3
from contextlib import closing
args_b = replace(args, model_path=str(derived), model_id="tutorial/after-a",
                 generations=1, alpha=args.alpha / 2)
run_b = work / "run-b"
if run_b.exists():
    raise FileExistsError("Đã có lượt B.")
trainer_b = ESTrainer(args_b, reward_func=diversity, code_dir=work / "code")
trainer_b.train(run_b, device="cpu", workers=1, timeout_seconds=180)
with closing(sqlite3.connect((run_b / "ledger.sqlite").as_uri() + "?mode=ro", uri=True)) as db:
    parent = db.execute("SELECT parent_weights_sha256 FROM generation WHERE generation = 0").fetchone()[0]
assert parent == lineage["weightsSha256"]
print("Đã kiểm chứng trọng số đầu B trùng trọng số cuối A", parent)""",
    )
    b.step(
        "Tùy chọn chuyển sang GPU riêng",
        """Chỉ bật khi được phép dùng GPU và đã cài PyTorch tương thích CUDA. Đổi thiết bị trước, giữ `hf_generate`
để cô lập ảnh hưởng phần cứng. Dùng vLLM với mô hình và GPU tương thích ở các bài lab. Nhiều worker cục bộ
là nhiều bản mô hình trên cùng thiết bị đã chọn, nên cần thêm bộ nhớ.""",
        """CHAY_GPU = False
if CHAY_GPU:
    if not torch.cuda.is_available():
        raise RuntimeError("Môi trường này chưa có CUDA hoạt động.")
    dest = work / "gpu"
    if dest.exists():
        raise FileExistsError(dest)
    trainer.train(dest, device="cuda", workers=1, timeout_seconds=180)""",
    )
    b.end(
        "Mã băm khớp xác nhận điểm xuất phát của B. Điểm đa dạng tăng chỉ nói về ký tự trên hai câu thử.",
        "Nếu không tìm được nguồn hàm chấm, chạy lại ô định nghĩa hàm trong kernel hiện tại. Nếu hệ thống chặn loopback, dùng môi trường Python cho phép kết nối cục bộ. Nếu lỗi phiên bản, kiểm tra lại môi trường riêng.",
        "Thử một lượt mới với cùng seed và giảm riêng sigma. So điểm validation và giữ nguyên tập test cho đến khi chốt lựa chọn.",
    )
    return b
