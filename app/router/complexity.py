import re

from app.router.policy import ComplexityLevel, RoutingDecision


def evaluate_complexity(prompt: str) -> RoutingDecision:
    """
    Evaluates prompt complexity based on heuristics.
    Returns a score from 0.0 (simplest) to 1.0 (most complex).
    """
    score = 0.0
    reasons = []

    # 1. Length Heuristic
    word_count = len(prompt.split())
    if word_count > 150:
        score += 0.4
        reasons.append("long_prompt")
    elif word_count > 50:
        score += 0.2

    # 2. Code / Technical Detection
    code_indicators = [r'```', r'def ', r'class ',
                       r'import ', r'SELECT ', r'function']
    if any(re.search(pattern, prompt, re.IGNORECASE) for pattern in code_indicators):
        score += 0.5
        reasons.append("code_detected")

    # 3. Reasoning / Logic Keywords
    reasoning_keywords = ['analyze', 'compare',
                          'synthesize', 'architect', 'design', 'evaluate']
    if any(keyword in prompt.lower() for keyword in reasoning_keywords):
        score += 0.3
        reasons.append("reasoning_required")

    # 4. Simple Tasks (Translation, Summarization)
    simple_keywords = ['translate', 'summarize', 'what is', 'define']
    if any(prompt.lower().startswith(kw) for kw in simple_keywords) and score < 0.3:
        score -= 0.2
        reasons.append("simple_task_keyword")

    # Cap score between 0.0 and 1.0
    score = max(0.0, min(1.0, score))

    # Determine Level
    if score < 0.3:
        level = ComplexityLevel.LOW
    elif score < 0.7:
        level = ComplexityLevel.MEDIUM
    else:
        level = ComplexityLevel.HIGH

    return RoutingDecision(
        level=level,
        score=score,
        reason=", ".join(reasons) or "standard_query"
    )
