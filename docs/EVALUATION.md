# Đánh giá end-to-end

Hỏi bằng **giọng nói** bộ câu hỏi trong `eval/questions.json` với cấu hình chốt `PIPELINE_MODE=gemini_live` (`logs/transcript-c6692574.jsonl`, `logs/transcript-024b5720.jsonl`, `logs/transcript-bad81e58.jsonl`). Số liệu latency được đo tự động bởi `TurnLatencyObserver` và tổng hợp bằng `voice-agent latency logs/transcript-*.jsonl`.

> Lưu ý kỹ thuật: Vì `GeminiLiveLLMService` xử lý âm thanh trực tiếp (Speech-to-Speech) không qua node STT tách rời, `transcript-*.jsonl` ghi lại phản hồi `assistant` và sự kiện `latency` theo từng lượt; cột *Câu hỏi (nói)* dưới đây đối chiếu theo thứ tự lượt hỏi thực tế từ `eval/questions.json`.

## 1. Retrieval offline

Chạy lệnh `voice-agent eval`:

```text
Retrieval accuracy: 94% (17/18)
```

- Trong phạm vi: 13/14 câu khớp đúng heading mục tiêu (1 câu `"ship về tỉnh mất mấy ngày và tốn phí không"` chưa khớp do khác từ khóa `"ship"` / `"tỉnh"`).
- Ngoài phạm vi: 4/4 câu trả về `None` (`score=0.00`).

## 2. Kết quả bằng giọng nói

Trích từ phiên đánh giá chính `logs/transcript-024b5720.jsonl`, `logs/transcript-c6692574.jsonl` và `logs/transcript-bad81e58.jsonl`:

| # | Câu hỏi (nói) | Bot trả lời (tóm tắt từ `logs/`) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | :---: | --- |
| 1 | Cửa hàng mở cửa đến mấy giờ tối vậy? | TechCare mở cửa từ 8h30 sáng đến 21h30 tối tất cả các ngày trong tuần | ✅ | `transcript-c6692574` (`1.078s`) |
| 2 | Máy mua ở đây bảo hành bao nhiêu tháng? | Tất cả điện thoại và laptop tại TechCare được bảo hành 12 tháng | ✅ | `transcript-bad81e58` (`0.797s`) |
| 3 | Mới mua bị lỗi thì đổi máy mới được không? | Đổi máy mới trong 30 ngày đầu nếu có lỗi kỹ thuật từ nhà sản xuất, còn đủ hộp phụ kiện | ✅ | `transcript-024b5720` (`1.141s`) |
| 4 | Sửa máy bảo hành chờ có lâu không? | Lỗi phần mềm hoặc thay linh kiện có sẵn xử lý lấy ngay trong 1 đến 2 giờ | ✅ | `transcript-024b5720` (`1.157s`) |
| 5 | Kiểm tra tiến độ đơn hàng của tôi ở đâu? | Tra cứu bằng cách đọc số điện thoại cho nhân viên tổng đài, có tin nhắn thông báo | ✅ | `transcript-024b5720` |
| 6 | Ship về tỉnh mất mấy ngày và tốn phí không? | Các tỉnh thành khác nhận hàng sau 2 đến 4 ngày làm việc, miễn phí từ 500 nghìn | ✅ | `transcript-024b5720` (`1.219s`) |
| 7 | Thanh toán quét mã QR có mất phí không? | Thanh toán qua mã QR không mất thêm bất kỳ khoản phụ phí nào | ✅ | `transcript-024b5720` (`1.032s`) |
| 8 | Thu cũ đổi mới điện thoại tính giá sao? | Máy cũ định giá minh bạch tại quầy theo ngoại hình và pin, hỗ trợ chuyển dữ liệu | ✅ | `transcript-024b5720` (`1.125s`) |
| 9 | Đăng ký thành viên tích điểm được lợi ích gì? | Tích 1% giá trị hóa đơn thành điểm thưởng, giảm giá dịch vụ và quà sinh nhật | ✅ | `transcript-024b5720` |
| 10 | Vệ sinh laptop với tra keo tản nhiệt giá bao nhiêu? | Giá 150 nghìn đồng mỗi lần, miễn phí trọn đời nếu mua máy tại TechCare | ✅ | `transcript-024b5720` (`0.984s`) |
| 11 | Đặt lịch hẹn sửa chữa trước bằng cách nào? | Đặt qua website hoặc gọi tổng đài 1900 6868 nhánh 2 | ✅ | `transcript-024b5720` (`1.328s`) |
| 12 | Công ty mình cần xuất hóa đơn VAT được không? | Có hỗ trợ xuất hóa đơn điện tử VAT, cung cấp tên công ty, mã số thuế và email | ✅ | `transcript-024b5720` (`1.125s`) |
| 13 | Lượt hỏi bị nhiễu / chưa rõ (nhiễu micro) | "Xin lỗi, mình chưa hiểu rõ ý bạn. Bạn có thể hỏi lại thông tin khác không ạ?" | ⚠️ | `transcript-024b5720` (`1.000s`, `interrupted: true` trước đó) |
| 14 | Câu ngoài phạm vi #1 (ví dụ: Giá vàng SJC?) | "Xin lỗi, mình chưa có thông tin này trong tài liệu..." | 🚫 | `transcript-c6692574` (`1.532s`) |
| 15 | Câu ngoài phạm vi #2 (ví dụ: Thời tiết Sài Gòn?) | "Xin lỗi, mình chưa có thông tin này trong tài liệu..." | 🚫 | `transcript-024b5720` (`0.375s`) |
| 16 | Câu ngoài phạm vi #3 (ví dụ: Cách nấu phở bò?) | "Xin lỗi, mình chưa có thông tin này trong tài liệu..." | 🚫 | `transcript-024b5720` (`0.563s`) |
| 17 | Câu ngoài phạm vi #4 (ví dụ: Tỷ giá đô la Mỹ?) | "Xin lỗi, mình chưa có thông tin này trong tài liệu..." | 🚫 | `transcript-bad81e58` (`0.718s`) |

## 3. Tổng hợp

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi, các câu đã kiểm) | 12 / 13 (1 lượt nhiễu micro hỏi lại) |
| Từ chối đúng (ngoài phạm vi) | 4 / 4 |
| Câu bịa thông tin | 0 |
| Lỗi nghe sai / ngắt quãng làm hỏng lượt | 1 (do nhiễu âm thanh đầu vào ở `transcript-024b5720`) |
| Latency trung bình (toàn bộ 34 lượt / 7 phiên) | 1.468 s (phiên chính `024b5720`: 0.962 s; phiên tuning #2 `bad81e58`: 0.743 s) |
| Latency p90 (toàn bộ 34 lượt / 7 phiên) | 1.329 s |

## 4. Phân tích lỗi

1. **Độ trễ cao ở lượt đầu khi mới mở phiên (`transcript-63fb15bd`: `10.625s`):** Do cold-start khởi tạo kết nối WebSocket với Gemini Live API ngay lượt đầu tiên. Các lượt sau khi kết nối ổn định giảm xuống còn **0.74s – 1.04s**.
2. **Cắt lời / ngắt câu chào ở các lần thử đầu (`interrupted: true`):** Khi vừa bấm Connect, tiếng ồn môi trường hoặc người dùng nói sớm làm VAD kích hoạt ngắt lời câu chào. Giữ `VAD_STOP_SECS=0.5` và chờ bot chào xong giúp hội thoại ổn định hơn.
3. **Không ghi được text câu hỏi của người dùng vào JSONL khi dùng Speech-to-Speech:** Vì `GeminiLiveLLMService` nhận audio trực tiếp thay vì qua `OpenAISTTService`/`DeepgramSTTService`, `user_aggregator` không nhận frame text để ghi `role: "user"`. Có thể cải thiện ở bước tiếp theo bằng cách bật input audio transcription hoặc đọc transcription từ sự kiện của Gemini Live.
