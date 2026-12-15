# Báo cáo bàn giao 5 phim stickman nguyên bản

## Sản phẩm đã tạo

Đã tạo **5 phim dọc, mỗi phim 40 giây, 1080 × 1920, 30 fps**: tổng cộng 200 giây, 6.000 khung hình. Hậu kỳ đã xuất thành công 5 MP4 có âm thanh và WAV đã master; 5 tệp Blender vượt qua kiểm tra dựng lại cảnh. Báo cáo **không xác nhận mọi yêu cầu thẩm mỹ đã đạt**, đặc biệt mục tiêu “bằng hoặc cao hơn tham chiếu”. [Bằng chứng hậu kỳ](qa/POST_EXECUTION_AUDIT.md).

| Phim | Tên | Câu chuyện mới |
| --- | --- | --- |
| EP01 | **CARRY EACH OTHER** | Hai người chuyển từ cạnh tranh sang cứu nhau bằng dây, rồi cùng sửa lối qua cầu. |
| EP02 | **FIND THE RHYTHM** | Hai người chèo thuyền học cách phối hợp nhịp mái chèo để cùng vượt qua cửa hẹp. |
| EP03 | **NOT WASTED** | Người thợ gốm biến tác phẩm bị sụp thành chiếc bát hữu ích; một bông hoa hoàn tất ý nghĩa của nó. |
| EP04 | **THE WAY BACK** | Người giao hàng quay lại nhặt đồ giúp người khác, lỡ chuyến xe nhưng nhận được cách tiếp tục hành trình. |
| EP05 | **KEEP THE BEAT** | Dùi trống gãy khiến người biểu diễn đổi sang đánh bằng tay, rồi có người nghe cùng hưởng ứng. |

## Hình ảnh, âm thanh và nguồn

Hình ảnh được dựng bằng Blender trên GitHub Actions ở độ phân giải gốc. Không dùng AI sinh ảnh/video, khung hình, texture hoặc âm thanh tham chiếu trong sản phẩm. Năm tham chiếu chỉ phục vụ nghiên cứu kể chuyện và chuyển động.

Nhạc và hiệu ứng được tổng hợp bằng mã riêng, stereo 48 kHz, bám mốc hành động; không dùng bản ghi tải ngoài hay giọng nhân bản. Master tăng mức và giới hạn đỉnh bằng xử lý lấy mẫu vượt, giữ WAV gốc và hồ sơ sự kiện. Số đo **AAC cuối** dưới đây dùng EP05 sau lần căn tiếng vỗ tay:

| Phim | Âm lượng tích hợp | Đỉnh thực |
| --- | ---: | ---: |
| EP01 | −16,1 LUFS | −2,0 dBTP |
| EP02 | −15,8 LUFS | −2,0 dBTP |
| EP03 | −16,8 LUFS | −1,9 dBTP |
| EP04 | −16,3 LUFS | −2,2 dBTP |
| EP05 | −16,9 LUFS | −1,8 dBTP |

Các đỉnh đều dưới 0 dBTP; EP05 có dải âm lượng LRA 7,0 LU. Số đo **không thay thế nghe đánh giá âm sắc và cảm xúc**. Nguồn: [master EP01–04](qa/POST_EXECUTION_AUDIT.md) và [lần căn EP05 đã thành công](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49599630459).

Lần căn cuối dời đúng **17 tiếng vỗ tay EP05 thêm 0,12 giây**, từ 26,95–36,55 thành 27,07–36,67 giây, để trùng vùng hai tay tiếp xúc. Đã đối chiếu tọa độ tại cả 17 mốc và khung 30 fps gần nhất; 87 sự kiện khác, thứ tự/seed hiệu ứng và PCM trước master ngoài vùng vỗ tay giữ nguyên. Luồng hình EP05 không đổi; hồ sơ và MP4 của EP01–04 giữ nguyên. Biên bản tải về `EP05_CLAP_ALIGNMENT_PROOF.json` xác nhận kiểm tra đạt, không render hay mã hóa lại hình.

## Kiểm tra và sửa lỗi thực tế

Ba nhóm QA đã được thực hiện qua các vòng ảnh, chuyển động và bản đầy đủ:

1. **Hình ảnh:** kiểm tra bố cục, chữ, ánh sáng, hình thể trên khung Blender thực. Đã sửa bát hở khỏi bàn xoay, thân hoa xuyên bát, tường che chân và bóng xe sai mặt đất.
2. **Chuyển động:** tăng mật độ mẫu ở tiếp xúc khó; xác nhận dây cứu hộ, đưa/đặt vật, đầu gối tránh trục xe và tay rời vật trong các đoạn ghi nhận.
3. **Toàn truyện/âm thanh kỹ thuật:** phủ đầu–giữa–cuối; kiểm tra diễn biến, vật thể, ghép đoạn, checksum, số khung, mức âm và thời điểm. Việc xem dùng khung có timestamp, gồm cửa sổ 30 fps; **không phải xem liên tục toàn bộ phim ở tốc độ thật**, chưa có nghe chủ quan được hỗ trợ.

R04 sửa hai lỗi EP05: khán giả nhỏ xuất hiện quá muộn và một người trong đám đông giật toàn thân ở **32,400→32,433 giây**. Em bé nay hiện rõ khoảng 11,9 giây, dừng ổn định qua 12,7 giây; khán giả chuyển sang vỗ tay liên tục. Đã xem 75 khung tại 11,000–13,4667 giây và 12 khung tại 32,2333–32,600 giây. [Bằng chứng](qa/EP05_R04_REVIEW.md).

EP05 giữ **780 khung gốc**, thay **420 khung** trong 10–16 và 26–34 giây; **248 khung thực sự đổi hình học**. Hậu kỳ xác nhận 780 khung giữ lại giống hệt về hình học/chữ, kiểm tra dữ liệu mã hóa và hash giải mã đủ 1.200 khung. Master âm thanh giữ nguyên luồng hình cả năm phim. [Kiểm chứng](qa/POST_EXECUTION_AUDIT.md).

## Mức chất lượng và giới hạn

Đã chứng minh các hành động khác nhau, tiếp xúc rõ, camera có mục đích và kết thúc bằng quan hệ. Tuy nhiên, cảnh/đạo cụ còn thiên về hình phẳng có lớp chiều sâu; diễn xuất phụ và đám đông giản lược. EP03 rút gọn biến đổi đất qua cú cắt giây 14, mảnh gốm bị cổ tay che. Một số đoạn tham chiếu có chuyển động phụ dày hơn; điều đó không tự quyết định phim nào hay hơn. Bằng chứng **chưa chứng nhận mục tiêu ≥ tham chiếu**. [So sánh chi tiết](qa/REFERENCE_QUALITY_COMPARISON_FINAL.md).

## Thời gian thực thi và sự cố

**24/24 job render thành công:** R03 tạo 6.000 khung, R04 tạo 420 khung thay thế. R03 kéo dài **31 phút 53 giây**, R04 **9 phút 46 giây**: tổng wall time hai workflow **41 phút 39 giây**. Tổng khoảng chạy runner chồng lấn là **8 giờ 04 phút 28 giây**. [Audit](qa/R03_R04_EXECUTION_AUDIT.md).

Lần master trước kéo dài **233 giây (3 phút 53 giây)**, hoàn tất **23:55:51 ICT, 15/12/2026**. Lần căn vỗ tay riêng kéo dài **83 giây (1 phút 23 giây)**, từ **00:13:51 đến 00:15:14 ICT, 16/12/2026**; không render hình. Các khoảng này tách biệt, không phải thời gian đầu-cuối dự án; nghiên cứu, viết cảnh và proof trước đó nằm ngoài phép cộng.

R04 báo lỗi vì job gom proof phụ gặp **apt HTTP 403 ở kho Microsoft không liên quan**, sau khi bốn job render xuất xong. Không render lại vì lỗi này. Hậu kỳ dùng nguồn Ubuntu có chữ ký sẵn, giữ xác minh chữ ký và thành công.

## Mở nguồn và lưu bản bàn giao

Tài khoản thực thi **lufyffq**, nhánh [stickman-originals-5-20261215](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/tree/stickman-originals-5-20261215). Một số nền tảng IK/render được khôi phục, đối chiếu hash từ EP17 commit `7930ed1827ba420443e004462ff016e3092ea122`; câu chuyện, cảnh và nhạc được viết riêng.

Mở `.blend` bằng Blender, vào Text Editor, chạy `NATIVE_TIMELINE.py` nhúng rồi kéo timeline. Đây là hình học phẳng điều khiển bằng mã, không phải armature 3D thông thường. Cả năm tệp đã dựng lại mốc đại diện, quay về đầu nhất quán, kiểm tra mã nhúng/font đóng gói; không render hay ghi đè tệp khi kiểm tra. [Kết quả](qa/FINAL_EDITABLE_CONSTRUCTION_CHECK.json).

Các lần chạy: [R03](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49584188237), [R04](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49591721553), [hậu kỳ/master](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49594826669), [căn vỗ tay EP05](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49599630459). Artifact render/compact giữ **14 ngày**; nguồn, editable, gói đầy đủ và hậu kỳ giữ **30 ngày**. **Library là nơi lưu bộ bàn giao cuối**, theo liên kết kèm tin nhắn bàn giao. Kiểm tra tải về/lưu Library tách khỏi trạng thái thành công của workflow; bản Library giúp không phụ thuộc thời hạn GitHub.
