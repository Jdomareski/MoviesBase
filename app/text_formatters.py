from __future__ import annotations

import re
import unicodedata

ROMAN_NUMERALS = {
    "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X",
    "XI", "XII", "XIII", "XIV", "XV", "XVI", "XVII", "XVIII", "XIX", "XX",
}

_TOKEN_RE = re.compile(r"(\w+|[^\w\s]+|\s+)", re.UNICODE)


def normalize_for_compare(value: str) -> str:
    text = unicodedata.normalize("NFKD", value or "")
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return " ".join(text.lower().strip().split())


def capitalize_preserve_roman(text: str) -> str:
    """Capitaliza cada palavra preservando artigos iniciais e algarismos romanos."""
    if not text:
        return ""

    parts: list[str] = []
    for token in _TOKEN_RE.findall(text):
        if not token or token.isspace() or not any(ch.isalnum() for ch in token):
            parts.append(token)
            continue

        upper = token.upper()
        if upper in ROMAN_NUMERALS and token.isalpha():
            parts.append(upper)
        else:
            parts.append(token[0].upper() + token[1:].lower())
    return "".join(parts)


def alphabet_bucket_literal(title: str) -> str:
    """Agrupa pela primeira letra literal (sem remover 'The', 'A', 'O', etc.)."""
    cleaned = normalize_for_compare(title).lstrip(" \"'([{")
    if not cleaned:
        return "#"
    first = cleaned[0].upper()
    return first if "A" <= first <= "Z" else "#"


def format_duration(minutes: int | None, mode: str) -> str:
    if minutes is None or minutes <= 0:
        return ""
    if mode == "minutes":
        return f"{minutes} min"
    hours, rem = divmod(minutes, 60)
    if hours == 0:
        return f"{rem} min"
    return f"{hours}h {rem:02d}min"