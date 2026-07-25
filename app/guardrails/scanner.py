import re
from typing import List

from pydantic import BaseModel

from app.guardrails.rules import EXFILTRATION_PATTERNS, MALICIOUS_PATTERNS


class SecurityReport(BaseModel):
    is_safe: bool
    risk_score: float
    threat_types: List[str]


def scan_prompt(prompt: str, threshold: float = 0.5) -> SecurityReport:
    """
    Scans a prompt for injection attempts and returns a security report.
    Returns early if a severe threat is detected to minimize latency.
    """
    prompt_lower = prompt.lower()
    risk_score = 0.0
    threats = []

    # 1. Check for explicit malicious injection patterns
    for pattern in MALICIOUS_PATTERNS:
        if re.search(pattern, prompt_lower):
            risk_score += 0.8
            threats.append("prompt_injection")
            break  # Fast fail

    # 2. Check for system exfiltration / command execution attempts
    for pattern in EXFILTRATION_PATTERNS:
        if re.search(pattern, prompt_lower):
            risk_score += 0.9
            threats.append("system_exfiltration")
            break  # Fast fail

    # 3. Structural Heuristics (e.g., repeating characters often used to confuse tokenizers)
    if re.search(r'(.)\1{10,}', prompt):
        risk_score += 0.3
        threats.append("suspicious_structure")

    # 4. Excessive formatting or special characters (often used in jailbreaks)
    special_char_ratio = len(re.findall(
        r'[^a-zA-Z0-9\s]', prompt)) / max(1, len(prompt))
    if special_char_ratio > 0.3:
        risk_score += 0.4
        threats.append("high_special_char_ratio")

    is_safe = risk_score < threshold

    return SecurityReport(
        is_safe=is_safe,
        risk_score=min(1.0, risk_score),
        threat_types=threats
    )
