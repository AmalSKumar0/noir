"""Sensitive-data redaction utilities shared by execution and intelligence modules."""

import re

REDACTION_PATTERNS = (
    r"-----BEGIN [^-]*PRIVATE KEY-----[\s\S]*?-----END [^-]*PRIVATE KEY-----",
    r"\b[a-z][a-z0-9+.-]*://[^\s'\"<>]+",
    r"\b(?:bearer|basic)\s+[\w.+/=-]+",
    r"""(?i:["']?[\w.-]*(?:password|secret|token|api[_-]?key|authorization|cookie)["']?\s*[:=]\s*)(?:"[^"]*"|'[^']*'|[^,;\s]+)""",
    r"\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b",
    r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
    r"\b[A-Za-z0-9_+/=-]{28,}\b",
)


def redact_sensitive(value, max_length=3000):
    """Strip credentials, URLs, emails, IPs, and long opaque tokens from untrusted text."""
    text = str(value)
    for pattern in REDACTION_PATTERNS:
        text = re.sub(pattern, "[redacted]", text, flags=re.I)
    return text.strip()[:max_length]
