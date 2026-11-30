import re

SECRET_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"AIza[0-9A-Za-z\-_]{10,}"),
    re.compile(r"sk-ant-[0-9A-Za-z\-_]{10,}"),
    re.compile(r"sk-[0-9A-Za-z\-_]{16,}"),
    re.compile(r"(api[_-]?key|token|secret)\s*[:=]\s*[^\s,;\"']+", re.I),
)


def redact_secrets(text: str, extra_secrets: tuple[str, ...] = ()) -> str:
    redacted = text
    for secret in extra_secrets:
        if secret and len(secret) >= 6:
            redacted = redacted.replace(secret, "[REDACTED]")
    for pattern in SECRET_PATTERNS:
        redacted = pattern.sub("[REDACTED]", redacted)
    return redacted
