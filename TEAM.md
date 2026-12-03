# Team

LAB 19 · Dataset từ environment của bạn. Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

Hai phần: **environment** (task + verifier) và **dataset** (sinh → chấm → lọc). Nộp ba thứ: code, dataset, README một trang. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Thông tin nhóm

- Tên nhóm (`TenNhom`, không dấu, không khoảng trắng): VuDuyKhanh
- Lớp: `L3B`
- Nơi nộp (repo, notebook hoặc thư mục; hình thức tự do, miễn người khác mở ra và hiểu được): thư mục [submission/](submission/) trong repo này, đọc [submission/README.md](submission/README.md) trước
- Task nhóm chọn: viết regex Python từ ví dụ khớp / không khớp (8 họ task), verifier chấm bằng `fullmatch` trên ví dụ hiện và ví dụ ẩn

## Thành viên

Họ tên đầy đủ và MSSV của mọi thành viên. Nhóm một người chỉ điền dòng 1; nhóm hai người để trống dòng 3.

Vai do nhóm tự chia theo hai phần của lab:

- **Environment:** task, `reset` / action / `step`, chỗ model làm việc.
- **Verifier:** code trả PASS hoặc FAIL kèm lý do, và một ca đã thử lừa verifier (kết quả, và cách vá nếu lách được).
- **Dataset và README:** số lượt sinh, số giữ, vài mẫu bị loại kèm lý do, giới hạn còn thiếu.

| STT | Họ và tên | MSSV | Vai |
| --: | --------- | ---- | --- |
|   1 | Vũ Duy Khánh | 2A202603865 | Environment, Verifier, Dataset và README (làm cá nhân) |
|   2 |           |      |     |
|   3 |           |      |     |

## Cá nhân

Mỗi thành viên tự viết một mục bên dưới (chép mẫu, đổi tiêu đề thành họ tên không dấu và MSSV, ví dụ `## NguyenVanAn-20241234`).

## VuDuyKhanh-2A202603865

### Phần việc phụ trách

Cả hai phần (làm cá nhân).
- Phần 1: [regex_env.py](submission/regex_env.py), [verifier.py](submission/verifier.py), [verifier_v0.py](submission/verifier_v0.py), [redteam.py](submission/redteam.py).
- Phần 2: [generate.py](submission/generate.py), [stats.py](submission/stats.py), [reverify.py](submission/reverify.py), [run.sh](submission/run.sh), [data/](submission/data/).

### Đóng góp cụ thể

- **Task:** model viết regex Python từ 6 ví dụ phải khớp và 6 ví dụ không được khớp, có 8 họ task sinh theo seed. Model được thử tối đa 3 lượt; feedback không lộ ví dụ ẩn.
- **Verifier kiểm:** dòng `REGEX:`, độ dài ≤ 200, compile được, timeout 2 giây ở process con, rồi `fullmatch` trên 6+6 ví dụ hiện và 25+25 ví dụ ẩn.
- **Ca đã thử lừa (80 task):**
  - v0 (`re.search`, chỉ ví dụ hiện) bị lừa: học thuộc ví dụ A PASS 62/80. Vá: dùng `fullmatch` và thêm ví dụ ẩn, sau vá còn 0/80.
  - Thêm `(?i)` vào lời giải tham chiếu lách được 5 task mà hoa/thường có ý nghĩa. Vá: luôn có một ví dụ ẩn đảo hoa/thường. Sau vá chỉ còn PASS ở các họ toàn chữ số, nơi `(?i)` đúng thật.
  - `.*`, regex lỏng, ReDoS: đều FAIL.
- **Dataset:** qwen2.5-coder:7b chạy local qua Ollama, 32 task × 3 episode. Sinh 96 episode, PASS 24 (25%), giữ 23 (bỏ 1 trùng), loại 72 (sai ví dụ hiện 51, không compile 13, sai format 4, sai phần ẩn 4). Có 15 lượt qua hết ví dụ hiện nhưng bị phần ẩn bắt. Tự phát hiện ít nhất 2 mẫu PASS sai (seed 106) do điểm mù của generator; đã ghi trong README, chưa vá.
- **AI coding assistant:** dùng Claude Code (Claude Opus 5.5) để viết code và README. Mọi số liệu đều do chạy thật trên máy.

### Bằng chứng

- **Tính lại:**
  - `cd submission && python3 stats.py data/attempts.jsonl` cho 96 sinh / 23 giữ / 72 loại / 1 trùng.
  - `python3 reverify.py data/attempts.jsonl` cho 247/247 lượt chấm lại khớp.
  - `python3 redteam.py` cho lại bảng trong [redteam_results.md](submission/redteam_results.md).
- **Đã chạy đủ** 96/96 episode (bị ngắt một lần vì pin yếu, chạy tiếp từ chỗ dừng, không trùng episode). `./submission/run.sh` sinh lại từ đầu nếu xoá file dữ liệu.
- **Chưa làm:** vá điểm mù của verifier bằng ví dụ biên cố định, và train thử trên dataset.
