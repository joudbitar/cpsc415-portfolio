"""The spoken form of a written answer: no color codes, no markdown, at most three sentences (spec.md, Week 7, behavior 5)."""
import re

import colors

LINK = re.compile(r"\[([^\]]+)\]\([^)]*\)")
MARKS = re.compile(r"\*\*|__|`|^#+\s*|^[-*]\s+", re.MULTILINE)
END = re.compile(r"(?<=[.!?])\s+")


def for_speech(answer: str, sentences: int = 3) -> str:
    text = MARKS.sub("", LINK.sub(r"\1", colors.plain(answer))).strip()
    return " ".join(s.strip() for s in END.split(text)[:sentences])
