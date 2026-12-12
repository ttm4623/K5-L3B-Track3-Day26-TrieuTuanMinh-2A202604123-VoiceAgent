# Voice Agent Architecture Record

Team cập nhật tài liệu này cùng source. Ghi quyết định kiểm chứng được (số liệu, file, lệnh),
không ghi API key. `voice-agent submission-check` fail nếu còn chữ `TODO`.

> 👀 Xem bài mẫu đã điền đầy đủ, có sơ đồ và biểu đồ: [`ARCHITECTURE.example.md`](docs/examples/ARCHITECTURE.example.md)

## 1. System overview

Mô tả luồng từ âm thanh người dùng đến âm thanh trả lời, gồm transport, VAD, STT, LLM, tool,
TTS và nơi ghi transcript. Sửa sơ đồ nếu bạn thay đổi pipeline.

```text
Mic ─► WebRTC ─► VAD ─► STT ─► LLM ◄──► search_knowledge
                                │
Loa ◄── WebRTC ◄──────── TTS ◄──┘
```

TODO: domain đã chọn, người dùng mục tiêu, phạm vi câu hỏi agent được trả lời.

## 2. Thành phần và cấu hình chốt

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| STT | TODO | TODO | TODO |
| LLM | TODO | TODO | TODO |
| TTS | TODO | TODO | TODO |
| VAD / turn-taking | TODO | TODO | TODO |
| Knowledge base | TODO (số mục, nguồn) | `KB_TOP_K`, `KB_MIN_SCORE` | TODO |

## 3. Grounding và an toàn

TODO: system prompt bắt buộc điều gì; khi nào gọi tool; xử lý `found=false`; cách tránh
LLM trả lời ngoài tài liệu; thông tin nào không ghi vào log.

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
| Câu hỏi ngoài tài liệu | Từ chối lịch sự, gợi ý chủ đề khác | TODO |
| STT nghe sai / câu mơ hồ | Hỏi lại một câu ngắn | TODO |
| Người dùng ngắt lời | TODO | TODO |
| Provider lỗi 401/429/timeout | TODO | TODO |
| Người dùng im lặng lâu | TODO | TODO |

## 6. Reproducibility

TODO: phiên bản Python, `pipecat-ai`, model, lệnh chạy, phần cứng/mạng khi đo latency.
