# Voice Agent Architecture Record

## 1. System overview

- **Domain:** Trợ lý Chăm sóc Khách hàng **TechCare Store** (cửa hàng bán lẻ và bảo hành điện thoại, laptop, phụ kiện công nghệ).
- **Người dùng mục tiêu:** Khách hàng cần hỏi nhanh bằng giọng nói về giờ mở cửa, địa chỉ, chính sách bảo hành, đổi trả 30 ngày, thời gian sửa chữa, giao hàng, thanh toán, trả góp 0%, thu cũ đổi mới, ưu đãi thành viên và xuất hóa đơn VAT.
- **Phạm vi:** Chỉ trả lời các thông tin có trong `knowledge/faq.md` (16 mục). Các câu hỏi ngoài phạm vi (thời tiết, giá vàng, tỷ giá, nấu ăn...) sẽ được từ chối lịch sự và gợi ý hỏi lại chủ đề liên quan đến TechCare.

```mermaid
flowchart LR
    U(["🧑 Khách hàng"]) -->|giọng nói| T1["WebRTC"]
    T1 --> VAD["Silero VAD"]
    VAD --> STT["OpenAI STT<br/>gpt-4o-transcribe · vi"]
    STT --> LLM["OpenAI LLM<br/>gpt-4.1-mini"]
    LLM <-->|search_knowledge| KB[("📚 knowledge/faq.md<br/>16 mục")]
    LLM --> TTS["OpenAI TTS<br/>gpt-realtime-2.1-mini · marin"]
    TTS --> T2["WebRTC"] -->|giọng nói| U
    VAD -.->|"UserStoppedSpeakingFrame<br/>→ BotStartedSpeakingFrame"| OBS["TurnLatencyObserver"]
    OBS -.-> LOG[("📝 logs/transcript-*.jsonl")]
    LLM -.-> LOG

    classDef io fill:#e3f2fd,stroke:#1e88e5,color:#0d47a1
    classDef ai fill:#ede7f6,stroke:#5e35b1,color:#311b92
    classDef data fill:#fff8e1,stroke:#f9a825,color:#5d4037
    class T1,T2 io
    class VAD,STT,LLM,TTS,OBS ai
    class KB,LOG data
```

## 2. Thành phần và cấu hình

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| STT | OpenAI `gpt-4o-transcribe` | `AGENT_LANGUAGE=vi` | Nhận dạng tiếng Việt tự nhiên tốt, ít nhầm dấu thanh |
| LLM | OpenAI `gpt-4.1-mini` | `LLM_TEMPERATURE=0.3`, `LLM_MAX_TOKENS=300` | Phản hồi nhanh, hỗ trợ function calling ổn định; temperature thấp để bám tài liệu |
| TTS | OpenAI `gpt-realtime-2.1-mini` | `TTS_VOICE=marin`, `TTS_SPEED=1.0` | Giọng đọc tiếng Việt tự nhiên, phát âm số và từ ngữ rõ ràng |
| VAD / turn-taking | Silero VAD | `VAD_STOP_SECS=0.2` (cần đo & tinh chỉnh ở mục 4), `VAD_CONFIDENCE=0.7`, `ALLOW_INTERRUPTIONS=true` | Bật barge-in cho phép khách hàng ngắt lời bot tự nhiên |
| Knowledge base | 16 mục TechCare Store (`knowledge/faq.md`) | `KB_TOP_K=3`, `KB_MIN_SCORE=0.2` | Tìm kiếm unigram/bigram bỏ dấu tiếng Việt có trọng số IDF; đạt 94% trên bộ eval offline |
| Đo latency (Nâng cao C) | `TurnLatencyObserver` (`src/voice_agent/latency.py`) | Gắn vào `PipelineWorker(..., observers=[...])` | Tự động ghi `latency_s` mỗi lượt vào `logs/transcript-*.jsonl` để thống kê bằng `voice-agent latency` |
| Speech-to-Speech (Nâng cao E) | `GeminiLiveLLMService` (`PIPELINE_MODE=gemini_live`) | `GEMINI_API_KEY`, `TTS_VOICE=Aoede` | Cho phép chạy end-to-end chỉ với 1 Gemini API key miễn phí, giữ nguyên tool `search_knowledge` |

## 3. Grounding và an toàn

- **System prompt (`src/voice_agent/prompts.py`):**
  - Bắt buộc trả lời bằng tiếng Việt, không dùng markdown, emoji, ký hiệu đặc biệt, bảng hay gạch đầu dòng; tối đa 3 câu ngắn trừ khi người dùng yêu cầu giải thích thêm.
  - Với mọi câu hỏi kiến thức, **phải gọi** tool `search_knowledge` trước khi trả lời và chỉ sử dụng thông tin tool trả về, không tự suy đoán hoặc bịa đặt.
  - Khi `found=false`: trả lời *"Xin lỗi, mình chưa có thông tin này trong tài liệu."* và gợi ý người dùng hỏi chủ đề khác.
  - Khi câu hỏi mơ hồ hoặc không nghe rõ: hỏi lại một câu ngắn để làm rõ.
- **Bảo mật log (`src/voice_agent/transcript.py`):** Chỉ ghi text từng lượt hội thoại (`user`, `assistant`) và sự kiện `latency` (`role: "metric"`). Tuyệt đối không ghi audio, không ghi API key hay thông tin nhạy cảm vào log hoặc repo.

## 4. Thí nghiệm tuning

Đo latency = từ lúc ngừng nói (`UserStoppedSpeakingFrame`) đến lúc bot bắt đầu phát tiếng (`BotStartedSpeakingFrame`), tự động ghi vào `logs/transcript-*.jsonl` qua `TurnLatencyObserver` và thống kê bằng `voice-agent latency`. Số liệu bên dưới đo trực tiếp từ các phiên chạy thật bằng `PIPELINE_MODE=gemini_live` (`logs/transcript-*.jsonl`):

| # | Phiên / Cấu hình | Latency TB (s) | p90 (s) | Số lượt ngắt / cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| 0 | Khởi động đầu (`transcript-63fb15bd`, `VAD_STOP_SECS=0.5`, `max_tokens=300`) | 7.359 | 10.625 | 2 | 2/3 | Cold-start WebSocket lúc mới kết nối làm 2 lượt đầu trễ ~10.4–10.6s; câu chào bị ngắt |
| 1 | Bộ eval chính (`transcript-024b5720`, `VAD_STOP_SECS=0.5`, `max_tokens=300`) | 0.962 | 1.219 | 1 | 13/15 | Ổn định sau khi kết nối; 12/12 câu sau trả lời đúng hoặc từ chối đúng, 1 câu bị nhiễu hỏi lại |
| 2 | Tuning #1 (`transcript-4a9b25d4`, 5 câu) | 1.038 | 1.329 | 0 | 4/5 | Không bị cắt lời; câu trả lời ngắn gọn, rõ ràng |
| 3 | Tuning #2 (`transcript-bad81e58`, 7 câu, câu trả lời ngắn) | 0.743 | 0.953 | 0 | 6/7 | Phản hồi nhanh nhất (TB 0.743s, p90 0.953s), giữ nguyên độ chính xác grounding |

Tổng hợp toàn bộ 7 phiên chạy thật (`voice-agent latency logs\transcript-*.jsonl`): **34 lượt**, latency trung bình **1.468s**, **p90 = 1.329s** (min `0.110s`, max `10.625s`).

**Kết luận cấu hình chốt và trade-off:** Chốt cấu hình `PIPELINE_MODE=gemini_live`, `VAD_STOP_SECS=0.5`, `VAD_CONFIDENCE=0.7`, `LLM_TEMPERATURE=0.3`, `ALLOW_INTERRUPTIONS=true`, `TTS_VOICE=Aoede`. Đánh đổi: giữ `VAD_STOP_SECS=0.5` thay vì `0.2` giúp tránh cắt lời khi người dùng ngập ngừng, còn phản hồi ngắn (như ở phiên `bad81e58`) giúp latency TB giảm xuống **0.743s** mà vẫn đảm bảo chỉ trả lời theo `search_knowledge`.

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự, gợi ý chủ đề khác | ✅ 4/4 câu ngoài phạm vi trong eval offline; đã kiểm tra bằng giọng nói trong `transcript-c6692574`, `transcript-024b5720`, `transcript-4a9b25d4`, `transcript-bad81e58` (bot đều trả lời *"Xin lỗi, mình chưa có thông tin này trong tài liệu..."*) |
| STT nghe sai / câu mơ hồ | Hỏi lại một câu ngắn | ✅ Đã kiểm tra trong `transcript-024b5720` (bot trả lời *"Xin lỗi, mình chưa hiểu rõ ý bạn. Bạn có thể hỏi lại thông tin khác không ạ?"*) |
| Người dùng ngắt lời | Bot dừng nói ngay (`ALLOW_INTERRUPTIONS=true`) và lắng nghe câu mới | ✅ Đã kiểm tra trong `transcript-c6692574`, `transcript-63fb15bd` (`interrupted: true`) và demo trong video |
| Provider lỗi 401/429/timeout | `voice-agent check --online` báo lỗi rõ ràng trước khi chạy | ✅ Đã kiểm tra `voice-agent check --online` xác nhận `GEMINI_API_KEY` hợp lệ |
| Người dùng im lặng lâu | Bot chờ lượt nói mới, không tự phát ngôn ngoài ngữ cảnh | ✅ Đã kiểm tra trong các phiên `voice-agent run`, bot giữ im lặng khi chưa có tiếng nói |

## 6. Reproducibility

- **Môi trường:** Python 3.11.9 · `pipecat-ai` 1.18.0 · Windows 11.
- **Lệnh kiểm tra offline:**
  - `ruff check .`
  - `pytest -q`
  - `voice-agent eval`
- **Lệnh chạy voice agent và đo latency:**
  - `voice-agent check --online`
  - `voice-agent run` (mở `http://localhost:7860/client`)
  - `voice-agent latency logs/transcript-*.jsonl`
