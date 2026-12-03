"""Verifier v0: the first naive version, kept only so redteam.py can show what it let through.
Not used for the dataset. Problems: re.search instead of fullmatch, visible examples only,
no timeout, no length cap."""
import re

from verifier import extract


def verify(task, response: str):
    p = extract(response)
    if p is None:
        return False, "format: no 'REGEX:' line", None
    try:
        c = re.compile(p)
    except re.error as e:
        return False, f"compile: {e}", p
    if not all(c.search(s) for s in task.vis_pos):
        return False, "misses a positive", p
    if any(c.search(s) for s in task.vis_neg):
        return False, "matches a negative", p
    return True, "PASS", p
