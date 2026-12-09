"""Keep keys out of text that leaves the process (UI, logs, errors, model replies)."""

from __future__ import annotations

from typing import Optional


def redact(text: str, *secrets: Optional[str], mask: str = "[REDACTED]") -> str:
    """``text`` with every non-empty ``secret`` replaced by ``mask``. Longest first, so a key
    that contains another is masked whole."""
    if not text:
        return text
    for secret in sorted({s for s in secrets if s}, key=len, reverse=True):
        text = text.replace(secret, mask)
    return text
