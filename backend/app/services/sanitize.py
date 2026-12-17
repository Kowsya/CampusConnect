"""Input cleaning (XSS defence in depth - React also escapes on output)."""
import re

_BLOCKS = re.compile(r"<\s*(script|style)[^>]*>.*?<\s*/\s*\1\s*>", re.I | re.S)
_TAGS = re.compile(r"<[^>]*>")
_CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def clean_text(value: str) -> str:
    value = _CTRL.sub("", value)
    value = _BLOCKS.sub("", value)
    value = _TAGS.sub("", value)
    return value.strip()
