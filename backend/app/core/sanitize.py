"""Input sanitization and content safety utilities."""

import re

# ── HTML / script tag stripping ──────────────────────────────────

_HTML_TAG_RE = re.compile(r"<[^>]*>", re.IGNORECASE)


def strip_html(text: str) -> str:
    """Remove HTML/XML tags from user input.

    Does NOT escape — strips entirely so the raw text remains clean.
    """
    return _HTML_TAG_RE.sub("", text)


# ── Content safety ───────────────────────────────────────────────

# Common patterns that indicate abuse or prompt injection attempts
_SENSITIVE_PATTERNS: list[tuple[str, str]] = [
    # Prompt injection / jailbreak markers
    (r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions?", "prompt injection"),
    (r"system\s*:\s*you\s+are\s+now", "role override"),
    (r"<\|im_start\|>|<\|im_end\|>", "token injection"),
    # Excessive repetition (spam)
    (r"(.)\1{100,}", "excessive repetition"),
]


def check_content_safety(text: str) -> tuple[bool, str | None]:
    """Check user input for safety concerns.

    Returns:
        (is_safe, reason) — True if safe, or False with the reason.
    """
    for pattern, label in _SENSITIVE_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            return False, f"Content flagged: {label}"
    return True, None


def sanitize_user_input(text: str) -> str:
    """Clean user-provided text: strip HTML, normalize whitespace, trim.

    Safe to call on any user input field (message, nickname, memory content, etc.).
    """
    # Strip HTML tags
    cleaned = strip_html(text)
    # Normalize whitespace (collapse multiple spaces/newlines)
    cleaned = re.sub(r"\s+", " ", cleaned)
    # Trim
    return cleaned.strip()
