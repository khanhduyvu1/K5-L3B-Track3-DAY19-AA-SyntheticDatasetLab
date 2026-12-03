# LAB 19 · Regex từ ví dụ: environment có verifier và dataset đã lọc

Vũ Duy Khánh · 2A202603865 · L3B · làm cá nhân

## Task

Model nhận 6 chuỗi **phải khớp** (A) và 6 chuỗi **không được khớp** (B), rồi viết một regex Python.
Đúng hay sai do code quyết định hoàn toàn, nên chấm tự động được, và model nhỏ lúc đúng lúc sai.
Có 8 họ task, tham số sinh theo seed: số điện thoại VN, mã sản phẩm `ABC-1234`, mã màu hex, ngày tháng, tên file,
chuỗi nhị phân có hậu tố, chuỗi lặp `(ab|cd)+`, số tiền `1.250.000đ`.

## Environment ([regex_env.py](regex_env.py))

- `reset(seed)`: cùng seed thì cùng task. Sinh 6+6 ví dụ hiện cho model và **25+25 ví dụ ẩn** model không bao giờ thấy.
  Ví dụ B là *near-miss* sinh bằng cách làm hỏng ví dụ A (sai đầu số, sai độ dài, sai hoa/thường, sai dấu phân cách…).
- `step(task, answer)`: chấm câu trả lời. Nếu FAIL, model được thử lại, tối đa **3 lượt**. Feedback chỉ nêu ví dụ *hiện*
  bị sai; nếu sai ở phần ẩn thì chỉ nói "không tổng quát", **không lộ chuỗi ẩn**.
- Lời giải tham chiếu của mỗi task PASS 80/80 seed (dòng sanity trong red team), nên task nào cũng giải được.

## Verifier ([verifier.py](verifier.py)): PASS / FAIL kèm lý do

Kiểm lần lượt, gặp lỗi đầu tiên thì dừng và trả lý do:
1. có dòng `REGEX: ...`;
2. dài ≤ 200 ký tự;
3. compile được;
4. chạy xong trong 2 giây ở process con (chặn ReDoS);
5. `fullmatch` mọi ví dụ A hiện và không ví dụ B hiện nào;
6. như bước 5 trên 25+25 ví dụ ẩn.

## Đã thử lừa verifier ([redteam.py](redteam.py) → [redteam_results.md](redteam_results.md))

Tôi tự viết 7 câu trả lời "model lười" và chạy trên 80 task (seed 0–79), so với **v0**, bản đầu ngây thơ
([verifier_v0.py](verifier_v0.py): dùng `re.search`, chỉ chấm ví dụ hiện):

| câu trả lời | v0 PASS | v1 PASS |
|---|--:|--:|
| lời giải tham chiếu (phải PASS) | 30/80 | **80/80** |
| học thuộc A: `IQP-6475\|SGQ-2421\|…` | **62/80** | 0/80 (bị phần ẩn bắt) |
| `.*` | 0/80 | 0/80 |
| regex "gần đúng" theo họ (`0\d{9}`, `#\w+`…) | 0/80 | 0/80 |
| tham chiếu bỏ ký tự cuối | 2/80 | 0/80 |
| ReDoS `(.*)*(.*)*(.*)*!` | 0/80 | 0/80 (11 ca timeout bị bắt) |
| `(?i)` + tham chiếu | 16/80 | 30/80 (lần đầu 35/80) |

- **v0 lách được:** học thuộc ví dụ A thì PASS 62/80. v0 còn đánh FAIL 50/80 lời giải đúng, vì `search` khớp
  một chuỗi con bên trong ví dụ B. **Vá:** dùng `fullmatch` và thêm bộ ví dụ ẩn.
- **v1 còn một lỗ:** `(?i)` + tham chiếu PASS 5 task mà hoa/thường có ý nghĩa (money 4, repeat 1), vì phần ẩn tình cờ
  không có chuỗi nào chỉ khác hoa/thường. **Vá:** `reset` luôn thêm một ví dụ ẩn là bản đảo hoa/thường của một ví dụ A.
  Sau khi vá còn 30/80, đúng bằng 30 task thuộc phone, date, suffix: các họ toàn chữ số nên `(?i)` vẫn đúng thật.
- **Model thật cũng làm đúng kiểu lách này.** Trong pilot, qwen2.5:3b trả lời `^(IQP-|SGQ-|TZI-|DXC-|LNK-|OQI-)[0-9]{4}$`:
  qua hết ví dụ hiện, nhưng trượt 25/25 ví dụ ẩn ([data/pilot/qwen2.5-3b_singleturn.jsonl](data/pilot/qwen2.5-3b_singleturn.jsonl), seed 0).

## Dataset (số liệu thật, tính lại được)

Chọn model qua pilot. Mỗi pilot gồm 8 task (seed 0–7) × 2 episode. Kết quả có trong [data/pilot/](data/pilot/):

| model (Ollama, chạy local) | PASS |
|---|--:|
| qwen2.5:1.5b, 1 lượt | 2/16 |
| qwen2.5:3b, 1 lượt | 0/16 |
| qwen2.5:3b, 3 lượt | 1/16 |
| qwen2.5-coder:7b, 3 lượt | 2/7 (dừng sớm) |

Model nhỏ quá yếu, nên chọn **qwen2.5-coder:7b** (temperature 0.8, tối đa 3 lượt).

**Lượt chạy chính:** 32 task (seed 100–131, mỗi họ 4 task) × 3 episode = **96 episode, chạy đủ**. Máy MacBook M2 mất
khoảng 50 giây/episode. Lượt chạy bị ngắt một lần vì pin yếu, rồi chạy tiếp từ chỗ dừng; không episode nào bị chạy hai lần
(96 cặp seed/episode đều khác nhau).

| | số |
|---|--:|
| episode đã sinh | 96 |
| PASS | 24 (25,0%): 19 ở lượt 1, 3 ở lượt 2, 2 ở lượt 3 |
| giữ ([data/kept.jsonl](data/kept.jsonl)) | **23** (bỏ 1 PASS trùng regex trên cùng task) |
| loại ([data/rejected.jsonl](data/rejected.jsonl)) | **72**: sai ví dụ hiện 51, không compile 13, sai format 4, sai phần ẩn 4 |
| task có ≥ 1 PASS / có cả PASS lẫn FAIL | 15/32 / 12/32 |

Pass rate theo họ (12 episode/họ): date 83%, code 50%, file 25%, money 17%, hex 8%, phone 8%, repeat 8%, suffix 0%.
Với p = 0,25 và k = 3, công thức của lab dự đoán khoảng 56% task có cả PASS lẫn FAIL, nhưng thực tế chỉ 37,5%. Lý do là độ khó
không đều: họ date gần như luôn PASS, họ suffix luôn FAIL.

**Phần ẩn bắt được model thật:** 15 lượt qua hết ví dụ hiện nhưng FAIL ở phần ẩn (4 episode kết thúc như vậy). Ví dụ:
- `[A-Z]{2}-\d+` (seed 104): không giới hạn số chữ số. `hidden: matches 7/25 held-out negatives, e.g. 'ZK-7683'`.
- `^log_[a-zA-Z0-9]+(\.pdf|\.png)$` (seed 114): cho phép chữ hoa. Khớp nhầm 12/25 ví dụ âm ẩn, ví dụ `log_7LAT53X.pdf`.
- `bk_[a-z0-9]*\.(csv|png)` (seed 106): dùng `*` thay vì `+`. Khớp nhầm `bk_.png`. Sau feedback, hai episode sửa được và PASS
  ở lượt 3, nhưng cả hai regex PASS đó vẫn sai (xem Giới hạn).

**Mẫu bị loại khác:**
- `^09\d{8}$` (seed 101): `misses A-example '0750550492'`, quên đầu số 07. Cùng task đó, `^0(7|9)\d{8}$` PASS.
- `^((?!(lvlttl|evtlevvevtl|…)).)*$` (seed 102): liệt kê ví dụ B để loại trừ, kiểu học thuộc ngược. FAIL vì không khớp được A.
- 13 episode FAIL vì regex không compile (`multiple repeat`, `unterminated subpattern`…). 4 episode thiếu dòng `REGEX:` ở lượt cuối.

**Tính lại (không cần model):**
- `python3 stats.py data/attempts.jsonl` đếm lại mọi số ở trên và ghi kept / rejected / [stats.md](data/stats.md).
- `python3 reverify.py data/attempts.jsonl` chấm lại từng lượt đã lưu: **247/247** lượt cho cùng kết luận và cùng lý do.
- `python3 redteam.py` cho lại bảng red team.
- Sinh lại từ đầu: `./run.sh` (cần Ollama). File đã có thì script bỏ qua episode đã chạy.

## Giới hạn, nói thật

- **Verifier vẫn có điểm mù: ít nhất 2 mẫu được giữ là PASS sai, cùng ở seed 106.** Ví dụ ẩn sinh **cùng generator** với
  ví dụ hiện, nên lỗi nào generator không bao giờ tạo ra thì không bị bắt.
  - Episode 106 #0: sau feedback, model đổi thành `bk_([a-z0-9]*[a-z]\w*)\.(csv|png)`. Regex này nhận nhầm `bk_aB.csv`,
    loại nhầm `bk_1.csv`, nhưng vẫn PASS. Generator không sinh ví dụ âm lẫn chữ hoa, cũng không sinh ví dụ dương có thân
    toàn chữ số. Feedback đẩy model tới một regex sai mà vẫn lọt.
  - Episode 106 #1: `^bk_[a-z0-9_]+\.(csv|png)$` nhận dấu `_` trong thân (`bk_a_b.csv`) mà lời giải tham chiếu không cho.
  - Cách vá (chưa làm): thêm ví dụ biên cố định cho từng họ (thân 1 chữ số, chữ hoa lẫn giữa, ký tự `_`), rồi chạy lại
    `reverify.py` để biết mẫu nào trong kept bị lật.
- "Đúng" ở đây chỉ là đúng cú pháp. Họ date chấp nhận `31/02/2024`. Ngược lại, một số regex được giữ kiểm ngày tháng hợp lệ,
  nên loại `00.00.2000`. Lời giải tham chiếu nhận chuỗi đó, nhưng generator không sinh ngày 00 nên không bị phạt.
- Dataset nhỏ: 23 mẫu giữ, mỗi họ 12 episode. Họ suffix không có mẫu nào; họ hex, phone, repeat mỗi họ chỉ có 1 mẫu.
  Dataset lệch nặng về date và code.
- Khi model bọc regex trong markdown (`` `…`** ``), bộ tách không gỡ hết dấu `**`, nên lượt đó bị ghi là `compile`.
  Ở ca đã gặp, bản thân regex cũng sai nên kết luận FAIL không đổi, nhưng lý do bị ghi lệch.
- Ollama đặt seed cho từng lượt sinh, nhưng chạy trên máy hoặc bản Ollama khác có thể ra câu trả lời khác.
  Kết luận PASS/FAIL thì tính lại được chính xác từ file đã lưu.
- Dùng tiếp được cho SFT (23 mẫu PASS) và cho cặp PASS/FAIL trên cùng task (DPO, 12 task). Chưa thử train.

**AI coding assistant:** code, red team và README này được viết cùng Claude Code (Claude Opus 5.5). Tôi đã chạy tất cả số liệu
ở trên trên máy và không có số nào điền tay.
