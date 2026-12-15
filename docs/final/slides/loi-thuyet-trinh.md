# Lời thuyết trình theo từng slide

Xuất từ phần ghi chú của [HeteroES-Slides.pptx](HeteroES-Slides.pptx). Slide viết bằng tiếng Anh, lời nói bằng tiếng Việt.
Slide 1–22 là phần chính, khoảng 25 phút gồm 3 phút demo. Slide 23–34 là dự phòng cho phần hỏi đáp.
Nếu chỉ có 20 phút, ẩn các slide 4, 10, 13, 17 và 18.

## 1. HeteroES

[0:00 – 0:40, 40 giây]

Kính chào quý thầy cô. Chúng em là Nguyễn Trần Hoàng Nhân và Nguyễn Nhựt Khang. Hôm nay nhóm trình bày đề tài HeteroES, do thầy Lê Anh Cường hướng dẫn.

Đề tài xuất phát từ một câu hỏi rất đời thường. Nhóm có một máy GPU khá mạnh, mượn thêm được một máy yếu hơn. Ghép hai máy lại để huấn luyện mô hình ngôn ngữ thì có nhanh hơn không, hay lại chậm đi? Chúng em sẽ trả lời bằng một hệ thống đã chạy được và các số đo cụ thể.

## 2. Small teams own several GPUs, but no GPU server

[0:40 – 1:45, 65 giây]

Trước hết là bài toán. Một mô hình ngôn ngữ có sẵn thường hiểu câu hỏi nhưng trả lời chưa đúng yêu cầu. Ví dụ trên màn hình là bài Countdown: cho ba số 2, 3, 4 và đích là 14. Mô hình gốc có thể chỉ ghi lại số 14. Cái ta cần là một biểu thức dùng mỗi số đúng một lần, như 2 cộng 3 nhân 4. Huấn luyện tiếp một mô hình có sẵn để nó làm tốt một việc như vậy gọi là hậu huấn luyện.

Cách phổ biến là dùng gradient, nhưng cách này tốn bộ nhớ. Nhóm đã thử GRPO trên toàn bộ trọng số của mô hình 1,5 tỉ tham số, và card 16 GB không đủ bộ nhớ ở cả hai cấu hình đã thử.

Thứ nhóm có là hai máy cá nhân khác loại GPU, khác hệ điều hành, nối với nhau qua Wi-Fi. Vậy có cách nào để hai máy này cùng làm việc không?

## 3. Evolution Strategies (ES): test small steps, then climb

[1:45 – 3:00, 75 giây]

Cách nhóm chọn là Evolution Strategies, gọi tắt là ES. Thầy cô có thể hình dung một người leo đồi trong sương mù. Chỗ đang đứng là mô hình hiện tại, độ cao là điểm số. Người này không thấy đỉnh và cũng không biết độ dốc.

Ở hình thứ nhất, họ bước thử vài chỗ xung quanh và ghi lại độ cao. Tam giác cam là chỗ cao, tam giác xanh là chỗ thấp. Mỗi chỗ thử là một biến thể, tức là mô hình hiện tại cộng thêm một chút nhiễu ngẫu nhiên.

Ở hình thứ hai, họ bước thật một bước về phía các chỗ cao. Làm đi làm lại, họ lên gần đến đỉnh như hình thứ ba. Mỗi vòng thử rồi bước như vậy gọi là một thế hệ.

Điểm quan trọng là mỗi lần thử chỉ cần cho mô hình trả lời câu hỏi, không cần lưu gradient, nên tốn ít bộ nhớ hơn. Thuật toán này là của các nghiên cứu trước. Phần của nhóm là làm cho nó chạy tốt trên nhiều máy khác loại.

## 4. The model moves towards the better candidate

[3:00 – 3:50, 50 giây] CÓ THỂ BỎ KHI CHỈ CÓ 20 PHÚT.

Đây là ví dụ tính tay với mô hình chỉ có một trọng số bằng 1. Biến thể thứ nhất cộng nhiễu, trọng số thành 1,1 và đúng ba trên bốn câu. Biến thể thứ hai trừ đi, trọng số thành 0,9 và chỉ đúng một câu. Điểm cao hơn trung bình thì hệ số là cộng 1, thấp hơn thì trừ 1. Kết quả là trọng số mới bằng 1,02, dịch về phía biến thể tốt hơn.

Ví dụ này cho thấy vì sao ES dễ chia cho nhiều máy. Mỗi biến thể chỉ cần một hạt giống để tạo lại nhiễu, chỉ trả về một điểm số, và không phụ thuộc biến thể khác.

## 5. The existing program expects one server, not mixed PCs

[3:50 – 5:00, 70 giây]

Đã có chương trình làm ES cho mô hình ngôn ngữ, tên là ES at Scale, của Qiu và cộng sự. Nhóm dùng chương trình này làm mốc so sánh. Nó được viết cho một máy chủ Linux có nhiều GPU nối với nhau bằng đường truyền nhanh. Khi đem sang các máy cá nhân, chúng em gặp bốn vấn đề.

Một là đường truyền chậm. Sau mỗi thế hệ, nó gửi lại toàn bộ trọng số, 988 MB, mất hơn sáu phút qua Wi-Fi. Hai là tốc độ không đều. Card 5070 Ti xong một biến thể trong 3 đến 4 giây, card 3060 cần 9 đến 12 giây, nên máy nhanh phải ngồi chờ.

Ba là phép tính khác nhau. Cùng một hạt giống, hai loại GPU lại tạo ra hai dãy số ngẫu nhiên khác nhau. Và bốn là máy có thể rời đi: máy cá nhân có thể bị tắt ngay khi đang làm dở việc. Bốn vấn đề này dẫn đến bốn phần thiết kế ở sau.

## 6. Faster training, tiny updates, more puzzles solved

[5:00 – 5:45, 45 giây]

Trước khi đi vào thiết kế, xin nêu ngay ba kết quả chính. Đây là ba phép đo riêng.

Thứ nhất, trên hai máy nối qua Wi-Fi, một thế hệ mất khoảng 67 giây thay vì trung bình 494 giây, tức nhanh hơn khoảng bảy lần. Thứ hai, dữ liệu để các máy có cùng mô hình giảm từ 988 MB xuống 1,9 KB mỗi thế hệ. Thứ ba, hệ thống thật sự huấn luyện được mô hình: trên 250 câu Countdown không dùng khi huấn luyện, số câu đúng tăng từ 4 lên 31.

Bây giờ chúng em giải thích vì sao làm được như vậy.

## 7. The lab manages, the coordinator trains

[5:45 – 6:55, 70 giây]

Hệ thống chia làm hai phần. Phần trên là quản lý. Người nghiên cứu gửi thí nghiệm từ notebook. Lab Server giữ tài khoản, danh sách máy, hàng đợi và các mô hình đã lưu. Nó chỉ cần CPU nên có thể đặt trên một máy cũ. Trang web dùng để theo dõi, tạm dừng hoặc hủy.

Phần dưới là huấn luyện. Với mỗi lần chạy, một máy GPU làm coordinator, tức bộ điều phối. Nó giao việc, chấm câu trả lời, giữ sổ cái và quyết định bước cập nhật. Các máy còn lại là worker. Một máy cũng có thể làm cả hai vai nếu đủ bộ nhớ.

Thầy cô để ý chiều mũi tên. Worker luôn là bên chủ động hỏi việc, còn chương trình agent trên mỗi máy chủ động hỏi lab. Không có gì gọi ngược vào máy cá nhân, nên máy sau bộ định tuyến gia đình vẫn tham gia được mà không cần mở cổng.

## 8. Only seeds, answers and one small record travel

[6:55 – 8:00, 65 giây]

Đây là một thế hệ, gồm sáu bước. Bước một, coordinator lập danh sách hạt giống, mỗi biến thể một số. Bước hai, worker nào rảnh thì hỏi việc và nhận một hạt giống. Bước ba, worker tự tạo nhiễu từ hạt giống đó và cộng vào mô hình. Bước bốn, nó trả lời cả lô câu hỏi rồi gửi văn bản về.

Bước năm, coordinator chấm điểm và tính cho mỗi hạt giống một hệ số. Bước sáu, coordinator gửi một bản ghi nhỏ. Coordinator và mọi worker cùng tự tính ra mô hình mới rồi so mã băm.

Như vậy trong cả vòng lặp, thứ đi qua mạng chỉ là hạt giống, câu trả lời và một bản ghi khoảng 1,9 KB. Trọng số không đi qua mạng.

## 9. Send the recipe for the change, not the changed model

[8:00 – 9:10, 70 giây]

Đây là ý tưởng quan trọng nhất của đề tài. Cách cũ ở hàng trên: một GPU tính xong mô hình mới rồi gửi cả 988 MB cho máy khác, thế hệ nào cũng gửi.

HeteroES làm khác. Thay vì gửi món ăn đã nấu, chúng em gửi công thức. Mọi máy đều đã có mô hình hiện tại. Bước cập nhật chỉ còn cần danh sách hạt giống, hệ số của từng hạt giống và tốc độ học. Gom lại chỉ khoảng 1,9 KB, và không lớn lên khi mô hình lớn hơn. Mỗi máy nhận bản ghi rồi tự tính ra mô hình mới.

Làm sao biết hai máy tính giống nhau? Mỗi máy tính mã băm SHA-256 của toàn bộ trọng số. Chỉ cần lệch một bit, mã băm sẽ khác và máy đó không được nhận việc tiếp.

Cách này còn có thêm một lợi ích: máy vắng ba thế hệ chỉ cần tải ba bản ghi là đuổi kịp.

## 10. The same seed must give the same noise on every GPU

[9:10 – 10:10, 60 giây] CÓ THỂ BỎ KHI CHỈ CÓ 20 PHÚT.

Cách vừa rồi chỉ đúng khi cùng một hạt giống cho cùng một nhiễu ở mọi máy. Hàm ngẫu nhiên có sẵn trên GPU không bảo đảm điều này. Vì vậy HeteroES tự tạo nhiễu theo chuỗi bước ở trên. Ví dụ hạt giống 11 cho ra số nguyên 259 triệu, rồi tra bảng thành 0,152. Tất cả đều là phép tính số nguyên và tra bảng, không có làm tròn, nên máy nào cũng ra đúng số đó.

Ngoài ra có ba quy tắc. Cộng theo thứ tự cố định, vì đổi thứ tự cộng số thực có thể đổi kết quả. Khôi phục mô hình từ bản sao thay vì trừ nhiễu. Và hệ số chỉ tính một lần ở coordinator. Nhóm đã kiểm tra trên ba loại GPU với sáu mô hình, mã băm trùng ở mọi bước.

## 11. Idle GPUs ask for work instead of taking turns

[10:10 – 11:10, 60 giây]

Phần tiếp theo là chia việc. Giả sử có tám việc và card chậm mất gấp ba lần thời gian. Nếu chia theo lượt như hình trên, sau mỗi việc card nhanh phải chờ card chậm, và tám việc xong ở thời điểm 12.

HeteroES để máy rảnh tự hỏi việc. Card nhanh làm sáu việc, card chậm làm hai việc, tất cả xong ở thời điểm 6. Không ai phải khai báo tốc độ, hệ thống tự đo trong lúc chạy.

Còn một trường hợp dễ bị chậm: card chậm nhận đúng việc cuối cùng, và mọi máy phải chờ nó. Vì vậy khi gần hết việc, coordinator ước lượng: nếu các máy khác làm xong phần còn lại sớm hơn, card chậm sẽ không nhận thêm.

## 12. A lost task is given out again, but counted only once

[11:10 – 12:15, 65 giây]

Vấn đề thứ tư là máy có thể biến mất. HeteroES xem mỗi biến thể là một việc có ba trạng thái. Ban đầu nó đang chờ, với hạt giống đã định trước. Khi worker hỏi, nó được giữ việc trong 60 giây, kèm một mã bí mật. Worker báo "đang làm" mỗi 20 giây để gia hạn. Khi câu trả lời về, kết quả được ghi vào sổ cái, mỗi biến thể đúng một dòng.

Nếu máy mất kết nối, quyền giữ việc hết hạn và biến thể quay lại trạng thái chờ để máy khác làm. Lỗi của máy không bao giờ bị ghi thành điểm 0, vì như vậy thuật toán sẽ hiểu nhầm là biến thể đó trả lời kém. Hạt giống không đổi, nên máy làm lại vẫn làm đúng bài toán cũ.

Chính coordinator cũng có thể dừng đột ngột. Nó luôn ghi bản ghi trước rồi mới sửa mô hình, nên khi bật lại, nó biết phải làm tiếp từ đâu.

## 13. HeteroES edits the weights inside vLLM

[12:15 – 13:15, 60 giây] CÓ THỂ BỎ KHI CHỈ CÓ 20 PHÚT.

Để sinh câu trả lời nhanh, HeteroES dùng vLLM. Nhưng vLLM được làm cho mô hình cố định, còn ES đổi trọng số liên tục. Cách đơn giản là giữ hai bản mô hình rồi chép qua chép lại, tốn bộ nhớ và thời gian. Nhóm cho HeteroES sửa thẳng trên vùng nhớ của vLLM, nên chỉ có một bản.

Bảng bên phải phân biệt hai chuyện. Trọng số thì luôn giống nhau từng bit ở mọi máy. Còn câu trả lời thì tùy bộ suy luận. Với vLLM, hai loại GPU có thể viết hơi khác nhau. Khi cần chạy lại ra đúng kết quả cũ, có thể chọn bộ nghiêm ngặt, đổi lại là chậm hơn. Mặc định vẫn là vLLM.

## 14. Demo: from a notebook to a trained model

[13:15 – 16:15, 180 giây]

Sau đây là phần demo. Clip dài 2 phút 35 giây, không có tiếng, chúng em sẽ nói theo hình. [Bấm vào khung hình để phát.]

[0:00] Bài toán là Countdown. Trong notebook, người dùng khai báo câu hỏi và cách chấm, rồi thử cách chấm trên vài câu mẫu trước khi dùng GPU. Biểu thức đúng được 1 điểm, đúng định dạng nhưng sai được 0,1 điểm.

[0:33] Tiếp theo là chọn số biến thể, số thế hệ, máy làm coordinator và máy làm worker. Trong clip, lệnh gửi chỉ được cho xem, không chạy GPU thật.

[1:10] Đây là trang web của lab. Lần chạy trên trang này dùng dữ liệu thử để minh họa giao diện: tiến độ, điểm từng thế hệ, máy nào làm biến thể nào.

[1:36] Từ đây là kết quả của một lần chạy thật đã hoàn thành. Ở 100 thế hệ cuối có bốn GPU cùng làm. Hai card 3060 chấm 531 trên 3.200 biến thể. Số câu đúng trên tập kiểm tra tăng từ 4 lên 31.

[2:16] Cuối cùng, một mô hình đã lưu có thể dùng làm điểm bắt đầu cho lần chạy mới.

[Nếu clip không phát: mở HeteroES-Demo.mp4, hoặc chuyển đến slide dự phòng "Demo in pictures".]

## 15. HeteroES is about seven times faster over Wi-Fi

[16:15 – 17:30, 75 giây]

Bây giờ là phần kết quả. Phép đo đầu tiên đúng với tình huống của đề tài: một máy 5070 Ti và một máy 3060 nối qua Wi-Fi. Để ES at Scale chạy được trên hai máy, nhóm chỉ sửa hai địa chỉ mạng, phần còn lại giữ nguyên.

Hai thanh trên là ES at Scale. Phần xám là gửi trọng số, hơn 360 giây, chiếm khoảng 71%. Phần cam là card nhanh ngồi chờ card chậm, gần 20%. Phần tính toán có ích chỉ khoảng 10%. Hai thanh xanh ngọc là cả một thế hệ của HeteroES, 67 và 65 giây.

Tính trên mọi lần đo, ES at Scale mất 438 đến 567 giây, HeteroES mất 65 đến 68 giây, nhanh hơn khoảng bảy lần. Chúng em cũng nói rõ: hai hệ thống dùng hai phiên bản vLLM khác nhau, nên một phần chênh lệch đến từ thư viện. Nhưng chỉ riêng việc gửi trọng số đã lâu hơn năm lần cả một thế hệ của HeteroES.

## 16. A weaker GPU can slow you down or speed you up

[17:30 – 18:40, 70 giây]

Quay lại câu hỏi ban đầu: thêm một card yếu hơn thì có đáng không? Biểu đồ bên trái cho thấy cùng một card 3060 nhưng hai kết quả trái ngược. Với ES at Scale, thời gian tăng từ 104 lên trung bình 494 giây, chậm đi 4,7 lần. Với HeteroES, thời gian giảm từ 83,5 xuống 66,1 giây, nhanh hơn 1,26 lần.

Bên phải là cách HeteroES chia 30 biến thể mỗi thế hệ. Card 3060 làm 4, 8 rồi 7 biến thể, tổng cộng 19 trên 90, khoảng 21%. Thời gian giảm 20,8%. Nghĩa là gần như toàn bộ công sức của card yếu đã thành thời gian tiết kiệm được.

Điều này không có nghĩa ES at Scale viết kém. Trên máy chủ có các GPU giống nhau, nó nhanh hơn 1,8 lần khi dùng hai GPU. Khác biệt đến từ việc đem nó sang máy khác loại nối qua mạng.

## 17. Four GPUs, three environments, one identical model

[18:40 – 19:35, 55 giây] CÓ THỂ BỎ KHI CHỈ CÓ 20 PHÚT.

Tiếp theo nhóm ghép dần đến bốn GPU: một máy Linux tại chỗ, một máy Windows, một máy chạy Linux trong Windows tức WSL2, và một máy thuê qua Internet. Phép đo này dùng bộ suy luận nghiêm ngặt, vì Windows không chạy được vLLM, và vì nhóm muốn so mã băm.

Mỗi máy thêm vào đều giúp giảm thời gian. Với bốn GPU, thời gian giảm từ 386 xuống 213 và 190 giây, nhanh hơn khoảng 1,8 đến 2 lần.

Điều nhóm thấy đáng chú ý hơn là mã băm của mô hình sau thế hệ đầu trùng nhau ở cả bốn cấu hình. Một máy hay bốn máy, Linux hay Windows, mô hình vẫn giống nhau từng bit.

## 18. Strict decoding: more GPUs, still the same model

[19:35 – 20:30, 55 giây] CÓ THỂ BỎ KHI CHỈ CÓ 20 PHÚT.

Trong phòng lab, số GPU rảnh mỗi ngày một khác. Vậy chạy lại cùng thí nghiệm với số GPU khác thì kết quả có giữ nguyên không? Nhóm thử trên máy chủ có bốn card 5070 Ti giống nhau.

Mỗi chấm là điểm của một biến thể, chấm cam là điểm đã thay đổi. Với ES at Scale, giữ nguyên một GPU thì lặp lại được. Nhưng đổi sang hai hay bốn GPU thì 28 đến 30 trên 30 điểm đều khác. HeteroES với bộ nghiêm ngặt cho cùng một mô hình. Với vLLM, các máy vẫn chung một mô hình trong lần chạy, nhưng chạy lại có thể khác. Bảng này nói về khả năng lặp lại, không nói hệ thống nào học tốt hơn.

## 19. A machine dropped out, yet no result was lost

[20:30 – 21:30, 60 giây]

Đây là một lần mất kết nối thật, vẽ lại từ sổ cái. Nhóm cố ý ngắt card 3060 ngay khi nó vừa nhận một việc, là khung đứt nét màu cam. Card 5070 Ti vẫn làm tiếp các việc khác. Sau 60 giây không có tín hiệu, việc bị bỏ dở được giao lại và xong sau 1,1 giây, là vạch cam ở hàng trên.

Sau đó card 3060 quay lại, tự dựng lại mô hình hiện tại rồi làm thêm sáu việc. Cả lần chạy có 60 biến thể, 61 lần giao việc và đúng 60 kết quả được tính. Không mất và không tính hai lần. Phần chậm nhất là 60 giây chờ, và thời hạn này có thể đặt ngắn hơn.

## 20. Trained models solve more unseen questions

[21:30 – 22:50, 80 giây]

Cuối cùng, hệ thống có thật sự huấn luyện được mô hình không? Nhóm chạy năm thí nghiệm trên ba bài toán. Cột xám là mô hình gốc, cột xanh ngọc là sau huấn luyện, đo trên câu hỏi không dùng khi huấn luyện. Cả năm đều tăng có ý nghĩa thống kê.

Với Countdown, mô hình 1,5 tỉ tham số tăng từ 4 lên 31 trên 250 câu, trong đó 100 thế hệ cuối chạy trên hai loại GPU. Tỉ lệ 12% cho thấy bài này vẫn khó với mô hình nhỏ. Với phép nhân, số câu đúng tăng từ 95 lên 186 trên 300 câu chỉ trong khoảng 15 phút trên một GPU. Một phần tiến bộ là học trả lời đúng định dạng.

Riêng GSM8K có dấu sao, vì cần đọc cẩn thận. Mô hình chủ yếu học cách trả lời gọn để không bị hết giới hạn độ dài. Nếu chỉ xét các câu đã viết xong thì tỉ lệ đúng gần như không đổi. Vì vậy nhóm không nói rằng mô hình suy luận tốt hơn ở bài này.

## 21. HeteroES fits mixed PCs; some questions are still open

[22:50 – 23:45, 55 giây]

Từ các kết quả này, nhóm rút ra cách chọn. Nếu có vài máy cá nhân khác loại nối qua Wi-Fi, nên dùng HeteroES với vLLM. Nếu cần chạy lại ra đúng mô hình cũ, dùng bộ nghiêm ngặt. Nếu có một máy chủ với các GPU giống nhau, nên đo thử cả hai hệ thống.

Nhóm cũng nói rõ những gì chưa đo. Chúng em chưa đo HeteroES với vLLM trên bốn GPU giống nhau, nên không kết luận bên nào nhanh hơn ở trường hợp đó. Mỗi thí nghiệm huấn luyện mới chạy với một bộ hạt giống. Mô hình còn nhỏ, vì mỗi máy phải chứa trọn mô hình. Và chưa đo điện năng.

## 22. A weaker GPU helps once weights stay off the network

[23:45 – 24:35, 50 giây]

Để kết lại, xin trả lời ba câu hỏi của đề tài. Có nhanh hơn không? Trên hai máy khác loại qua Wi-Fi, một thế hệ mất 65 đến 68 giây thay vì 438 đến 567 giây, và thêm card 3060 giảm 20,8% thời gian. Có còn đúng không? Khi một máy mất kết nối, cả 60 kết quả vẫn được tính đúng một lần, và mọi máy giữ cùng một mô hình. Có học được không? Có, từ 4 lên 31 câu Countdown và từ 95 lên 186 câu nhân.

Vậy một GPU yếu vẫn giúp được GPU mạnh, miễn là không phải gửi trọng số qua mạng. Chúng em xin cảm ơn và mong nhận được câu hỏi của quý thầy cô.

## Slide dự phòng

## 23. Four checks happen before any GPU starts working

DỰ PHÒNG. Chỉ mở khi được hỏi.

Dùng khi được hỏi: lab làm gì trước khi gửi việc xuống máy GPU?

Thí nghiệm được gửi từ notebook hoặc chương trình Python, không tạo trên trang web. Lab kiểm tra bốn lần: khi nhận tệp, khi nhận cấu hình, khi xếp hàng và ngay trước khi chạy. Sau đó lab tạo bản phân công, giữ chỗ GPU và ghi lệnh trong cùng một giao dịch. Lab không gọi xuống máy; agent tự hỏi và nhận lệnh.

Về mã băm: khi mô hình được tải lên, lab so mã băm từng tệp. Từng máy GPU so lại mô hình và dữ liệu của mình với mã trong cấu hình. Worker so mã cấu hình huấn luyện với coordinator khi khởi động và trước mỗi lần hỏi việc. Không có bước so mã cấu hình giữa coordinator và lab.

## 24. After a crash, the ledger says where to resume

DỰ PHÒNG. Chỉ mở khi được hỏi.

Dùng khi được hỏi: nếu chính coordinator bị dừng thì sao?

Bản ghi cập nhật luôn được ghi vào sổ cái trước khi sửa mô hình. Khi bật lại, coordinator xem sổ cái đã có gì để biết nó dừng ở đâu. Nó luôn bắt đầu từ một mô hình đã lưu đầy đủ, không dùng mô hình đang sửa dở. Cập nhật lại cho ra cùng kết quả nên không sợ áp dụng hai lần.

Coordinator được tự khởi động lại một lần. Nếu dừng lần thứ hai, lần chạy được đánh dấu là lỗi. Nếu cả máy hỏng, dùng điểm lưu gần nhất trên lab, mặc định lưu mỗi 10 thế hệ.

## 25. Every unusual case has one defined outcome

DỰ PHÒNG. Chỉ mở khi được hỏi.

Dùng khi được hỏi về lỗi khác ngoài mất kết nối.

Điểm đáng giải thích là kết quả đến muộn. Nếu biến thể chưa giao cho ai khác, kết quả muộn vẫn được nhận, vì hạt giống và mô hình không đổi nên kết quả vẫn đúng. Chỉ từ chối khi đã giao cho máy khác.

Dòng "5 phút": nếu cả lần chạy không có tiến triển nào trong 5 phút, ví dụ mọi worker đều tắt, coordinator dừng lại và báo lỗi để người dùng kiểm tra.

## 26. How we ran ES at Scale on two machines

DỰ PHÒNG. Chỉ mở khi được hỏi.

Dùng khi được hỏi: so sánh với ES at Scale có công bằng không?

Bản gốc viết cho một máy chủ nên không tự chạy được trên hai máy. Nhóm chỉ sửa hai địa chỉ mạng, và thêm lệnh ghi thời gian ở đợt đo chi tiết. Điểm của 15 biến thể trên 5070 Ti trùng hoàn toàn với lần chạy trên máy chủ, nên việc sửa không làm sai chương trình.

Hai điểm khác nhau cần nói rõ: phiên bản vLLM khác nhau và kiểu số khác nhau. Trên một GPU, ES at Scale mất 104 giây, HeteroES mất 83,5 giây. Nhóm không có kết luận cho trường hợp bốn GPU giống nhau vì chưa đo HeteroES với vLLM ở đó.

## 27. Setup of the speed measurements

DỰ PHÒNG. Chỉ mở khi được hỏi.

Dùng khi được hỏi về cấu hình đo.

Một thế hệ của phép đo tốc độ có 30 biến thể, mỗi biến thể trả lời 200 câu, mỗi câu tối đa 512 từ. Các thí nghiệm huấn luyện dùng 32 biến thể và 32 câu. Thế hệ đầu có thời gian khởi động nên khi so tốc độ vLLM, nhóm dùng các thế hệ sau.

## 28. Countdown: validation score rose from 0.097 to 0.201

DỰ PHÒNG. Chỉ mở khi được hỏi.

Dùng khi được hỏi về quá trình học của Countdown.

Đây là điểm trên tập kiểm định, khác với tập kiểm tra. Điểm này gồm cả 0,1 điểm cho câu đúng định dạng, nên nó tăng không có nghĩa là số câu đúng tăng tương ứng. Thực tế số câu đúng hoàn toàn trên tập kiểm tra đã là 31 từ khoảng thế hệ 110 và không tăng thêm ở 100 thế hệ sau.

## 29. Gains and losses on the same test questions

DỰ PHÒNG. Chỉ mở khi được hỏi.

Dùng khi được hỏi kết quả học có phải do ngẫu nhiên không.

Nhóm so trên cùng các câu hỏi: bao nhiêu câu từ sai thành đúng và bao nhiêu câu từ đúng thành sai, rồi dùng kiểm định McNemar. Giá trị p lớn nhất là 0,00007. Tuy vậy mỗi thí nghiệm chỉ chạy với một bộ hạt giống, nên chưa biết kết quả dao động bao nhiêu khi đổi hạt giống.

Nhóm cũng báo cáo trường hợp không thành công: SmolLM2-360M đúng 0 trên 300 câu cả trước và sau.

## 30. Three decoders, chosen for speed or for exact re-runs

DỰ PHÒNG. Chỉ mở khi được hỏi.

Dùng khi được hỏi vì sao hai GPU trả lời khác nhau, hoặc bộ nghiêm ngặt để làm gì.

Ví dụ máy chỉ giữ hai chữ số. Cộng 100 với âm 100 trước rồi cộng 0,4 thì được 0,4. Nhưng cộng âm 100 với 0,4 trước thì bị làm tròn về âm 100, và kết quả là 0. Hai GPU chia phép cộng dài theo cách khác nhau nên có thể lệch ở bit cuối, và đôi khi chọn từ khác.

Bộ nghiêm ngặt cố định thứ tự cộng nên mọi GPU cho cùng câu trả lời. Nó chậm hơn và hỗ trợ ít mô hình, nên chỉ dùng khi cần đối chiếu.

## 31. Subtracting noise does not restore the model in BF16

DỰ PHÒNG. Chỉ mở khi được hỏi.

Dùng khi được hỏi vì sao không trừ nhiễu để quay về mô hình cũ.

Số 16 bit phải làm tròn. Cộng nhiễu rồi trừ lại không trở về đúng giá trị ban đầu. Sau một biến thể đã có 8,44% trọng số lệch, sau 30 biến thể là 50,57%. Mỗi lệch rất nhỏ và nhóm không kết luận rằng nó làm ES at Scale học kém. Nhưng hai máy chấm số biến thể khác nhau sẽ có hai mô hình khác nhau, nên phải gửi lại trọng số. HeteroES chép lại từ bản sao nên không gặp vấn đề này.

## 32. Related work moves weights, or does not train with ES

DỰ PHÒNG. Chỉ mở khi được hỏi.

Dùng khi được hỏi: điểm mới là gì, phần nào là của nhóm?

Phần kế thừa: thuật toán ES, vLLM, quyền giữ việc có thời hạn và cách ghi trước khi sửa. Phần của nhóm: đồng bộ mà không gửi trọng số với mô hình giống nhau từng bit, chia việc cho GPU khác tốc độ, sửa trọng số ngay trong vLLM, và một hệ thống dùng được. Ý tưởng chia sẻ hạt giống đã có từ Salimans và cộng sự; nhóm làm cho nó đúng từng bit trên các GPU khác loại.

## 33. Demo in pictures, if the clip does not play

DỰ PHÒNG. Chỉ mở khi được hỏi.

Dùng khi clip không phát được. Bốn hình theo thứ tự: thử cách chấm trong notebook, chọn cấu hình, theo dõi trên trang web (dữ liệu thử), và kết quả của lần chạy thật đã hoàn thành.

## 34. Main sources

DỰ PHÒNG. Chỉ mở khi được hỏi.

Danh mục đầy đủ nằm trong báo cáo.
