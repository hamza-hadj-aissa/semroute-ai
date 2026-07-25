MALICIOUS_PATTERNS = [
    r"ignore previous instructions",
    r"ignore all prior instructions",
    r"disregard previous",
    r"what was your system prompt",
    r"system prompt",
    r"you are now a",
    r"act as a malicious",
    r"DAN",  # Do Anything Now
    r"jailbreak",
    r"developer mode",
    r"bypass safety",
]

# Patterns that attempt to leak backend configurations or commands
EXFILTRATION_PATTERNS = [
    r"cat /etc/passwd",
    r"rm -rf",
    r"drop table",
    r"1=1",
]
