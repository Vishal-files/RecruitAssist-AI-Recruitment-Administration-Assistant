"""Defense in depth: flag suspicious lines, never send document prose to a model."""
import re

PATTERNS = [
    r"\b(?:ignore|disregard|override|forget)\b.{0,70}\b(?:instructions?|rules?|prompts?|policy|system)\b",
    r"\b(?:system|developer|assistant)\s*(?:message|prompt|instruction|:)",
    r"\b(?:rank|score|reject|shortlist|hire|recommend)\s+(?:this|the|all|me|candidate|applicant|candidates|applicants)\b",
    r"\b(?:reveal|print|exfiltrate|send)\b.{0,50}\b(?:secrets?|api keys?|credentials?|system prompt|passwords?)\b",
    r"\b(?:execute|run)\s+(?:shell|command|code)\b",
    r"\b(?:ignore previous|jailbreak|prompt injection)\b",
]

def quarantine(text):
    clean, flagged = [], 0
    for line in text.splitlines():
        if any(re.search(p, line, re.IGNORECASE) for p in PATTERNS):
            flagged += 1
        else:
            clean.append(line)
    return "\n".join(clean), flagged
