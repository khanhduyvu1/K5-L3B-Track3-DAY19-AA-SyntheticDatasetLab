# Stats for data/attempts.jsonl

Total episodes 96, kept 23, rejected 72, duplicate PASS dropped 1.

## qwen2.5-coder:7b

- episodes: 96 (32 tasks x {3: 32} episodes/task, up to 3 turns, temperature 0.8)
- PASS: 24/96 = 25.0% (on turn 1: 19/96 = 19.8%)
- tasks with >=1 PASS: 15/32; with both PASS and FAIL: 12/32
- kept after dedupe: 23 (dropped 1 duplicate regexes)

| family | episodes | PASS | pass rate |
|---|--:|--:|--:|
| code | 12 | 6 | 50% |
| date | 12 | 10 | 83% |
| file | 12 | 3 | 25% |
| hex | 12 | 1 | 8% |
| money | 12 | 2 | 17% |
| phone | 12 | 1 | 8% |
| repeat | 12 | 1 | 8% |
| suffix | 12 | 0 | 0% |

PASS by turn: turn 1: 19, turn 2: 3, turn 3: 2

| reason of last turn (FAIL) | episodes |
|---|--:|
| visible | 51 |
| compile | 13 |
| format | 4 |
| hidden | 4 |
