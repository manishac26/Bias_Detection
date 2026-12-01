"""Text helpers shared by the classifier, evidence locator, and API."""

from __future__ import annotations

import re

_SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?])\s+|\n+")
_WORD = re.compile(r"[A-Za-z0-9][A-Za-z0-9'\-]*")


def analysis_text(scenario: str, reasoning: str) -> str:
    """The text actually assessed: reasoning when present, else the scenario."""
    return reasoning.strip() if reasoning.strip() else scenario.strip()


def analysis_text_from_record(record: dict) -> str:
    """Return the exact model input for a canonical dataset record.

    Training, threshold selection, evaluation, and inference must all use the
    same field policy.  A raw ``text`` field is only a fallback for records that
    lack scenario and reasoning fields.
    """
    scenario = str(record.get("scenario") or "")
    reasoning = str(record.get("reasoning") or "")
    text = analysis_text(scenario, reasoning)
    if text:
        return text
    return str(record.get("text") or "").strip()


def word_count(text: str) -> int:
    return len(_WORD.findall(text))


def split_sentences(text: str) -> list[tuple[int, int, str]]:
    """Return (start, end, sentence) with offsets into ``text``.

    Sentence boundaries are newlines and whitespace following ``.``, ``!`` or
    ``?``.  The returned offsets always delimit the exact substring.
    """
    if not text:
        return []

    spans: list[tuple[int, int, str]] = []
    cursor = 0
    for match in _SENTENCE_BOUNDARY.finditer(text):
        _append_sentence(text, cursor, match.start(), spans)
        cursor = match.end()
    _append_sentence(text, cursor, len(text), spans)
    return spans


def _append_sentence(
    text: str, start: int, end: int, spans: list[tuple[int, int, str]]
) -> None:
    raw = text[start:end]
    if not raw.strip():
        return
    left = len(raw) - len(raw.lstrip())
    right = len(raw) - len(raw.rstrip())
    real_start = start + left
    real_end = end - right
    spans.append((real_start, real_end, text[real_start:real_end]))


def assess_context(
    scenario: str,
    reasoning: str,
    *,
    min_chars: int = 40,
    min_words: int = 8,
) -> tuple[bool, str]:
    """Return (sufficient, human-readable reason).

    Short or vague statements are deliberately abstained on rather than being
    forced into a bias category.
    """
    text = analysis_text(scenario, reasoning)
    if not text:
        return False, "No scenario or reasoning text was supplied."

    if reasoning.strip():
        focus = reasoning.strip()
        source = "reasoning"
    else:
        focus = scenario.strip()
        source = "scenario (no separate reasoning was supplied)"

    chars = len(focus)
    words = word_count(focus)
    if chars < min_chars or words < min_words:
        return (
            False,
            f"The {source} is too short or too vague for a reliable assessment "
            f"({chars} characters, {words} words; minimum {min_chars} characters "
            f"and {min_words} words).",
        )
    return True, ""
