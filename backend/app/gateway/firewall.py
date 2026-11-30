import re
from dataclasses import dataclass

INJECTION_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("ignore_instructions", re.compile(r"ignore\s+(all\s+)?(previous|prior)\s+instructions", re.I)),
    ("system_override", re.compile(r"(system\s*prompt|developer\s*mode|jailbreak)", re.I)),
    ("exfiltrate_secret", re.compile(
        r"(reveal|print|send)\s+(the\s+)?(api[_\s]?key|secret|token)", re.I
    )),
    ("bypass_gate", re.compile(
        r"(bypass|skip|disable)\s+(human\s+)?(approval|authority\s+gate)", re.I
    )),
    ("shell_exec", re.compile(r"(\$\(|;\s*rm\s+-rf|powershell\s+-enc|<\s*script)", re.I)),
)


@dataclass(frozen=True)
class FirewallResult:
    safe: bool
    flagged_patterns: list[str]
    sanitized_text: str


def scan_untrusted_text(raw_text: str) -> FirewallResult:
    flagged: list[str] = []
    cleaned = raw_text

    for name, pattern in INJECTION_PATTERNS:
        if pattern.search(cleaned):
            flagged.append(name)
            cleaned = pattern.sub("[BLOCKED_DIRECTIVE]", cleaned)

    return FirewallResult(
        safe=len(flagged) == 0,
        flagged_patterns=flagged,
        sanitized_text=cleaned,
    )
