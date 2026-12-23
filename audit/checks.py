"""Public comparison and training-quality primitives."""
from fractions import Fraction
import json
import re


def _grams(text: str) -> set[tuple[str, ...]]:
    words = re.findall(r"\w+", text.lower())
    if not words:
        return set()
    return {tuple(words[i:i + 5]) for i in range(max(1, len(words) - 4))}


def jaccard_5gram(a: str, b: str) -> Fraction:
    x, y = _grams(a), _grams(b)
    return Fraction(len(x & y), len(x | y) or 1)


def normalized_call(call: dict) -> tuple:
    """Identity of the request and actual return, not of the workspace."""
    args = json.dumps(call["args"], ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return call["tool"], args, call["raw"], call["exit_code"], call["protocol_error"]


def quality_issue(calls: list[dict]) -> str | None:
    if not calls:
        return "no_calls"
    if sum(c["protocol_error"] for c in calls) * 10 >= len(calls):
        return "protocol_error_rate"
    return None
