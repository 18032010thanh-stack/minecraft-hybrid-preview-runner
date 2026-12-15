# GITHUB_RENDER_CONTROL_OPTIMIZED — bắt đầu tại đây

Bộ công cụ độc lập cho Blender hoặc renderer khác. Không chứa cảnh, nhân vật hoặc cấu hình riêng của Roblox. Không tự render khi giải nén. Không coi kỹ thuật PASS là chất lượng hình ảnh PASS.

## 1. Chạy đúng công việc hiện tại
- Đọc MASTER này và manifest/checkpoint của dự án, không đọc toàn bộ lịch sử. Mỗi lỗi có mã shot/frame, nguyên nhân, bằng chứng và trạng thái. Gộp lỗi cùng phụ thuộc; không nghiên cứu lại những thứ đã có.
- Chọn renderer và chất lượng theo video tham chiếu. Ưu tiên GPU nếu có thật và A/B cùng chất lượng đã đạt; GitHub hosted Linux thường cần CPU/software cho EEVEE. Không mặc định hạ samples, FPS, resolution hay đổi engine. Dùng clip ngắn native cho cảnh rủi ro. Thời gian chuẩn bị audio, tài nguyên và phân tích ảnh nên chạy song song với render.
- Đặt bộ công cụ ở root repository dự án (hoặc sửa đường dẫn workflow), tạo nhánh riêng, giữ `authorized:false` trong mẫu. Tạo `render-project.json` từ một mẫu trong `examples/`, điền dữ liệu và dependency thực của dự án, sau khi có yêu cầu render mới bật `authorized:true`. Không sao chép request/approval của dự án khác.

## 2. Pipeline thực thi
Python 3.10+; Pillow, ffmpeg và ffprobe. Cài `python -m pip install -r requirements.txt`. Kiểm tra local bằng `python tests/verify.py` (fixture tự tạo, không chạy render thật hoặc tốn GitHub).

```
python renderctl.py freeze --manifest render-project.json --lock render-lock.json
python renderctl.py plan --lock render-lock.json --cache cache
python renderctl.py run --lock render-lock.json --plan render-plan.json --batch b001 --out cache/b001
# Chạy các batch còn lại theo render-plan.json, song song trong ngân sách cho phép.
python renderctl.py assemble --lock render-lock.json --cache cache --out delivery
```
`freeze` kiểm tra tập tin, hash, runtime và khóa phạm vi; `plan` lập dải thiếu và batch theo thời gian đo; `run` gọi renderer với argv thật và giữ PNG hợp lệ dù một số frame lỗi; `assemble` chỉ xuất video khi mọi frame đúng hash, đúng thứ tự, đủ FPS, kích thước và decode. Audio nếu cung cấp sẽ được mux; kiểm tra nghe và sync nội dung vẫn bắt buộc. `coverage.json`, `delivery.json`, `batch_receipt.json` là nguồn bằng chứng, không phải báo cáo dài.

GitHub: đặt `.github/workflows/render.yml` đúng thư mục, bật Actions, chọn workflow **Portable Render Control**, chọn branch, bật `authorize` và nếu cần `reuse_run_ids` (các run hợp lệ cùng repo, phân cách dấu phẩy). Template có `workflow_dispatch` duy nhất, `fail-fast:false`, giới hạn concurrency, pin action SHA, lưu output từng batch và ghép lại. Bản template chưa được chạy E2E trực tiếp trên GitHub trong lượt bàn giao; hãy chạy một clip nhỏ của dự án hiện tại trước production. Không cần GitHub workflow riêng cho mỗi shot. Job dependency tùy dự án phải được cài trước renderer; manifest không chứa secret. Script Blender chỉ hỗ trợ Linux x64 archive tar.xz, version/checksum/url được khai báo; renderer ngoài Blender cần adapter/cài runtime riêng.

## 3. Hợp đồng cache và scope
- `shared_dependencies`: script renderer, thư viện dùng chung, HDRI, shader, rig, asset global, OCIO, cấu hình ánh sáng. Nếu chưa chứng minh dependency closure, đưa tất cả nguồn liên quan vào shared. `shots[].dependencies` là asset/bake/scene cục bộ, bao gồm file liên kết ngoài, texture, cache simulation. Không dựa vào tên file hoặc timestamp. Hash file một lần trong một snapshot, rehash lần sau. Không để output/cache vào glob.
- `quality_identity`, `runtime.identity`, `settings`, `command`, hash input, shot ID, FPS, độ phân giải và số frame nguồn xác định pixel key. Không đưa run/task/attempt vào pixel key. Khóa runtime/driver/backend và seed; với render nondeterministic, không coi pixel identity là đảm bảo byte-identical. Hai output khác byte cho cùng key bị từ chối, không chọn tùy tiện. Có thể thêm công cụ canonical pixel compare riêng, chỉ sau khi benchmark.
- `range_mode:"whole"` mặc định: shot/stateful effect render nguyên range; một frame thiếu => render lại shot. Chỉ dùng `independent` sau khi chứng minh frame không phụ thuộc thứ tự render, physics đã bake hoặc có cache, và đối chiếu cùng frame ở các shard khác nhau. Không tái sử dụng ảnh bị lỗi thẩm mỹ chỉ vì hash đúng. `stage:final` cần `visual_gate` và `gate_evidence` thực, không giả PASS. Kết quả encode vẫn NOT_REVIEWED cho tới khi xem video hoàn chỉnh.
- Dùng `seconds_per_frame` từ mẫu native thực của từng cảnh, tách first-frame/setup, dùng p75 khi biến động. `runners` là giới hạn không phải slot bảo đảm; `batch_seconds` mục tiêu, không cắt shot stateful; nếu vượt 256 matrix, chia wave rõ hoặc tăng batch duration. Bắt đầu 1 canary, đo tải, mở matrix có ngân sách; job chậm ưu tiên trước. Không tái render do lỗi thông báo.

## 4. Theo dõi, retry, và bàn giao
```
python tools/status.py --repo OWNER/REPO --run RUN_ID --json status.json
python tools/artifact_manager.py --snapshot status.json --root artifact-cache
python tools/artifact_manager.py --snapshot status.json --root artifact-cache --sync ARTIFACT_ID
python tools/recovery_plan.py --snapshot status.json --output recovery.json
```
Chỉ chạy với ID thật. Các công cụ trên kế thừa mã đã xác minh V10, bỏ repo mặc định. Khi connector trả ZIP, `--ingest ARTIFACT_ID ZIP` cần digest API. Chỉ retry lỗi transient có log của đúng job/attempt; lỗi deterministic sửa trước, giữ output độc lập. Plan là read-only, không tự dispatch. Không busy-poll, đọc status+artifact cùng một lần ở checkpoint. Workflow mẫu có thể tải lại prior frames trên job assemble vì runner tách biệt; nếu dữ liệu lớn ưu tiên lưu local durable cache, transfer theo ID và tránh nén lại PNG.

## 5. Chất lượng và cải tiến
1. So sánh ảnh tham chiếu thật: silhouette, camera, asset, màu/ánh sáng, continuity. 2. Clip native: timing, contact, biểu cảm, blink, lip sync, vật lý, chuyển cảnh. 3. Full cut: audio/TTS/SFX/caption, frame coverage, decode, xem thật. Ghi từng lỗi và phạm vi ảnh hưởng. Không tự ghi user approval.
Benchmark trước/sau cùng source, scene, runtime, settings, worker; ghi first/following frames, setup/queue/upload riêng. Test pixel diff và flicker/motion; chỉ chuyển renderer/profile khi chất lượng đạt. Nếu thay phương pháp tốt hơn, cập nhật manifest + benchmark chứ không tuân thủ máy móc.

## 6. Chỉ mục
- `renderctl.py`: freeze, plan, native cache, resume, run, assemble; đã thử local end-to-end.
- `runtime/`: runtime installer và tải các run được chỉ định; shell syntax đã kiểm; installer generic chưa chạy GitHub E2E.
- `.github/workflows/render.yml`: template manual dispatch; YAML đã parse.
- `examples/`: manifest chưa authorize, fixture 60 frame, mẫu Blender.
- `tests/verify.py`, `evidence/local_benchmark.json`: benchmark thật và kết quả test; không suy ra tốc độ Blender hay credit.
- `tools/`: status, artifact_manager, recovery_plan từ V10.
