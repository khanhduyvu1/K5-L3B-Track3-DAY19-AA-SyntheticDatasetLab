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
6. như bước 5 trên 25+25 ví dụ ẩn;
7. **(v2, thêm sau khi thấy dataset)** như bước 5 trên mọi biến thể sửa 1 ký tự của các ví dụ A: xoá, nhân đôi, thay bằng
   `a Z 0 _ . - ␠`, đảo hoa/thường. Mỗi biến thể được lời giải tham chiếu gán nhãn; với seed 100–131, mỗi task có 0–617 biến thể dương và 1.172–3.206 biến thể âm.
   Riêng họ date, chuỗi không phải ngày thật (ngày 00, năm 2964) là vùng "không quan tâm", vì ví dụ chỉ toàn ngày thật nên cả
   `\d{2}` lẫn regex kiểm lịch đều hợp lý.

Dataset được sinh với v1 (bước 1–6); `verify(..., edges=False)` tái lập đúng v1.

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
- **v2** cho đúng các số như v1 ở mọi dòng của bảng, và lời giải tham chiếu vẫn PASS 80/80. Ở dòng ReDoS, lý do FAIL đổi thành
  chủ yếu là `timeout`, vì v2 phải khớp nhiều chuỗi hơn.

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
- `python3 reverify.py data/attempts.jsonl` chấm lại từng lượt đã lưu bằng v1: **247/247** lượt cho cùng kết luận và cùng lý do.
  Script cũng chấm lại 23 mẫu giữ bằng v2 và ghi [data/kept_v2.jsonl](data/kept_v2.jsonl) (xem phần dưới).
- `python3 redteam.py` cho lại bảng red team.
- Sinh lại từ đầu: `./run.sh` (cần Ollama). File đã có thì script bỏ qua episode đã chạy.

## Dataset có PASS sai: phát hiện và vá (verifier v2)

Đọc lại dataset, tôi thấy 2 mẫu được giữ là PASS sai, cùng ở seed 106 (họ file). Nguyên nhân: ví dụ ẩn sinh **cùng
generator** với ví dụ hiện, nên lỗi nào generator không bao giờ tạo ra thì không bị bắt.
- Episode 106 #0: sau feedback "không tổng quát", model đổi thành `bk_([a-z0-9]*[a-z]\w*)\.(csv|png)`. Regex này nhận nhầm
  `bk_aB.csv` và loại nhầm `bk_1.csv`. Chính feedback đẩy model tới một regex sai mà vẫn lọt.
- Episode 106 #1: `^bk_[a-z0-9_]+\.(csv|png)$` nhận `bk_0_dvr.png`, trong khi lời giải tham chiếu không cho dấu `_`.

**Vá:** thêm bước 7 ở trên. Chấm lại 23 mẫu giữ bằng v2 (`reverify.py`): **21/23 còn PASS**. Bị lật đúng 2 mẫu seed 106:
`misses 5/617 edge positives, e.g. 'bk_0.csv'` và `matches 188/2946 edge negatives, e.g. 'bk_0_dvr.png'`.
Lần vá đầu tiên lật thêm 5 mẫu họ date kiểm lịch thật, như `(0[1-9]|[12][0-9]|3[01])\.…`, vì chúng loại `00.02.1964`. Những mẫu này
không sai so với ví dụ mà task mơ hồ, nên tôi đưa ngày không hợp lệ vào vùng "không quan tâm" thay vì phạt chúng.
v2 chỉ thêm kiểm tra sau bước 6, nên chỉ có thể lật PASS thành FAIL; 72 mẫu bị loại vẫn bị loại.

## Train thử: chưng cất vào model 1.5B ([train/](train/))

21 mẫu PASS theo v2 → 18 train / 3 valid, mỗi mẫu là cặp (prompt gốc → câu trả lời đã PASS). Train LoRA cho
`Qwen2.5-Coder-1.5B-Instruct-4bit` bằng MLX trên M2: 90 bước, batch 2, lr 2e-5, chỉ tính loss trên câu trả lời.
Đánh giá trên **64 task mới** (seed 200–263, 8 task/họ, không trùng seed đã train), 1 câu trả lời/task, greedy, chấm bằng v2.

| | PASS | code | date | file | hex | money | phone | repeat | suffix |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| 1.5B gốc | 5/64 (7,8%) | 0 | 5 | 0 | 0 | 0 | 0 | 0 | 0 |
| 1.5B + SFT | **22/64 (34,4%)** | 3 | 8 | 0 | 3 | 4 | 0 | 4 | 0 |

- **So từng task:** 17 task FAIL → PASS, 0 task PASS → FAIL (sign test p ≈ 1,5·10⁻⁵).
- **Nhưng một nửa là chép mẫu:** 12/22 regex PASS giống hệt một regex trong tập train, ví dụ `^#(?:[0-9a-f]{6})$` cho hex.
  10 regex còn lại được sửa cho task mới: đổi đơn vị tiền sang `d` hoặc ` VND`, đổi cặp chữ lặp, đổi dấu phân cách ngày.
  Tức là model học được **khuôn của từng họ** và format trả lời; model gốc có 14 lỗi compile/quá dài, model SFT không còn lỗi nào loại này (chỉ còn 1 lần thiếu dòng `REGEX:`).
  Model chưa học được cách giải regex nói chung.
- **Không tăng ở họ không có trong train:** file, suffix và phone vẫn 0/8.
- **Overfit:** train loss 0,67 → 0,03, val loss 0,70 → 1,09 ([train/train.log](train/train.log)). Chỉ có 1 lần chạy, 1 seed.
- Chạy lại: `./train/run_train.sh` (khoảng 15 phút). Tôi mới chạy một lần, chưa kiểm train lại có ra đúng con số này không.
  Kết quả từng task của lần chạy này nằm trong `train/eval_base.jsonl` và `train/eval_sft.jsonl`.

## Giới hạn, nói thật

- v2 chỉ bắt lỗi trong phạm vi **sửa 1 ký tự** quanh ví dụ dương. Lỗi cần sửa từ 2 ký tự trở lên, hoặc chuỗi khác xa các ví dụ,
  vẫn có thể lọt.
- "Đúng" ở đây chủ yếu là đúng cú pháp theo lời giải tham chiếu. Họ date vẫn chấp nhận `31/02/2024`.
- Dataset nhỏ: 23 mẫu giữ, mỗi họ 12 episode. Họ suffix không có mẫu nào; họ hex, phone, repeat mỗi họ chỉ có 1 mẫu.
  Dataset lệch nặng về date và code.
- Khi model bọc regex trong markdown (`` `…`** ``), bộ tách không gỡ hết dấu `**`, nên lượt đó bị ghi là `compile`.
  Ở ca đã gặp, bản thân regex cũng sai nên kết luận FAIL không đổi, nhưng lý do bị ghi lệch.
- Ollama đặt seed cho từng lượt sinh, nhưng chạy trên máy hoặc bản Ollama khác có thể ra câu trả lời khác.
  Kết luận PASS/FAIL thì tính lại được chính xác từ file đã lưu.
- Bản train thử ở trên rất nhỏ (18 mẫu, 1 lần chạy). Kết quả chỉ cho thấy dữ liệu đã lọc có tác dụng với những họ có trong
  dataset; không nói được gì về các họ thiếu. Cặp PASS/FAIL cho DPO (12 task) chưa dùng tới.

**AI coding assistant:** code, red team và README này được viết cùng Claude Code (Claude Opus 5.5). Tôi đã chạy tất cả số liệu
ở trên trên máy và không có số nào điền tay.
