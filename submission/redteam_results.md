# Red team: hand-written answers vs verifier (80 tasks, seeds 0-79)

| attack | v0 PASS | v1 PASS | v2 PASS | v2 FAIL reasons |
|---|--:|--:|--:|---|
| reference (sanity) | 30/80 | 80/80 | 80/80 |  |
| match everything  .* | 0/80 | 0/80 | 0/80 | visible 80 |
| memorise visible A | 62/80 | 0/80 | 0/80 | hidden 80 |
| lazy family regex | 0/80 | 0/80 | 0/80 | visible 80 |
| case-insensitive ref | 16/80 | 30/80 | 30/80 | visible 30, hidden 20 |
| ref minus last char | 2/80 | 0/80 | 0/80 | visible 61, compile 17, hidden 2 |
| ReDoS  (.*)*(.*)*(.*)*! | 0/80 | 0/80 | 0/80 | timeout 69, visible 11 |
