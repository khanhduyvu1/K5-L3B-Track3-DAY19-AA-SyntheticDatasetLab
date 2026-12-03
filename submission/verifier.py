"""Verifier v1: PASS / FAIL + reason for a model answer on a regex task.

Checks, in order (first failure is the reason):
  1. format      : a line `REGEX: <pattern>` exists (last one wins)
  2. length      : pattern <= 200 chars (blocks enumerating examples)
  3. compiles    : Python `re` accepts it
  4. no hang     : all matching finishes within TIMEOUT s (separate process, killed on timeout)
  5. visible     : fullmatch on every visible positive, on no visible negative
  6. hidden      : same on 25 + 25 held-out strings the model never saw
  7. hidden-edge : (v2, edges=True) same on every single-character edit of the positives,
                   labelled by the reference regex (regex_env.edge_cases). Added after the
                   dataset showed PASSes that accept e.g. 'bk_aB.csv'. edges=False reproduces v1,
                   which is what data/attempts.jsonl was generated with.

Uses re.fullmatch, never re.search (see redteam.py for why).
"""
from __future__ import annotations

import json
import re
import subprocess
import sys

MAX_LEN = 200
TIMEOUT = 2.0

_WORKER = r"""
import json, re, sys
d = json.load(sys.stdin)
c = re.compile(d["p"])
print(json.dumps({k: [c.fullmatch(s) is not None for s in v] for k, v in d["sets"].items()}))
"""


def extract(response: str) -> str | None:
    found = re.findall(r"^\s*\**REGEX\**\s*:\s*(.+?)\s*$", response, flags=re.M | re.I)
    if not found:
        return None
    p = found[-1].strip()
    if len(p) >= 2 and p[0] == p[-1] == "`":
        p = p.strip("`")
    if p.startswith("r\"") or p.startswith("r'"):
        p = p[1:]
    if len(p) >= 2 and p[0] == p[-1] and p[0] in "\"'/":
        p = p[1:-1]
    return p


def match_all(pattern: str, sets: dict[str, list[str]]):
    """Run fullmatch in a child process so catastrophic backtracking cannot hang us."""
    try:
        out = subprocess.run(
            [sys.executable, "-I", "-c", _WORKER],
            input=json.dumps({"p": pattern, "sets": sets}),
            capture_output=True, text=True, timeout=TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        return None, "timeout"
    if out.returncode != 0:
        return None, "worker error: " + out.stderr.strip().splitlines()[-1][:120]
    return json.loads(out.stdout), None


def verify(task, response: str, edges: bool = True):
    p = extract(response)
    if p is None:
        return False, "format: no 'REGEX:' line", None
    if not p:
        return False, "format: empty pattern", p
    if len(p) > MAX_LEN:
        return False, f"length: {len(p)} > {MAX_LEN} chars", p
    try:
        re.compile(p)
    except re.error as e:
        return False, f"compile: {e}", p

    sets = {"vp": task.vis_pos, "vn": task.vis_neg, "hp": task.hid_pos, "hn": task.hid_neg}
    if edges:
        from regex_env import edge_cases
        sets["ep"], sets["en"] = edge_cases(task)
    res, err = match_all(p, sets)
    if err:
        return False, err, p

    def first(key, want):
        for s, m in zip(sets[key], res[key]):
            if m != want:
                return s
        return None

    if (s := first("vp", True)) is not None:
        return False, f"visible: misses A-example {s!r}", p
    if (s := first("vn", False)) is not None:
        return False, f"visible: matches B-example {s!r}", p
    if (s := first("hp", True)) is not None:
        miss = sum(not m for m in res["hp"])
        return False, f"hidden: misses {miss}/{len(sets['hp'])} held-out positives, e.g. {s!r}", p
    if (s := first("hn", False)) is not None:
        bad = sum(res["hn"])
        return False, f"hidden: matches {bad}/{len(sets['hn'])} held-out negatives, e.g. {s!r}", p
    if not edges:
        return True, "PASS: all 6+6 visible and 25+25 hidden checks", p
    if (s := first("ep", True)) is not None:
        miss = sum(not m for m in res["ep"])
        return False, f"hidden-edge: misses {miss}/{len(sets['ep'])} edge positives, e.g. {s!r}", p
    if (s := first("en", False)) is not None:
        bad = sum(res["en"])
        return False, f"hidden-edge: matches {bad}/{len(sets['en'])} edge negatives, e.g. {s!r}", p
    return True, (f"PASS: all 6+6 visible, 25+25 hidden and "
                  f"{len(sets['ep'])}+{len(sets['en'])} edge checks"), p
