# Xà đơn 365 ngày — kế hoạch triển khai

Ngày 11/12/2026. Người dùng đã giao: “lên plan và làm đi”.

## Mục tiêu đang thực hiện

Tạo bản tái tạo video Motivation / Discipline / Obsession do người dùng cung cấp: 1080×1920, 60fps, 2999 frame. Chat trực tiếp viết code và điều khiển GitHub render. Tài liệu của ROBLOX_CHAT_MASTER_V3.zip không áp dụng. Chưa đóng gói quy trình làm câu chuyện mới; việc đó chỉ sau khi người dùng chấp nhận chất lượng.

## Mốc và đầu ra

1. Chuẩn bị đầu vào: sử dụng phân tích nguồn đã có; chọn asset thực có nguồn và font có license; tạo rig/evaluator theo global time. Kết quả là code, asset manifest và dữ liệu timeline.
2. Khung và chuyển động mẫu: GitHub xuất các ảnh tại frame60,300,588,1590,2280,2400,2886,2998; mỗi ảnh upload ngay sau khi có. Tiếp theo clip120 frame ở0,2–2,2s. Xem hình thực và sửa lỗi quan trọng trước khi chạy đủ.
3. Hoàn thiện bản tái tạo: các hành động buông/đáp/ngồi, nhảy–bắt, tách tay, một tay; chương, caption, counter, mưa/tuyết. Xem clip ở các biên quan trọng.
4. Xuất đủ: chia global frame thành các dải không trùng, nhóm150 frame upload ngay. Kiểm coverage, encode60fps và decode file cuối. Âm thanh nguồn được giữ để ghép cùng bản tham chiếu; không đưa MP4 nguồn vào repo công khai.
5. Bàn giao: video, ảnh đối chiếu, nguồn code, manifest và ghi nhận khác biệt. Không tự gọi đạt chất lượng hoặc giống từng frame khi bằng chứng chưa đủ.

## Trạng thái lúc bắt đầu

- Phân tích đã có:43 cue,26 neo counter; không nghiên cứu lại phương pháp cũ.
- Code mới đang viết; ảnh/video đầu ra phải từ GitHub Actions.
- Vị trí render: nhánh xa-don-365-20261211 trong18032010thanh-stack/robot-seed-animation-farm, chỉ chứa dự án độc lập. Không có quyền mới hoặc runner trả phí được tạo.
- Mỗi ảnh kiểm tra nhận được sẽ hiện trong chat; chuỗi frame được giao theo nhóm với contact sheet và PNG gốc.

## Những rủi ro cần giải bằng sản phẩm thật

- Tay phải bám cố định, khớp không đảo, không kéo dài tay để che pose sai.
- Ba diễn xuất có nhịp/nghỉ riêng; Motivation dừng ở8; số cuối8/16,458/66,359.
- Tay rời phải tồn tại tới cuối; một tay có tư thế riêng.
- Font và asset được chọn để so hình, chưa khẳng định là chính asset/font tác giả.
- Timing quan sát ban đầu xấp xỉ±0,1s; refine ở những biên có ảnh hưởng nhìn thấy.

Không đặt thời gian hoàn thành theo suy đoán. Đo setup/render/upload từ lần chạy hữu ích đầu tiên.
