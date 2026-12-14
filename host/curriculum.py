"""Curriculum limits for the standalone Minna no Nihongo Elementary 2 app."""
from __future__ import annotations

MIN_LESSON = 26
MAX_LESSON = 50
DEFAULT_LESSON = 26


def clamp_lesson(value: object, default: int = DEFAULT_LESSON) -> int:
    try:
        return max(MIN_LESSON, min(MAX_LESSON, int(value)))  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return default


def lesson_id(value: object) -> str:
    return f"{clamp_lesson(value):03d}"
