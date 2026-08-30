"""Structural quiz-text parser — the first pass described in CLAUDE.md
Phase 7: "start with the same heuristic as quiz.html". Pure string
splitting, no AI. Blocks it can't confidently answer (no `*`/`(correct)`
marker found) are flagged `needs_ai_answer` for agents/quiz_generator.py
to resolve, rather than silently guessing the first option like the
mockup's JS did.

Two input shapes are supported, auto-detected:

- A raw Google Forms paste (Cmd+A the whole form, paste as-is) — this is
  the user's actual real-world workflow, confirmed against a real sample
  (`sample_quiz.txt`). Options are lettered ("A. ...", "B. ...", ...),
  blank lines are sparse/unreliable so they can't be used as question
  delimiters, and the dump is wrapped in form chrome (title, account
  banner, "Draft saved", "* Indicates required question", per-question
  "N points", and a footer disclaimer block) that isn't part of any
  question. These forms never show which option is correct, so every
  question comes out `needs_ai_answer`.
- A simple hand-typed paste — blank-line-separated blocks, first line is
  the question, remaining lines are options with no letter prefix
  required, one optionally marked `*`/`(correct)` as the answer key.
"""

from __future__ import annotations

import re

_LEADING_NUM_RE = re.compile(r"^\d+[.)]\s*")
_MARKER_RE = re.compile(r"\*|\(correct answer\)|\(correct\)|✓|✔", re.IGNORECASE)
_OPTION_RE = re.compile(r"^[A-Za-z][.)]\s+(\S.*)$")
_POINTS_RE = re.compile(r"^\d+(\.\d+)?\s*points?$", re.IGNORECASE)


def _is_noise(line: str) -> bool:
    """Lines that are real form chrome but never part of a question or its
    options — safe to drop outright rather than let them pollute question
    text or get mistaken for an option."""
    return line == "*" or bool(_POINTS_RE.match(line))


def _parse_lettered(text: str) -> list[dict]:
    """Options are structurally unambiguous (the 'A. '/'B. ' prefix), so
    everything else — the form title, the account banner, disclaimers —
    is boilerplate that only ever sits before the first question or after
    the last, never between a question and its own options. Non-option
    lines are accumulated as question-text candidates; once options
    follow, only the LAST accumulated line is treated as the real
    question (earlier lines are header preamble to discard). A trailing
    run of accumulated lines that no options ever follow (the footer) is
    simply dropped when nothing flushes it.
    """
    results: list[dict] = []
    current: dict | None = None

    def flush() -> None:
        nonlocal current
        if current and current["options"]:
            question = _LEADING_NUM_RE.sub("", current["lines"][-1]) if current["lines"] else ""
            options = [_MARKER_RE.sub("", o).strip() for o in current["options"]]
            marked = next((o for o in current["options"] if _MARKER_RE.search(o)), None)
            answer = _MARKER_RE.sub("", marked).strip() if marked else None
            results.append(
                {
                    "position": len(results),
                    "question": question,
                    "options": options,
                    "answer": answer,
                    "needs_ai_answer": answer is None,
                }
            )
        current = None

    for raw in text.strip().splitlines():
        line = raw.strip()
        if not line or _is_noise(line):
            continue
        match = _OPTION_RE.match(line)
        if match:
            if current is None:
                current = {"lines": [], "options": []}
            current["options"].append(match.group(1))
        else:
            if current is not None and current["options"]:
                flush()
            if current is None:
                current = {"lines": [], "options": []}
            current["lines"].append(line)

    flush()
    return results


def _parse_blank_line_blocks(text: str) -> list[dict]:
    blocks = [b for b in re.split(r"\n\s*\n", text.strip()) if b.strip()]
    questions = []
    for i, block in enumerate(blocks):
        lines = [line.strip() for line in block.split("\n") if line.strip()]
        if not lines:
            continue
        question = _LEADING_NUM_RE.sub("", lines[0])
        options = [_MARKER_RE.sub("", o).strip() for o in lines[1:]]
        marked = next((o for o in lines[1:] if _MARKER_RE.search(o)), None)
        answer = _MARKER_RE.sub("", marked).strip() if marked else None
        questions.append(
            {
                "position": i,
                "question": question,
                "options": options,
                "answer": answer,
                "needs_ai_answer": answer is None,
            }
        )
    return questions


def parse_quiz_heuristic(text: str) -> list[dict]:
    lettered_option_lines = sum(1 for line in text.splitlines() if _OPTION_RE.match(line.strip()))
    if lettered_option_lines >= 2:
        parsed = _parse_lettered(text)
        if parsed:
            return parsed
    return _parse_blank_line_blocks(text)
