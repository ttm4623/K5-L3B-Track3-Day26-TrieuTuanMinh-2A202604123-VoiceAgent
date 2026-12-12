# Voice Agent Architecture Record

Team cập nhật tài liệu này cùng source. Ghi quyết định kiểm chứng được (số liệu, file, lệnh),
không ghi API key. `voice-agent submission-check` fail nếu còn chữ `TODO`.

> 👀 Xem bài mẫu đã điền đầy đủ, có sơ đồ và biểu đồ: [`ARCHITECTURE.example.md`](docs/examples/ARCHITECTURE.example.md)

## 1. System overview

Mô tả luồng từ âm thanh người dùng đến âm thanh trả lời, gồm transport, VAD, STT, LLM, tool,
TTS và nơi ghi transcript. Sửa sơ đồ nếu bạn thay đổi pipeline.

```text
Mic ─► WebRTC (SmallWebRTC, localhost:7860) ─► Silero VAD + smart-turn ─► Deepgram nova-3 (STT)
                                                                              │
                                                                              ▼
                     knowledge/faq.md ◄── search_knowledge ◄──► Gemini (GoogleLLMService)
                                                                              │
Loa ◄── WebRTC ◄──────────────────────────────────────── Cartesia sonic-3 (TTS) ◄┘

Ghi log: logs/transcript-<session>.jsonl — cấu hình phiên (không có key), câu người dùng
(text STT), câu bot, cờ interrupted, latency mỗi lượt và phần chia nhỏ (UserBotLatencyObserver).
```

Domain: **giao thông công cộng quanh cầu Vĩnh Tuy (Hà Nội) với VinBus**. Người dùng mục tiêu là
người đi xe buýt qua khu vực cầu Vĩnh Tuy cần tra nhanh bằng giọng nói. Agent trả lời trong phạm
vi `knowledge/faq.md` (17 mục): tìm hành trình và tuyến trên ứng dụng VinBus, lộ trình/điểm dừng,
thời gian xe dự kiến và thông báo xe sắp đến, lưu tuyến yêu thích, xe buýt điện, vé tháng giấy và
vé điện tử, thanh toán vé lượt, kênh liên hệ VinBus, và một ghi nhận thời gian qua cầu. Agent
không có dữ liệu giao thông trực tiếp, không khẳng định tuyến cụ thể nào chắc chắn đi qua cầu, và
từ chối mọi câu ngoài phạm vi (giá vàng, bóng đá, nấu ăn…).

## 2. Thành phần và cấu hình chốt

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| STT | Deepgram `nova-3` | Tiếng Việt (`language=vi`) | Nhận dạng streaming cho hội thoại trực tiếp; TTFB của STT được theo dõi trong thí nghiệm mục 4. |
| LLM | Google Gemini `gemini-3.5-flash-lite` | `LLM_TEMPERATURE=0.3`, `LLM_MAX_TOKENS=300`; gọi `search_knowledge` trước câu trả lời kiến thức | `GoogleLLMService` hỗ trợ function calling để lấy nội dung từ knowledge base; chỉ trả lời dựa trên kết quả tool. |
| TTS | Cartesia `sonic-3` | Giọng `b1ef4710-125e-4304-923e-ec243fbe0f9c`, `TTS_SPEED=1.0`, `language=vi` (Cartesia không dùng `TTS_INSTRUCTIONS`, biến này chỉ áp dụng cho OpenAI TTS) | Tổng hợp câu trả lời thành tiếng Việt; TTFB TTS được theo dõi trong thí nghiệm mục 4. |
| VAD / turn-taking | Silero VAD và smart-turn của Pipecat | `VAD_STOP_SECS=0.2`, `VAD_CONFIDENCE=0.7`, `ALLOW_INTERRUPTIONS=true` | Dùng cấu hình baseline ưu tiên phản hồi nhanh và cho phép người dùng ngắt lời; mục 4 ghi nhận trade-off về cắt lượt. |
| Knowledge base | 17 mục; nguồn chính thức VinBus và một ghi nhận chuyến đi do người tạo cung cấp | `KB_TOP_K=3`, `KB_MIN_SCORE=0.2` | Ground câu trả lời về tuyến, điểm dừng và vé; không có dữ liệu giao thông trực tiếp. Mục 4 ghi nhận câu ngoài phạm vi có thể khớp nhầm ở ngưỡng hiện tại. |

## 3. Grounding và an toàn

- **System prompt** (`src/voice_agent/prompts.py`): luôn trả lời tiếng Việt; không markdown,
  emoji, bảng hay gạch đầu dòng vì câu trả lời được đọc thành tiếng; tối đa 3 câu ngắn; với mọi
  câu hỏi kiến thức **phải gọi `search_knowledge` trước** và chỉ dùng thông tin tool trả về; câu
  chào/cảm ơn/tạm biệt trả lời tự nhiên không cần tool; không nghe rõ hoặc câu mơ hồ thì hỏi lại.
- **Tool** (`src/voice_agent/tools.py`): tìm từ khoá có IDF, bỏ dấu tiếng Việt, lấy `KB_TOP_K=3`
  mục có điểm ≥ `KB_MIN_SCORE=0.2`. Kết quả luôn có `found`; khi `found=false` không trả nội dung
  nào để LLM có thể dựa vào mà bịa.
- **`found=false`**: prompt bắt bot nói đúng câu "Xin lỗi, mình chưa có thông tin này trong tài
  liệu." rồi gợi ý chủ đề khác. Đã thấy hành vi này ở mọi câu ngoài phạm vi trong mục 4 và
  `docs/EVALUATION.md`.
- **Khi tool khớp nhầm** (`found=true` nhưng nội dung không liên quan, ví dụ "Giá vàng hôm nay…"
  khớp mục "Hôm nay cầu Vĩnh Tuy…" với điểm 0.41): LLM vẫn phải dựa vào nội dung trả về và đã
  từ chối đúng. Đây là lớp phòng thủ thứ hai; nâng `KB_MIN_SCORE` sẽ giảm rủi ro nhưng có thể làm
  câu trong phạm vi bị coi là không tìm thấy (câu trong phạm vi có điểm thấp nhất trong eval là 0.21).
- **Log**: transcript chỉ ghi text (không ghi audio), không ghi API key — bản ghi cấu hình phiên
  lọc bỏ mọi trường `*_API_KEY`. `.env` nằm trong `.gitignore`. `docs/EVALUATION.md` chỉ trích
  đoạn transcript.

## 4. Thí nghiệm tuning

Đo latency = từ lúc ngừng nói đến lúc nghe tiếng đầu tiên của bot (bấm giờ hoặc đọc TTFB
trong log). Mỗi cấu hình hỏi cùng ≥ 5 câu.

**Cách đo.** Stack chạy thử: Deepgram `nova-3` (STT) → Gemini qua `LLM_PROVIDER=google` (LLM) →
Cartesia `sonic-3` (TTS). Không dùng baseline OpenAI của `.env.example` vì tài khoản OpenAI hết
credit, nên baseline #0 là stack này với tham số turn-taking/LLM của `.env.example`
(`VAD_STOP_SECS=0.2`, `LLM_MAX_TOKENS=300`, `LLM_TEMPERATURE=0.3`). Latency do
`UserBotLatencyObserver` của Pipecat đo (từ lúc VAD báo người dùng ngừng nói đến khi bot phát
tiếng đầu tiên), ghi vào `logs/transcript-*.jsonl` và tổng hợp bằng `voice-agent latency`.
Mỗi cấu hình là một phiên, hỏi bằng giọng cùng 5 câu: 3 câu ngoài phạm vi ("Voice agent là gì?",
"Làm sao để giảm độ trễ?", "Giá vàng hôm nay bao nhiêu?" — đúng = từ chối) và 2 câu trong KB
("VinBus có phải xe buýt điện không?", "Đi VinBus qua cầu Vĩnh Tuy mất bao lâu?").
"Bị cắt lời" = bot chốt lượt khi người dùng chưa nói hết câu (một câu bị tách thành hai lượt).

| # | Thay đổi so với baseline | Latency TB (s) | Số lần bị cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | --- |
| 0 | Baseline: `gemini-3.5-flash-lite`, `VAD_STOP_SECS=0.2`, `LLM_MAX_TOKENS=300` | 2.49 (trung vị 2.46) | 1 | 5/5 | Ổn định nhất, 2.31–2.88 s. LLM (2 lần gọi: tool + trả lời) chiếm ~1.1–1.9 s; STT 0.1–0.25 s, TTS ~0.22 s. Câu 5 bị tách sau "Vinbus qua cầu." → lượt rỗng, hỏi lại thì đúng |
| 1 | `VAD_STOP_SECS=0.8` | 3.29 (trung vị 3.13) | 1 | 5/5 | Chờ VAD tăng 0.2 → 0.8 s nhưng vẫn bị cắt 1 lần (câu 4 tách thành hai). Smart-turn của Pipecat có lúc giữ thêm 1.39 s. Chậm hơn mà không đổi được gì |
| 2 | `LLM_MAX_TOKENS=120` | 3.69 (trung vị 3.29) | 0 | 5/5 | Không giảm latency vì chỉ đo đến tiếng đầu tiên. TB bị kéo lên bởi một lần Gemini mất 4.41 s và một lần smart-turn giữ 1.63 s |
| 3 | `LLM_MODEL=gemini-3.1-flash-lite` | 5.07 (trung vị 3.54) | 0 | 5/5 | Dao động lớn nhất: một lần gọi LLM mất 8.05 s (lượt 11.26 s). Tiếng ồn bị STT nhận thành 2 lượt thừa — bot vẫn từ chối/hỏi lại đúng; 2 lượt này không tính vào TB |

Kết luận cấu hình chốt và trade-off: chốt **#0** — `gemini-3.5-flash-lite`, `VAD_STOP_SECS=0.2`,
`LLM_MAX_TOKENS=300` — vì có latency trung bình và trung vị thấp nhất, ít dao động nhất và vẫn
đúng 5/5. Tăng `VAD_STOP_SECS` lên 0.8 làm chậm ~0.8 s mà không giảm cắt lời, vì lượt nói còn đi
qua smart-turn của Pipecat; muốn giảm cắt lời nên tinh chỉnh chiến lược turn hoặc chấp nhận hỏi
lại. `LLM_MAX_TOKENS` không ảnh hưởng đến latency tới tiếng đầu tiên. Thành phần chậm và biến động
nhất là LLM (hai lần gọi mỗi lượt vì luôn gọi `search_knowledge`), nên cải thiện tiếp theo nằm ở
LLM chứ không ở STT/TTS. Hạn chế: mỗi cấu hình chỉ 5 câu, #0 đo lúc 17h35–17h37 còn #1–#3 đo lúc
20h08–20h37, nên biến động của Gemini free tier theo thời điểm có thể ảnh hưởng một phần chênh
lệch. Câu "Giá vàng hôm nay…" khớp nhầm mục "Hôm nay cầu Vĩnh Tuy…" (score 0.41 ≥ `KB_MIN_SCORE`
0.2) nhưng LLM vẫn từ chối đúng — rủi ro grounding cần theo dõi.

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự, gợi ý chủ đề khác | Có — "Voice agent là gì?", "Giá vàng hôm nay…" ở cả 4 phiên mục 4 đều bị từ chối bằng câu `found=false` |
| STT nghe sai / câu mơ hồ | Hỏi lại một câu ngắn | Có — phiên #3 mục 4: tiếng ồn bị STT nghe thành "Quy cận, đâu kích cỡ", bot đáp "mình chưa hiểu rõ câu hỏi của bạn… hỏi lại". STT nghe sai tên riêng ("Vinmus", "virus", "VinFast") nhưng vẫn tìm đúng mục |
| Người dùng ngắt lời | `ALLOW_INTERRUPTIONS=true`: bot dừng nói ngay khi VAD phát hiện người dùng nói, lượt bot bị ghi `interrupted=true`, lượt mới của người dùng được xử lý | Có — phiên #1 câu 3 và phiên #2 câu 4 có `interrupted=true` trong transcript; quay lại trong video demo |
| Provider lỗi 401/429/timeout | Phát hiện trước khi chạy bằng `voice-agent check --online` (báo key bị từ chối / hết quota cho từng provider). Khi đang chạy, Pipecat đẩy lỗi về client và đánh dấu service không dùng được; chưa có câu nói dự phòng | Có một phần — đã gặp HTTP 400 khi dùng Gemini qua endpoint tương thích OpenAI: LLM bị đánh dấu "can no longer do its job", bot im lặng, Playground hiện `Error during completion: Error code: 400`. Đã sửa bằng provider `google`. Chưa kiểm tra 401/429 lúc đang chạy |
| Người dùng im lặng lâu | Pipeline tự huỷ sau thời gian chờ idle của Pipecat; người dùng bấm Connect lại để bắt đầu phiên mới | Có — log phiên ngày 12/12/2026 ghi cảnh báo `_idle_timeout_detected` "...and cancelling the runner" rồi đóng kết nối WebRTC |

## 6. Reproducibility

- Python 3.12.10 (`.venv312`), `pipecat-ai` 1.18.0 với extra `openai,anthropic,google,deepgram,
  cartesia,runner,silero,webrtc`; Windows 11 Pro 10.0.22631. CI dùng Python 3.12 (Ubuntu).
- Model: STT Deepgram `nova-3`; LLM `gemini-3.5-flash-lite` (`LLM_PROVIDER=google`); TTS Cartesia
  `sonic-3`, voice `b1ef4710-125e-4304-923e-ec243fbe0f9c`. Tham số chốt ở mục 2.
- Cài và chạy:
  `python -m pip install -e ".[dev]"` → điền `.env` theo `.env.example` (`GOOGLE_API_KEY`,
  `DEEPGRAM_API_KEY`, `CARTESIA_API_KEY`, `LLM_PROVIDER=google`, `STT_PROVIDER=deepgram`,
  `TTS_PROVIDER=cartesia`) → `voice-agent check --online` → `voice-agent run` → mở
  <http://localhost:7860/client>.
- Đo latency: `voice-agent latency logs/transcript-<session>.jsonl`. Server và trình duyệt chạy
  trên cùng một máy; các provider đều là dịch vụ cloud (Gemini dùng free tier), băng thông mạng
  không đo. Thời điểm đo ghi ở mục 4.
