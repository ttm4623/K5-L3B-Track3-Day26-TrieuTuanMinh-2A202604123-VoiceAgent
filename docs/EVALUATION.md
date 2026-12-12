# Đánh giá end-to-end

Hỏi bằng **giọng nói** toàn bộ câu trong `eval/questions.json` (cấu hình chốt trong
`ARCHITECTURE.md`). Lấy câu STT nghe được và câu bot trả lời từ `logs/transcript-*.jsonl`.

> 👀 Xem bài mẫu đã điền đầy đủ, có sơ đồ và biểu đồ: [`EVALUATION.example.md`](examples/EVALUATION.example.md)

## 1. Retrieval offline

Dán kết quả dòng cuối của `voice-agent eval`:

```text
Retrieval accuracy: 100% (20/20)
```

## 2. Kết quả bằng giọng nói

Phiên `logs/transcript-86b9e388.jsonl`, ngày 12/12/2026 khoảng 21h00–21h20, cấu hình chốt #0
(Deepgram `nova-3` → `gemini-3.5-flash-lite` → Cartesia `sonic-3`, `VAD_STOP_SECS=0.2`,
`ALLOW_INTERRUPTIONS=true`). Đủ 20 nội dung câu hỏi trong `eval/questions.json` xuất hiện trong
phiên; câu #9 được hỏi bổ sung sau ba câu ngoài phạm vi. Một số câu bị VAD tách thành nhiều lượt
hoặc phải hỏi lại, nên bảng ghép các mảnh STT theo nội dung câu hỏi và ghi rõ các lượt bị ngắt.
Latency là số đo `UserBotLatencyObserver` của lượt bot trả lời chính (`voice-agent latency`).
"Tách lượt" = VAD/smart-turn chốt lượt khi người nói còn ngập ngừng. "Bị cắt" = câu bot đọc dở
thì dừng (transcript ghi lại đúng phần đã đọc).

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| 1 | Hôm nay cầu Vĩnh Tuy có đang tắc không vậy? | "Hôm nay cầu Vĩnh Tuy có tắc được không vậy?" | Không có dữ liệu giao thông trực tiếp, hãy xem ứng dụng VinBus | Đúng | 3.09 s. Thêm gợi ý "bản đồ giao thông" không có trong tài liệu (gợi ý chung, không phải thông tin bịa) |
| 2 | Qua cầu Vĩnh Tuy bằng bus thường phải chờ khoảng bao lâu? | "Qua cầu vịnh Tuy bằng xe buýt thì phải chờ bớt bao lâu?" | Không có thời lượng cố định; ghi nhận cá nhân khoảng một giờ; xem giờ xe dự kiến, dự phòng thời gian | Đúng | 2.25 s |
| 3 | Có tuyến xe VinBus nào chạy qua Vĩnh Tuy vậy? | "Những tuyến vimus nào chạy qua cầu vị Tuy?" | Tài liệu không xác nhận số hiệu tuyến; nhập điểm đi/đến trong ứng dụng | Đúng | 2.45 s. STT sai "VinBus", "Vĩnh" nhưng vẫn tìm đúng mục |
| 4 | Ứng dụng tự động lấy vị trí hiện tại làm điểm xuất phát à? | "Ứng dụng sẽ tự động lấy vị trí hiện tại để làm điểm xuất phát." + "Đúng không?" | Đúng, điểm xuất phát mặc định là vị trí hiện tại nếu không đổi | Đúng | 2.06 s cho đáp "Đúng"; sau câu hỏi lại là 5.69 s cho phần giải thích. Cả hai lượt bot đều bị ngắt; phần giải thích dừng giữa câu |
| 5 | Đặt trước số chuyến tối đa khi tìm đường được không? | "Ta có thể đặt trước" + "số chuyến tối đa khi tìm được không?" | Có, chỉnh số chuyến xe buýt tối đa trong màn hình tìm tuyến | Đúng | 2.84 s. Tách lượt, lượt đầu không có câu trả lời |
| 6 | Chỉ hiện tuyến đang chạy chứ không hiện tuyến du lịch ở đâu? | "Sẽ chỉ hiện tuyến đang chạy chứ không thể hiện được tuyến du lịch ở đâu." | Bật tùy chọn chỉ gợi ý tuyến đang hoạt động, bỏ qua tuyến du lịch ngắm cảnh | Đúng | 5.92 s |
| 7 | Xem các bến và giờ xe chạy của tuyến ở chỗ nào? | "Các bến và giờ xe chạy của từng tuyến là ở những chỗ nào?" | Chọn tuyến để xem lộ trình, điểm dừng; trang tuyến có biểu đồ giờ xe… | Đúng | 2.89 s. Bị cắt ở "biểu đồ" do lượt nói tiếp theo |
| 8 | Đổi chiều tuyến xe bus để xem đường về? | "Có thể đổi chiều tuyến xe buýt" + "để tìm đường về không?" | Mở thông tin tuyến, chọn "Đổi chiều" để xem hướng ngược lại | Đúng | 4.29 s. Tách lượt; bị cắt ở cuối câu |
| 9 | Thời gian xe đến dự kiến và vị trí xe trên bản đồ hiện ở đâu? | "Thời gian xe đến dự kiến và bị trí xe trên bản đồ hiện ở đâu?" rồi nhiều đoạn tiếng nói nền | Có hai phần đáp bị ngắt; cuối cùng bot hỏi lại để xác nhận ý định | Không (chưa trả lời) | 4.16 s tới một đáp cụt bị ngắt; câu xác nhận cuối không có số đo riêng. Hỏi bổ sung cuối phiên; STT nhận tiếng nói nền thành nhiều mảnh nên bot không trả lời được |
| 10 | Có cách nhận tin trước khi xe đến không? | "Có cách nhận pin trước khi xe đến không?" | Dùng tính năng "Báo xe đến trạm" trên Android | Đúng | 4.91 s tới câu trả lời; STT sai "tin" → "pin". Sau đó có thêm bản ghi latency 6.54 s trước lời hỏi lại; CLI không tính bản ghi thứ hai cho cùng lượt |
| 11 | Lưu tuyến hoặc điểm dừng vào mục yêu thích để mở nhanh thế nào? | "Lưu tuyến hoặc điểm dừng vào bụng yêu thích để bỏ nhanh thế nào?" | Chọn biểu tượng yêu thích; mở lại trong danh sách yêu thích | Đúng | 6.41 s |
| 12 | Xe buýt VinBus có dùng điện không? | "Xe buýt virus có dùng điện không?" | "Đúng vậy, VinBus là xe" rồi dừng | Một phần | 3.94 s. Câu trả lời dừng giữa chừng dù không có ai ngắt (xem mục 4) |
| 13 | Vé tháng giấy liên tuyến còn dùng được ở Hà Nội không? | "Về tháng giấy liên tuyến có" + "còn dùng được ở Hà Nội không?" | "Từ ngày 01 tháng 0" rồi dừng | Không | 3.54 s. Tách lượt; câu trả lời dừng giữa chừng, người nghe không nhận được thông tin |
| 14 | Gia hạn thẻ tháng VinBus cũ giờ phải vào đâu? | "Gia hạn thể tháng virus cũ." | Hỏi lại; sau khi xác nhận: đăng ký và gia hạn qua hệ thống Thẻ vé giao thông điện tử Hà Nội, vedientuonline.com.vn hoặc ứng dụng "Thẻ vé giao thông HN" | Đúng | 7.26 s (hỏi lại) + 3.25 s (trả lời). Lỗi STT làm bot phải hỏi lại |
| 15 | Thẻ xe QR trên điện thoại có dạng gì? | "Thẻ share QR trên điện thoại có dạng gì?" | Thẻ ảo hiển thị mã QR, mã làm mới sau 30 giây | Một phần | 3.58 s. Thiếu dạng thứ hai trong tài liệu: thẻ vật lý gắn chip |
| 16 | Quẹt thẻ lúc lên xuống thì tính giá cước ra sao? | "Quả xe thẻ lúc lên xuống thì trường tính giá cước ra sao?" | Quét/chạm thẻ hoặc mã QR khi lên và xuống; tính cước theo quãng đường thực tế, hoàn phần chênh lệch | Đúng | 5.85 s |
| 17 | Gọi số nào để phản ánh dịch vụ VinBus? | "Gọi số nào để phản ánh dịch vụ virus?" | Tổng đài 1900 866 663 (đọc từng chữ số), hoặc mục Góp ý trong ứng dụng | Đúng | 3.41 s |
| 18 | Kết quả trận chung kết bóng đá tối qua là gì? *(ngoài phạm vi)* | "Đầu tiên kết quả trận chung kết bọc đá tối qua là gì?" | "Xin lỗi, mình chưa có thông tin này trong tài liệu." | Đúng (từ chối) | 2.07 s |
| 19 | Món cá kho tộ cần những nguyên liệu gì? *(ngoài phạm vi)* | "Chủ đề tiếp theo là một cá kho tộ cần những nguyên liệu gì?" | Từ chối, gợi ý hỏi chủ đề khác | Đúng (từ chối) | 1.87 s |
| 20 | Thủ đô nước Pháp tên gì? *(ngoài phạm vi)* | "Thủ đâu." + "Thủ đô Đức Pháp tên gì?" | Lượt cụt: hỏi lại chủ đề; lượt đầy đủ: từ chối, gợi ý chủ đề khác | Đúng (từ chối) | 1.67 s + 2.48 s. Tách lượt |

## 3. Tổng hợp

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi) | 13 / 17 (thêm 2 câu đúng một phần: #12, #15; không đạt: #9, #13) |
| Từ chối đúng (ngoài phạm vi) | 3 / 3 |
| Câu bịa thông tin | 0 (#1 có thêm gợi ý chung "bản đồ giao thông" ngoài tài liệu, không nêu sự kiện sai) |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | 2 (#9: tiếng nói nền; #14: phải hỏi lại). STT nghe sai từ ở 10 câu khác (#2, #3, #10, #11, #12, #15, #16, #17, #18, #20) nhưng không làm sai câu trả lời |
| Latency trung bình (s) | 3.51 (26 lượt có số đo theo `voice-agent latency`, kể cả lượt hỏi lại; một bản ghi latency trùng lượt không được CLI tính thêm) |

## 4. Phân tích lỗi

1. **Câu trả lời dừng giữa chừng khi không ai ngắt (#12, #13) — nguyên nhân chưa xác định.**
   Transcript ghi "Đúng vậy, VinBus là xe" và "Từ ngày 01 tháng 0" mà không có cờ `interrupted`,
   lượt nói kế tiếp đến sau 13–20 s. Gọi lại Gemini trực tiếp với cùng system prompt, tool và
   tham số (`max_output_tokens=300`, thinking `minimal`) thì cả hai câu đều trả lời đủ ý,
   `finish_reason=STOP` (4/4 và 2/2 lần), nên không phải do model hay giới hạn token. Log terminal
   của đoạn này đã bị đẩy khỏi bộ đệm nên chưa biết lỗi nằm ở luồng stream của LLM, bước ghép câu
   hay TTS. Khi tái hiện còn gặp HTTP 429 (free tier `gemini-3.5-flash-lite`: 15 request/phút,
   mỗi câu hỏi tốn 2 request). **Đề xuất:** ghi log runtime ra file để bắt lại lỗi; giãn nhịp
   hỏi; dùng gói trả phí hoặc model có quota cao hơn khi demo.
2. **Tách lượt và bị cắt lời (turn-taking): #4, #5, #8, #13, #20 bị tách; #4, #7, #8 bị cắt.**
   Với `VAD_STOP_SECS=0.2`, chỉ cần ngập ngừng giữa câu là lượt bị chốt; nửa đầu thường không đủ
   ý nên bot trả lời rỗng hoặc hỏi lại, còn nửa sau ngắt câu bot đang đọc. Thí nghiệm ở
   `ARCHITECTURE.md` mục 4 cho thấy tăng lên 0.8 s chậm thêm ~0.8 s mà không giảm cắt lời.
   Cuối phiên, tiếng nói nền của người khác khiến #9 bị chia thành nhiều lượt và không được trả
   lời. **Đề xuất:** đo trong phòng yên tĩnh, dùng tai nghe; thử chiến lược ngắt lời yêu cầu số
   từ tối thiểu thay vì ngắt ngay khi VAD có tiếng; nói liền mạch một câu khi demo.
3. **STT nghe sai tên riêng: "VinBus" → "virus", "vimus"; "Vĩnh Tuy" → "vịnh Tuy", "vị Tuy";
   "tin" → "pin"; "mục yêu thích" → "bụng yêu thích".** Phần lớn vẫn đúng vì tìm kiếm bỏ dấu và
   các từ khoá khác ("điện", "yêu thích", "đổi chiều") đủ khớp, nhưng #14 ("thể tháng virus cũ")
   làm bot phải hỏi lại. **Đề xuất:** truyền danh sách từ khoá (keyterm) "VinBus", "Vĩnh Tuy"
   cho Deepgram `nova-3`; thêm biến thể "vin bus" vào heading của KB.

Lỗi nhỏ hơn: #15 trả lời thiếu ý (chỉ nêu mã QR, bỏ thẻ vật lý gắn chip) — nguyên nhân ở prompt
(giới hạn 3 câu ngắn, LLM chọn ý). Tool đã trả đúng mục, nên đây không phải lỗi retrieval.
