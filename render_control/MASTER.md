# GITHUB_RENDER_CONTROL_OPTIMIZED V2 — Hybrid Production Controller

## Bắt đầu tại đây

Bản V2 nâng cấp bộ điều phối gốc, không thay thế source hoặc phương pháp tạo hình của dự án. Độc lập với Gravity, Car References, Dream House và các series khác. Không tự tạo repo, tài khoản, render, chuyển dữ liệu hay gọi API trả phí khi giải nén.

**Mục tiêu:** tăng số phút video thực sự đạt chất lượng trên mỗi giờ làm việc, không tối đa số revision, job hoặc tài liệu. Giữ checkpoint đã đạt. Không nghiên cứu lại toàn bộ lịch sử. Đọc manifest, source và checkpoint hiện tại trước.

### 1. Quyền và thứ tự ưu tiên

- Project policy là thẩm quyền: renderer, nền tảng được phép, FPS, kích thước, nguồn asset, QA, quyền phân phối. Không lấy thiết lập của Gravity áp cho Car References hay Dream House. Blender native, không dùng AI tạo ảnh nếu dự án cấm. Reference/audio và so sánh chứa reference giữ private nếu không có quyền phân phối.
- Cloud chỉ render khi được phép và đã đo thực tế với đúng scene/runtime/chất lượng. Dự án yêu cầu GitHub-only thì Cloud chỉ làm việc được phép như phân tích, lập trình, xử lý dữ liệu. Kaggle chỉ dành cho tác vụ phân tích/ML được phép; không dùng nó làm đường vòng cho render sản xuất.
- Cho phép nhiều Agent trong giới hạn hệ thống. Một Agent tích hợp quản lý source dùng chung, một coordinator điều phối tài nguyên. Chia phạm vi shot/module độc lập; ghi owner, input, output, lock và tiêu chuẩn nghiệm thu. Agent không tự ý đẩy workflow trùng, không hủy job dự án khác. Không vượt hạn mức dịch vụ bằng nhiều tài khoản. Repo/tài khoản dự phòng chỉ là pool đã được cấp quyền, đúng điều khoản dịch vụ và có source/asset hợp lệ.
- Không mặc định Blender version, engine, FPS, resolution hay samples. Giữ nguyên runtime dự án đã kiểm chứng. Không hạ chất lượng để benchmark đẹp.

## 2. Quy trình sản xuất V2

1. Khôi phục đủ input và checkpoint; giữ source đang chạy. Xác định toàn timeline và deliverable, không cần thu hồi mọi revision.
2. Nghiên cứu và đặc tả vừa đủ để sản xuất. Tách công việc chuẩn bị, tạo hình, chuyển động, hiệu ứng, audio, QA. Với nhân vật 2D/2.5D, phân tích frame gốc, giữ hình, biểu cảm, pose và các lần redraw thực tế; không áp 24 FPS = 24 bản vẽ mới. Ưu tiên pose, tỷ lệ, hướng mắt, contact, bàn tay trước nét đậm nhạt nâng cao. Thử hướng pose/expression library, vector morph, exposure sheet nếu phù hợp, không bắt buộc mọi dự án dùng cùng rig. Không dùng dữ liệu phân tích tự động thay cho quan sát thực tế.
3. Đo host và benchmark một phạm vi đại diện: first frame, frame kế tiếp, scene build, setup, render, verify, upload/download, queue, peak RAM/VRAM. So sánh cùng nội dung và chất lượng. Chỉ đo các profile mới hoặc khi nút thắt thay đổi; không lặp cùng một audit.
4. Khóa source/dependencies và timeline. Tái sử dụng phần đã có theo đúng identity, không tái sử dụng bản chưa đạt thẩm mỹ như final. Canary một batch đại diện thuộc plan thật trước fanout, kiểm tra lỗi chung. Nếu scene riêng có rủi ro, chuẩn bị native canary thích hợp; không cần render lại canary đã đạt chỉ để đổi tên revision.
5. Điều phối các batch sẵn sàng theo budget toàn tài khoản; luôn để công việc độc lập tiếp tục khi chờ. Ưu tiên cảnh nặng có đường găng, clip tích hợp sớm, nghiệm thu từng scope và chỉ sửa phần lỗi. Không để một bàn tay, bát, cổ áo hay vật thể nhỏ khóa toàn phim; nếu sửa lặp lại không cải thiện, đổi cách tiếp cận và giao phản biện độc lập.
6. Thu hồi ngay output hợp lệ của job terminal lỗi; xác định nguyên nhân trước retry. Lỗi source/planner/deterministic sửa trước; timeout/OOM chia nhỏ an toàn hoặc chuyển pool hợp lệ có benchmark. Không retry chỉ vì queued; không chuyển cả dự án vì một batch lỗi. Không lập lại lịch sử audit khi receipt/hash đã đủ bằng chứng cho đúng scope.
7. Ghép preview đúng timeline; kiểm tra hình, chuyển động, toàn cut và audio. Ghi lỗi và phạm vi cụ thể; sửa rồi render lại vùng ảnh hưởng. Số vòng QA theo project policy; không tự giảm. Final candidate không phải final được duyệt.

## 3. Các lệnh thực thi

Python 3.10+, Pillow, FFmpeg/ffprobe. `python -m pip install -r requirements.txt`. Cài dependency và runtime thực của dự án. Kiểm tra local fixture (không render Blender):

```bash
python tests/verify.py
python tests/verify_v2.py
```

Đặt manifest `render-project.json` ở root đúng project, điền dependencies thực, `authorized:true` chỉ sau khi có quyền. Nếu scene dùng frame toàn video, khai báo `timeline:[first,last]`, phạm vi shot phải liên tục đúng thứ tự, gồm cả black dip/chuyển cảnh có chủ ý. Nếu scene dùng số frame riêng theo shot, không khai timeline global sai; dùng thứ tự shot và tổng số frame chuẩn của project. `qa_required_rounds` mặc định 3 nếu không có policy khác được phép.

```bash
python renderctl.py freeze
python renderctl.py plan --cache cache
python renderctl.py run --batch b001 --out cache/b001
python renderctl.py assemble --cache cache --out delivery
python tools/timeline.py --lock render-lock.json --cache cache --out timeline.json
```

`renderctl/1` schema và pixel key cũ được giữ tương thích. Freeze vẫn hash dependency thật; một snapshot chỉ hash mỗi file một lần. Bổ sung tùy chọn `timeline`, `qa_required_rounds`, `limits.job_timeout_seconds`, `deadline_reserve_seconds`, `canary_shot`, `allow_waves`. Khi sửa source phải re-freeze, replan, không dùng lock stale. Không sửa ID của lock/plan bằng tay.

### GitHub template

Manual dispatch `Portable Render Control`, pin action SHA, `fail-fast:false`. Plan -> canary -> matrix phần còn lại -> assemble. Canary là một batch sẵn có của plan (ưu tiên `canary_shot` nếu còn thiếu), không render lại nó trong matrix. Nếu canary fail, matrix không mở; vẫn upload phần output hợp lệ. Bounded deadline clock giữ headroom để kiểm và upload output. `max-parallel` là giới hạn cho một workflow, không phải hạn mức toàn account. `limits.allow_waves:true` cho plan lớn hơn `matrix_cap`: mỗi dispatch chỉ mở wave được chọn, chưa assemble nếu còn batch deferred. Sau mỗi wave, thu hồi cache, tạo plan missing mới và tiếp tục. Không coi một wave thành full timeline. Template tối đa 120 phút/job; cấu hình reserve/timeout theo đo đạc, không bỏ guard.

**Không ghi đè workflow đặc thù đang hoạt động.** Tích hợp canary, deadline, telemetry, recovery vào workflow hiện có nếu nó có native admission, saved scene/actor/contact guards, source receipts hoặc assembly riêng. Template tổng quát mới chưa dispatch E2E trên GitHub trong lần bàn giao này; kiểm một clip native ngắn trước khi dùng hàng loạt. Không giả định chỉ copy ZIP là các workflow cũ tự thay đổi.

### Cloud + Kaggle

```bash
python tools/host_probe.py --out host.json
python tools/measure_command.py --authorize --phase native_canary --timeout 1800 --out benchmark.json -- python renderctl.py run --batch b001 --out cache/b001
python tools/frame_cadence.py --video PRIVATE_REFERENCE.mp4 --out analysis
# Hoặc thêm --crop W H X Y để phân tích vùng nhân vật (tự xác nhận crop)
```

`host_probe` đo khả năng hiện có, không suy ra hiệu năng Blender. `measure_command` đo wall time và RSS process-tree lấy mẫu trên Linux, có sai số do shared memory/peak ngắn; phải đo VRAM riêng nếu dùng GPU. Đo transport, setup, queue ngoài lệnh nếu phát sinh. Cần nhiều mẫu thật trước khi điền p75, không biến một fixture thành benchmark Blender. `frame_cadence` là công cụ CPU/FFmpeg gợi ý mốc thay đổi theo luma crop, dùng được ở môi trường phân tích Kaggle nếu có FFmpeg. Không phải mô hình pose, không tự đếm bản vẽ tác giả. Có thể chạy CV/ML bổ sung khi được phép, kiểm tra độ tin cậy và ánh xạ timestamp; không tạo ảnh sản xuất bằng AI. Kaggle/API/GPU chưa được xác thực hoặc chạy trong bản này. Không nhúng key/token vào manifest, ZIP, repo public hay prompt; dùng secret store của môi trường đã kết nối, private input nếu có quyền, không tải dữ liệu riêng tư sang nền tảng khác khi chưa được phép.

## 4. Portfolio — điều phối toàn bộ dự án

`tools/portfolio.py` là planner read-only, chưa phải dịch vụ scheduler chạy nền. `capacity_group` phải gộp đúng các repo dùng chung hạn mức tài khoản/pool; cung cấp limit/reserve/active/queued thật, thời điểm snapshot và active_work; không nhân đôi slot theo số repo. Nếu snapshot stale hoặc pool không có chứng cứ runtime/chất lượng/benchmark, không chọn pool đó. Chọn công việc đã ready, priority, estimate end-to-end gồm queue; peak RAM/VRAM/disk phải còn headroom. Mẫu inventory inactive, không phải thông số dịch vụ thật.

```bash
python tools/make_portfolio_tasks.py --project PROJECT --pool github-primary --out tasks.json
# Điền measurements thật theo scope_id và source_lock_id; cấp quyền và đánh dấu ready khi thực sự sẵn sàng.
python tools/make_portfolio_tasks.py --project PROJECT --pool github-primary --pool cloud-native --measurements measurements.json --authorize --ready --out tasks.json
python tools/portfolio.py --inventory inventory.json --tasks tasks.json --out admission.json
```

Để quản lý nhiều project, tạo task list từng project và gộp vào một JSON array, dùng chung inventory. `runtime_identity` của render task là canonical hash từ runtime trong lock, không dùng chuỗi tự đặt. Pool phải xác nhận đúng runtime/backend/driver/quality; thay backend có khác pixel identity thì tạo profile/lock mới và kiểm tra A/B, không trộn receipt tùy tiện. Một coordinator duy nhất làm mới inventory, giữ lease/reservation thật bên ngoài, chọn các task admitted, thực hiện dispatch/run có quyền rồi cập nhật trạng thái. Không coi JSON admission là slot đã được giữ. GitHub template chưa tự đọc portfolio.json; controller phải áp budget vào `limits.runners`, lập wave/manifest phạm vi phù hợp hoặc tích hợp adapter riêng. Cloud chạy lệnh `renderctl.py run` trên batch được chọn với input đã khóa; GitHub xử lý batch được cấp quyền; Kaggle chạy analysis riêng. Bảo toàn source ở checkpoint GitHub, không cần chuyển data reference lên repo.

## 5. Phục hồi và đo hiệu suất

```bash
python tools/status.py --repo OWNER/REPO --run RUN_ID --json status.json
python tools/efficiency.py status.json --out efficiency.json
python tools/artifact_manager.py --snapshot status.json --root artifact-cache
python tools/recovery_plan.py --snapshot status.json --evidence failure-evidence.json --output recovery.json
```

Status lưu `created_at`, `started_at`, `completed_at`, step duration. Efficiency tách tổng job-seconds, union time, queue median/max, lỗi và các step. Không cộng queue+render rồi gọi là thời gian phiên sản xuất, không suy ra Agent idle time/credit khi thiếu telemetry. Nếu có nhiều snapshot, đưa chúng vào cùng lần chạy. Recovery cần log đúng job/attempt; chỉ output recovery proposal. Thu hồi PNG receipts valid, dùng `renderctl.py plan --cache ...` để lập đúng phạm vi thiếu. `artifact_manager` hỗ trợ explicit repo/artifact, kiểm SHA/CRC theo V1; cross-repo reuse cần quyền và receipt khớp. Template `reuse_run_ids` chỉ cùng repo, tối đa 10 run; với dự án dài phải dùng durable cache hoặc adapter đã kiểm chứng. Không tự động failover tài khoản hoặc hủy job. Auto-dispatch/retry service chưa có trong gói.

## 6. QA và final

Mọi `run` lưu receipt đo validation, render subprocess, frame verification. `timeline.py` đếm native verified, per-frame visual/motion review nếu cung cấp review record đúng lock và frame SHA; không suy ra final. Phần scene đã dựng nhưng chưa render cần ghi riêng trong project ledger. Mọi progress phải nêu denominator: scene/frames đã dựng, đã render, đã xem, đã đạt; không dùng phần trăm similarity tự đoán.

Ba nhóm kiểm tra không được bỏ: hình ảnh (silhouette/pose/light/contact), clip chuyển động (timing, gaze, expressions, physics, transitions), toàn cut (frame coverage, audio sync/listening, continuity, decode). Default 3 vòng; nếu người dùng đã cho phép một vòng tổng hợp cho dự án riêng thì đặt `qa_required_rounds:1` ngay trong manifest. Một vòng vẫn phải đủ cả ba nhóm. Giảm hash/open-reopen lặp ở scope không đổi, nhưng không bỏ source hash, asset rights, actual decode, native high-risk contact checks và final review. Các guard đặc thù phải được bảo toàn.

`stage:final` vẫn cần `visual_gate` và `gate_evidence` thực. Assemble xuất `final_candidate.mp4`, không phải `final.mp4`. Sau khi thực sự xem candidate và hoàn thành đủ vòng đã khóa, điền `final-review.json` theo mẫu (unique round IDs, reviewer, evidence, full_video_reviewed, visual/motion/whole_cut/audio PASS hoặc NO_AUDIO nếu không có audio, video_sha256, lock_id, không còn blocker), sau đó:

```bash
python tools/final_gate.py --lock render-lock.json --delivery delivery --review final-review.json
```

Công cụ xác nhận review gắn đúng media và policy, không đánh giá thẩm mỹ thay reviewer. Không tự điền PASS, không ghi user approval giả. Chỉ bàn giao final khi thực sự đạt; nếu giới hạn thật thì báo rõ và lưu checkpoint.

## 7. Tệp và kiểm thử

- `renderctl.py`, `runtime/`, `tools/status.py`, `artifact_manager.py`, `recovery_plan.py`: giữ và mở rộng core V1; hướng dẫn cache/scope chi tiết trong `V1_REFERENCE.md` (tên final/workflow ở đó đã được thay thế bằng V2).
- `tools/portfolio.py`, `make_portfolio_tasks.py`, `host_probe.py`, `measure_command.py`, `efficiency.py`, `timeline.py`, `frame_cadence.py`, `final_gate.py`: công cụ mới, chạy từ root.
- `examples/`: mẫu inactive, không secrets. `tests/verify.py` và `tests/verify_v2.py`: 19 + 30 kiểm tra fixture, gồm encode/decode thật. `evidence/`: kết quả local, không phải proof render Blender trên Cloud/GitHub/Kaggle.
- `FILES.sha256`: kiểm tra toàn bộ gói bằng `sha256sum -c FILES.sha256`.

Đây là nâng cấp công cụ dùng chung. Phần tích hợp live scheduler, đo Blender trên từng backend, Kaggle API và remote dispatch/recovery vẫn cần làm theo project thực và quyền thực tế. Không có lời hứa mức tăng tốc cụ thể trước benchmark.
