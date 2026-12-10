# Tóm tắt bằng chứng cho buổi bảo vệ (09/12/2026, cập nhật 10/12)

Mọi số dưới đây là **đo thật** trên hai máy: RTX 5070 Ti (máy nhà, Linux) và RTX 3060 (máy Thảo, WSL2).
- Nối hai máy qua Tailscale.
- Mô hình Qwen2.5-0.5B-Instruct, tác vụ Countdown của ES gốc.
- N = 30, sigma 0,001, alpha 0,0005, 200 câu hỏi, tối đa 512 token.

Chỗ nào là suy luận thì ghi rõ **(suy luận)**. Chi tiết và dữ liệu gốc nằm trong `README.md` cùng thư mục.

Phạm vi: mọi máy đều tin tưởng được. Không bàn chuyện gian lận hay tấn công. Đúng từng bit phục vụ ba việc:
- **tái lập:** chạy lại ra đúng mô hình;
- **chịu lỗi:** máy nào cũng tiếp quản được;
- **phát hiện lỗi:** sai một bit là thấy ngay.

## 1. Bảng chính: chạy thật trên 5070 Ti + 3060

| Cách chạy | Giây mỗi vòng | Mọi máy giữ cùng trọng số mà không gửi mô hình? | Chạy lại ra đúng mô hình cũ? |
|---|---:|---|---|
| ES gốc, chỉ 5070 Ti | 104–125 | (một máy) | có, ở cùng loại GPU |
| **ES gốc, 5070 Ti + 3060** | **438–568** | không: phải gửi 988 MB mỗi vòng | — |
| HeteroES strict, chỉ 5070 Ti | 386 | (một máy) | có |
| **HeteroES strict, 5070 Ti + 3060** | **~290** | **có** | **có**: SHA 7b8534e1 → 66b7de87, trùng lần chạy một máy ngày 03/12 |
| HeteroES + vLLM, chỉ 5070 Ti | ~82 | (một máy) | **có**: chạy 2 lần, chuỗi SHA trùng |
| HeteroES + vLLM, 5070 Ti + 3060 | ~66 | **có**: hai máy tự tính lại và khớp mọi SHA | **không**: lần 2 khác ngay thế hệ 0 |

Ý chính:
- Thêm một GPU yếu, khác loại **làm ES gốc chậm đi khoảng 4 lần**, nhưng **làm HeteroES nhanh hơn**: strict nhanh hơn khoảng 25%, vLLM khoảng 20%.
- Strict trên hai máy khác loại ra **đúng từng bit** mô hình của một máy, dù ứng viên được chia cho máy theo cách khác (22 ứng viên trên 5070 Ti, 8 trên 3060).

**Đo 10/12 (thí nghiệm B):** ES gốc chậm vì đâu. Hai vòng ES gốc trên 5070 Ti + 3060, mỗi vòng 519 và 541 giây, gồm:

| Phần | Vòng 1 | Vòng 2 | Tỉ lệ |
|---|---:|---:|---:|
| Gửi toàn bộ trọng số (988 MB) từ 5070 Ti sang 3060 | 364 s | 389 s | **~71%** |
| 5070 Ti ngồi chờ 3060 sinh xong (15 cặp ứng viên) | 98 s | 99 s | **~18%** |
| 5070 Ti thực sự sinh văn bản | 54 s | 51 s | ~10% |
| Cập nhật trọng số | 0,43 s | 0,44 s | <0,1% |

- Mỗi cặp: 5070 Ti sinh xong trong ~3,5 s, 3060 cần ~10 s.
- HeteroES không có cả hai phần đầu: chỉ gửi seed và hệ số (1,9 KB mỗi thế hệ), và mỗi máy nhận số ứng viên theo sức của nó (22 trên 5070 Ti, 8 trên 3060), không chạy theo cặp.
- Nguồn: `esgoc-mixed-20261209/logs/mixed-timed.log`, tóm tắt bằng `summarize_timing.py` (bản sao ở `b-timing-mixed-timed.json`). Mạng: Tailscale qua WiFi trong nhà.

### Hàng "HeteroES + vLLM, 5070 Ti + 3060, chạy lại không ra đúng mô hình cũ" nghĩa là gì (đo từ vllm-a và vllm-b)

- **Vì sao khác:** ứng viên nào rơi vào máy nào phụ thuộc máy nào rảnh trước. Ở thế hệ 0, 8/30 ứng viên đổi máy giữa hai lần chạy.
- **Mức điểm thay đổi:** điểm của 8 ứng viên này lệch trung bình 0,0007, trong khi các ứng viên khác nhau tới 0,012. Tương quan z-score giữa hai lần chạy là 0,9995.
- **Mức trọng số khác nhau:**
  - sau thế hệ 0: cách nhau 0,11, bằng khoảng 5% một bước cập nhật (2,03);
  - sau thế hệ 2: cách nhau 0,47, khoảng 16% quãng đường mô hình đã đi.
- **Mức học:** điểm trung bình hai lần chạy bám sát nhau (0,0426 so với 0,0429 ở thế hệ 2).
- **Vẫn giữ được:**
  - trong mỗi lần chạy, mọi máy cùng trọng số và đã kiểm SHA;
  - không phải gửi mô hình;
  - một máy rời đi thì máy khác tiếp tục được;
  - từ sổ ghi, ai cũng tính lại đúng mô hình cuối.
- **Mất đi:**
  - không chạy lại từ đầu để ra đúng mô hình được;
  - không có audit chấm lại ứng viên trên máy khác;
  - so hai thí nghiệm phải tính đến phần nhiễu này.

## 2. "Nếu ES chịu được nhiễu thì sao lớp 1 phải đúng từng bit?"

Có **hai loại sai khác nhau hoàn toàn**:

1. **Sai ở điểm (lớp 2):** cùng một ứng viên nhưng chấm ra 0,045 thay vì 0,046. Hướng cập nhật vẫn đúng, chỉ trọng số của từng hướng lệch một chút. ES chịu được loại này. Số đo: tương quan điểm giữa hai GPU từ 0,95 đến 0,99.
2. **Sai ở trọng số (lớp 1):** các máy giữ **mô hình khác nhau**, hoặc chấm một ứng viên **khác** với ứng viên mà bước cập nhật nghĩ là đã chấm. Khi đó điểm bị gắn vào một hướng sai.

Số đo cho loại thứ hai, tất cả từ máy thật:

| Hiện tượng | Số đo |
|---|---|
| ES gốc trên 5070 Ti + 3060: điểm của nửa ứng viên chạy trên 5070 Ti, so với lần chạy 2×5070 Ti | **trùng 15/15**, tương quan 1,000 |
| Cùng phép so, nửa chạy trên 3060 | **trùng 0/15, tương quan 0,20** |
| So sánh: **cùng trọng số**, chấm trên 5070 Ti và trên 3060 | tương quan 0,95 |
| Nhiễu ES gốc sinh ra cho cùng một seed trên 5070 Ti và trên 3060 | tương quan khoảng 0,01, tức gần như hai hướng không liên quan |
| ES gốc chạy 1 GPU rồi 2 GPU **giống hệt nhau** (5070 Ti), vòng 1 | 29/30 điểm khác |
| Hai máy mỗi máy tự cập nhật theo điểm của mình, sau 5 thế hệ | **91% trọng số khác nhau** |

**(suy luận)** Vì sao nửa 3060 chỉ còn tương quan 0,20? 3060 sinh nhiễu khác cho cùng seed, nên nó chấm một mô hình khác. Nhưng máy 0 lại cộng nhiễu của 5070 Ti khi cập nhật. Riêng chênh lệch do vLLM giữa hai GPU chỉ kéo tương quan xuống 0,95. Phần còn lại là do nhiễu sai.

**(suy luận)** Vì sao đổi 1 GPU lên 2 GPU giống hệt nhau cũng làm điểm khác? Cộng rồi trừ nhiễu trong BF16 không trả về đúng trọng số cũ. Thứ tự ứng viên trên mỗi GPU thay đổi, nên sai số tích luỹ cũng thay đổi. Ứng viên duy nhất trùng điểm là ứng viên đầu tiên, được chấm trên trọng số còn mới.

### Thí nghiệm A (09/12 tối): cùng 120 ứng viên, chấm bằng vLLM trên 3 loại GPU khác đời

Qwen2.5-0.5B, BF16, vLLM 0.11, bài Countdown. Mỗi ứng viên chấm trên từng GPU, rồi so giữa hai GPU.
- **HeteroES:** trọng số giống nhau trên mọi GPU.
- **ES gốc:** mỗi GPU tự sinh nhiễu.
- **"Cosine cập nhật":** so hướng cập nhật khi trộn hai GPU (ứng viên chẵn trên GPU này, lẻ trên GPU kia, như ES gốc chia việc) với hướng khi chạy một GPU. 1 là trùng hẳn, 0 là không liên quan, âm là ngược hướng.

| Cặp GPU | HeteroES: tương quan điểm | HeteroES: cosine cập nhật (4 thế hệ) | ES gốc: tương quan điểm | ES gốc: cosine cập nhật |
|---|---|---|---|---|
| 5070 Ti – 3060 | **0,974** | 0,980 – 0,993 | −0,06 | −0,09 – 0,60 |
| 5070 Ti – 4070 Ti | **0,962** | 0,948 – 0,996 | 0,04 | 0,37 – 0,78 |
| 4070 Ti – 3060 | **0,969** | 0,981 – 0,993 | −0,07 | 0,11 – 0,77 |
| 5070 Ti – 4070 Ti, mô hình **1.5B** (30 ứng viên) | **0,870** | 0,914 | −0,09 | 0,33 |

**Kiểm thêm 10/12:** cosine ở trên tính trên 30 hệ số của mỗi thế hệ. Tính lại trên toàn bộ 494 triệu trọng số, bằng đúng nhiễu BF16 mà ES gốc sinh trên 5070 Ti, thì ra cùng số tới 3–4 chữ số thập phân (ví dụ 0,5988 so với 0,5985). Vậy bảng trên phản ánh đúng hướng cập nhật thật.

Ý nghĩa:
- Với HeteroES, vLLM trên hai GPU khác đời cho câu trả lời khác nhau ở khoảng 83% trường hợp. Dù vậy hướng cập nhật vẫn gần như trùng với chạy một GPU. Đây chính là "sai ở điểm", và ES chịu được.
- Với ES gốc, hai GPU chấm hai mô hình khác nhau, nên điểm không còn tương quan. Có thế hệ hướng cập nhật còn đi ngược (cosine −0,09).

Câu trả lời ngắn khi bị hỏi:

> ES chịu được nhiễu ở **điểm số**, vì nhiễu đó chỉ làm lệch nhẹ trọng số của từng hướng. Nó không chịu được việc các máy giữ **mô hình khác nhau**: khi đó điểm bị gắn sai hướng. Lần chạy thật của ES gốc trên 5070 Ti + 3060 cho thấy nửa ứng viên chạy trên 3060 chỉ còn tương quan 0,20 với điểm đúng. ES gốc phải gửi cả mô hình mỗi vòng để kéo các máy về giống nhau, và vì thế chậm đi khoảng 4 lần. HeteroES giữ lớp 1 đúng từng bit, nên chỉ cần gửi seed và hệ số. Kể cả khi chấm bằng vLLM, vốn có nhiễu, cả hai máy vẫn khớp mọi SHA.

## 3. "Đúng từng bit để làm gì?"

- **Tái lập:** strict trên hai máy khác loại ra đúng chuỗi SHA của một máy chạy cách đó 6 ngày.
- **Không cần gửi mô hình:** mỗi thế hệ, máy chỉ nhận bản ghi cập nhật (seed + hệ số; đo được **1,9 KB**), tự tính rồi so SHA. Không gửi 988 MB.
- **Phát hiện lỗi thật**, đã xảy ra trong dự án:
  - Finding 13: hai máy Ubuntu chỉ khác phiên bản glibc (2.39 so với 2.43). Sau thế hệ 7, **một trọng số** lệch 1 đơn vị làm tròn, và phép so SHA bắt được ngay.
  - Windows và Linux: 81 giá trị FP16 lệch 1 đơn vị làm tròn, cũng bị bắt.
  - Không có phép so SHA thì những lỗi này lặng lẽ làm các máy lệch nhau.
- **Chịu lỗi:** máy nào rời đi, máy khác tự tính ra đúng trọng số để tiếp tục.

## 4. "Strict hỗ trợ ít model, model tự chế thì sao?"

Lớp 1 (cộng nhiễu, khôi phục, cập nhật, SHA) chỉ cần danh sách tham số của mô hình, nên không phụ thuộc kiến trúc. Lớp 2 (chấm điểm) có nhiều lựa chọn:

| Cách chấm | Model hỗ trợ | Tốc độ (0.5B, 5070 Ti) | Chạy lại ra cùng mô hình |
|---|---|---|---|
| strict_b22 | ít kiến trúc | 386 s/thế hệ | có, mọi loại GPU |
| strict_generic | mọi model PyTorch chỉ dùng các phép tính nó đã có công thức. Đã kiểm 8 model Hugging Face thuộc 6 kiến trúc: Qwen2.5 (0.5B, 1.5B), Qwen3-0.6B, Llama-3.2-1B, SmolLM2-360M, GPT-2, Pythia-160M, OPT-125M, Phi-1.5; và 3 model tự viết. Gặp phép tính lạ thì **dừng**, không chạy sai. | 0,23–0,83 giây cho mỗi token sinh ra (3060: 0,6–2,3 giây; 4070 Ti: 1,2–2,7 giây) | có, mọi loại GPU |
| **vLLM (mới, thử nghiệm)** | model mà vLLM giữ trọng số ở FP16 cùng bố cục với Hugging Face; riêng tensor nhỏ vLLM giữ ở FP32 thì được chép sang. Đã kiểm 6 model: Qwen2.5 0.5B và 1.5B, Qwen3-0.6B, Llama-3.2-1B, SmolLM2, và model lai Qwen3.5-4B. Gặp kiểu khác thì **từ chối** | **~82 s/thế hệ** | có nếu chỉ một loại GPU |

### Số đo 09/12 tối cho câu hỏi này

**Lớp 1 trên 6 mô hình thật**: Qwen2.5-0.5B, Qwen2.5-1.5B, Qwen3-0.6B, Llama-3.2-1B, SmolLM2-360M, Qwen3.5-4B.
- Cộng nhiễu, khôi phục, cập nhật 30 ứng viên: SHA **giống hệt** trên 5070 Ti và 4070 Ti, khôi phục luôn về đúng bản gốc.
- ES gốc (BF16) thì sau 1 lần cộng-trừ nhiễu còn lệch 6–98 triệu trọng số, sau 30 lần còn lệch 59–671 triệu. Với Qwen2.5-0.5B: 250 triệu trên tổng 494 triệu.

**Lớp 1 gắn vào vLLM** (5 mô hình): trọng số nằm trong vLLM có SHA trùng với bản Hugging Face, cả trước và sau khi cộng nhiễu.

**strict_generic trên 4 mô hình Hugging Face** (Qwen2.5-0.5B, Qwen3-0.6B, Llama-3.2-1B, SmolLM2-360M): 4 prompt × 32 token. Token và SHA logit từng bước **giống hệt** trên 5070 Ti và 4070 Ti.

**3 mô hình tự viết** bằng PyTorch thuần, không dùng Hugging Face. Chạy trên CPU, 5070 Ti, 3060 và 4070 Ti:

| Model tự viết | Lớp 1 | strict_generic | PyTorch thường (FP32) |
|---|---|---|---|
| ParallelGPT: attention một đầu K/V, khối song song, RMSNorm và SwiGLU tự viết | giống nhau trên cả 4 | logit, 16 token và SHA từng bước giống nhau trên cả 4 | 4 máy ra 4 kết quả khác nhau |
| MixerLM: không có attention, chỉ MLP | giống nhau trên cả 4 | giống nhau trên cả 4 | 4 kết quả khác nhau |
| GeluLN: LayerNorm + GELU kiểu GPT-2 | giống nhau trên cả 4 | **từ chối** (chưa có công thức LayerNorm) | 4 kết quả khác nhau |

Thí nghiệm này tìm ra một lỗi thật: strict_generic trước đây chỉ được thử trên 5070 Ti và CPU, sang 3060 và 4070 Ti thì phép nhân số nguyên của cuBLAS từ chối chạy. Đã sửa (commit 2a7e75b9, nhánh spike/strict-generic, chưa push).

### Số đo 10/12: strict_generic v2 thêm LayerNorm, GELU, tanh, sigmoid, erf

- Code: commit 35664572, nhánh spike/strict-generic, chưa push. Thêm công thức cho LayerNorm, GELU (2 kiểu), tanh, sigmoid, erf, lũy thừa 3, ReLU. Mỗi công thức chỉ dùng cộng, nhân, chia chuẩn IEEE, nên mọi máy ra cùng bit.
- Sai số so với tính chính xác (float64): tanh, sigmoid, erf lệch tối đa 1–2 đơn vị làm tròn. GELU lệch nhiều hơn ở vùng x < −3,3, nhưng ở đó chính PyTorch còn lệch nhiều hơn.
- Chạy thật trên 4 model mới, mỗi model 4 prompt × 32 token:

| Model | Kiến trúc | CPU | 5070 Ti | 3060 | Token giống PyTorch FP32 thường? |
|---|---|---|---|---|---|
| GPT-2 124M | LayerNorm, GELU-tanh | giống hệt | giống hệt | giống hệt | 128/128 |
| Pythia-160M | GPT-NeoX, GELU | giống hệt | giống hệt | giống hệt | 128/128 |
| OPT-125M | LayerNorm, ReLU | giống hệt | giống hệt | giống hệt | 128/128 |
| Phi-1.5 1.4B | LayerNorm, GELU-tanh, khối song song | giống hệt | giống hệt | giống hệt | 128/128 |

  "Giống hệt" nghĩa là token và SHA logit từng bước trùng với 5070 Ti.
- Ý nghĩa: công thức mới **không đổi câu trả lời** của model (token giống hệt PyTorch thường), chỉ làm cho bit giống nhau trên mọi máy.
- Model tự viết GeluLN (LayerNorm + GELU): trước bị từ chối, giờ chạy được và giống hệt trên CPU, 5070 Ti và 3060 (PyTorch thường ra 3 kết quả khác nhau). Hai model tự viết còn lại ra **đúng bit như bản cũ**: thêm công thức không làm thay đổi model đã chạy được.
- Tìm và sửa thêm một lỗi: dropout bị từ chối cả khi không huấn luyện (GPT-2 có dropout 0,1). Qwen và Llama có dropout 0 nên trước đây không lộ.

**Chạy lại trên 3060 (10/12)**:
- Lớp 1 trên 6 model: giống hệt trên cả 3 GPU (5070 Ti, 4070 Ti, 3060).
- strict_generic bản cũ trên 4 model: giống hệt trên cả 3 GPU.
- Riêng Llama lúc đầu lệch, vì mẫu chat của Llama tự ghi **ngày hôm nay** vào prompt ("10 Dec" so với "09 Dec"). Ghim ngày lại thì giống hệt. Script đo giờ ghi thêm SHA của prompt, để lần sau thấy ngay khi đầu vào khác nhau.

Model tự viết:
- Lớp 1 luôn dùng được.
- strict_generic dùng được nếu model chỉ dùng các phép đã có công thức. Từ 10/12 đã có LayerNorm, GELU, tanh, sigmoid. Hiện **chưa có**: conv, log, logsumexp, GroupNorm, softcapping.
- vLLM chỉ chạy được model tự viết khi có người viết thêm mã model cho vLLM.
- **(suy luận)** Ngoài các trường hợp trên thì phải tự viết cách chấm, và mức tái lập tuỳ vào cách chấm đó.

## 5. Tùy chọn vLLM đã làm

- Nhánh `feat/vllm-decoder`, chưa push. Các commit: f2b91a1e, adc3257c, 61167d82, d032ed21 (10/12).
- 10/12, Qwen3.5-4B (model lai: 24 tầng linear attention + 8 tầng attention thường) **chạy được với vLLM**:
  - gỡ 5 chỗ vướng: bộ nhớ, độ dài ngữ cảnh mặc định 262k token, số chuỗi song song, phần xử lý ảnh, tên `language_model.`;
  - chỗ thứ 6: vLLM giữ tham số `A_log` ở FP32 (768 số), lớp 1 làm FP16. Cách giải (commit 3963f44b): giữ bản FP16 làm chuẩn, và chép sang vLLM (FP16 → FP32, chính xác tuyệt đối) ngay trước mỗi lần sinh văn bản;
  - kiểm trên 5070 Ti: SHA trọng số trong vLLM trùng bản Hugging Face trước và sau khi cộng nhiễu (4,2 tỉ tham số); chỉ đổi `A_log` thì câu trả lời đổi, khôi phục thì câu trả lời về y như cũ. Chạy 2 lần, cùng SHA.
  - Chưa chạy ES thật với Qwen3.5-4B.
- Cộng nhiễu, khôi phục và cập nhật chạy thẳng trên trọng số nằm trong vLLM, ra **cùng SHA với Hugging Face**. Đã kiểm trên GPU bằng vLLM thật, ở chế độ biên dịch và CUDA graph giống lúc chạy thật.
- 17 test mới; kiểm tra đột biến bắt 17/17. Test GPU bắt được lỗi khởi động cần nvcc mà lần chạy đầu gặp.
- Giới hạn:
  - chỉ Linux có GPU NVIDIA, chỉ FP16, chỉ greedy;
  - không có audit;
  - lab công khai không cho chọn;
  - trộn nhiều loại GPU thì không chạy lại ra cùng mô hình.

## 5b. ES phân tán với Qwen3.5-4B (đo 10/12)

Mô hình lai 4,2 tỉ tham số (24 tầng linear attention + 8 tầng attention), bài Countdown của ES gốc (N = 30, 200 câu, 512 token), bộ giải mã vLLM, mỗi lượt 2 thế hệ. ES gốc **không chạy được** mô hình này (vLLM 0.11 của họ chưa có Qwen3.5).

| Lượt | Máy | Giây mỗi thế hệ | Chia việc (5070 Ti / 3060) |
|---|---|---|---|
| R1 | chỉ 5070 Ti | 1.538; 1.494 | 30 / — |
| R2 | 5070 Ti + 3060 | 1.382; 1.330 | 25 / 5 |
| R3 (chạy lại R2) | 5070 Ti + 3060 | 1.389; 1.304 | 24 / 6 |

- **Trọng số đúng từng bit:** mỗi thế hệ, cả hai máy tự dựng lại 4,2 tỉ trọng số từ bản ghi 1,9 KB và ra cùng SHA với coordinator.
- **Nhanh hơn 10–13%** khi thêm 3060. Mức tăng nhỏ vì 3060 chậm gấp 5 lần (197 so với 39 giây mỗi ứng viên) và coordinator phải cập nhật trên CPU (4,5–5 phút, khoảng 20% mỗi thế hệ).
- **Cùng loại GPU thì câu trả lời giống hệt:** 25/25, 19/19, 24/24 ứng viên giữa các lượt.
- **Khác loại GPU thì câu trả lời khác,** nhưng điểm chỉ lệch 0,004–0,005, trong khi điểm giữa các ứng viên chênh nhau 0,164. Hướng cập nhật có cosine 0,9998–0,9999.
- **R2 và R3 khác nhau về bit** (37% → 67% số FP16) nhưng chỉ cách nhau 3–7% độ dài một bước cập nhật. Đây đúng là mức đảm bảo của bộ giải mã vLLM; muốn chạy lại ra đúng mô hình cũ thì dùng bộ nghiêm ngặt.
- **Hai lỗi thật được HeteroES chặn trước khi chạy:** `A_log` ở FP32 (đã thêm cơ chế chép) và thiếu `generation_config.json` (đã sửa, commit fc5af709).
- **Sự cố ổ đĩa:** coordinator ghi 8,4 GB trọng số mỗi thế hệ. Sau 4 lượt, ổ đầy và lượt thử sự cố đầu tiên dừng lúc ghi (dừng hẳn, không ghi sai). Riêng thế hệ 0 của lượt đó vẫn cho thấy phần chịu lỗi: tắt 3060 giữa chừng, ứng viên dở dang được 5070 Ti chấm lại sau khi lease hết hạn, 3060 bật lại và nhận việc mới sau 33 giây.
- **R4 (lượt thử sự cố, chạy lại):**
  - Tắt 3060 ở giây 577 của thế hệ 0, khi đang chấm c16. Lease hết hạn, 5070 Ti chấm lại c16.
  - Bật lại 3060 sau 3 phút. Máy nhận việc mới sau 33 giây, rồi tự dựng trọng số sau thế hệ 0 từ sổ ghi (51 giây) và ra **đúng SHA**.
  - Không có kết quả trùng, không máy nào bị cách ly. Thế hệ 0 chỉ dài thêm khoảng 3%.

## 6. Những gì bằng chứng này KHÔNG chứng minh

- Chạy huấn luyện thật chỉ có mô hình 0.5B, một tác vụ, 3–15 thế hệ. Thí nghiệm A có thêm 1.5B (30 ứng viên) và 3 loại GPU (5070 Ti, 3060, 4070 Ti). Lớp 1 đã kiểm trên 6 mô hình, lớn nhất 4B. Không nói gì về chạy huấn luyện dài hơn hay mô hình lớn hơn.
- strict_generic cần trọng số FP32 cộng bộ đệm số nguyên: mô hình 1.5B không chạy được trên GPU 12 GB (4070 Ti hết bộ nhớ).
- strict_generic v2 mới kiểm trên 4 model công khai nhỏ (lớn nhất 1.4B) và 1 model tự viết, chỉ greedy, 128 bước mỗi model. Chưa kiểm sinh dài, lấy mẫu ngẫu nhiên, hay model dùng phép tính còn bị từ chối (conv, log, GroupNorm…).
- Không chứng minh ES **học tốt hơn**. Dự án là về hệ thống, không phải về việc học.
- Thời gian gửi trọng số (B) đo trên WiFi trong nhà qua Tailscale; mạng khác sẽ cho số khác. Tỉ lệ ~71% chỉ đúng cho mạng này.
- Mạng là Tailscale giữa hai máy. Không đo qua Internet: chủ dự án quyết định không cần, vì chênh lệch 1,9 KB so với 988 MB đã quá rõ.
- ES gốc trên hai máy dùng bản sửa 2 dòng, chỉ đổi địa chỉ để nối hai máy. Checkpoint cuối không lưu được vì đường dẫn tương đối trên worker từ xa; mọi vòng đều đã chạy xong.
- Ở cấu hình mặc định (nhiều tiến trình), vLLM chạy lại trên cùng một máy cũng ra kết quả khác. Ở cấu hình ES gốc dùng (một tiến trình), nó lặp lại đúng. Chỉ nên khẳng định: **khác loại GPU thì khác**.
