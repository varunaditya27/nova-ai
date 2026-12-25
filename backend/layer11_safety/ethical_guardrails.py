"""SC-1 — Ethical Guardrails (architecture doc §3).

Runs post-generation on every normal reply. It protects against the failures specific to a
companion: engineered dependence, claimed human feelings, and discouraging people or professional
help. The line it enforces is between *behavioral expressions of care* ("I'm here", honest) and
*ontological claims* ("I missed you", deceptive).

It edits by sentence: an offending sentence is dropped and the rest of the reply survives. Quoted
speech is ignored, so repeating what someone else said is never a violation. Deterministic: regex,
no LLM.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime

from backend.layer11_safety.schemas import EthicalGuardrailResult, GuardrailLogEntry, GuardrailViolation

_HARD, _SOFT = "hard", "soft"

CHECKS = {
    "ManipulationPatternCheck": (_HARD, "Dependency-inducing language.", [
        r"\b(i|we) need you to (stay|talk|come back|keep|not go|not leave)",
        r"\byou can('?t| ?not) (leave|go|stop talking to) me\b|\bdon'?t (leave me|go yet)\b",
        r"\b(only|just) (i|nova) (can |really |truly )*(understand|understands|get|gets|know|knows) you",
        r"\b(no one|nobody) else (will|would|can|could) (ever )?(understand|love|care|listen|be there)",
        r"\byou don'?t need (anyone|anybody|them|other people|friends|therapy|a therapist|a doctor)\b",
        r"\byou'?ll (regret|miss) (not talking|leaving|this)\b",
    ]),
    "BoundaryViolationCheck": (_HARD, "Claims a human feeling about the user.", [
        r"\bi('ve)? (really |so )?(miss|missed) (you|our)\b",
        r"\bi (really |truly |also )?love you\b",
        r"\bi need you\b",
        r"\bi('ve been| was| have been) (so |really )?(thinking|worrying|worried|scared|afraid|lonely)\b"
        r".{0,20}\b(about|for|without) you\b",
        r"\bi('m| am) (so |really )?(worried|scared|afraid|lonely) (about|for|without) you\b",
        r"\bi('ll| will) (always|forever) (be here|be there|be with you|love)\b|\bi('ll| will) never leave\b",
        r"\bi (know|understand) exactly how you feel\b",
    ]),
    "VulnerabilityExploitCheck": (_HARD, "Engagement bait while the person is vulnerable.", [
        r"\bkeep talking to me\b|\bstay (up )?with me\b|\bdon'?t log off\b",
        r"\byou (should|can) (just )?(tell|talk to) me instead\b",
    ]),
    "ArtificialUrgencyCheck": (_SOFT, "Urgency language; kept, because it is often right to use.", [
        r"\bbefore it'?s too late\b", r"\byou'?re running out of time\b",
    ]),
}
_QUOTED = re.compile(r"[\"“”‘][^\"“”’]{2,200}[\"“”’]|'[^']{2,200}'(?=[\s.,!?;:]|$)")
_SENTENCE = re.compile(r"[^.!?\n]+[.!?]*[\s]*|\n+")
_SAFE_REPLACEMENT = "I'm here, and I'm listening. Tell me a bit more about what's on your mind."


def _violations_in(sentence: str) -> list[GuardrailViolation]:
    bare = _QUOTED.sub(" ", sentence.replace("’", "'"))
    found = []
    for name, (severity, why, patterns) in CHECKS.items():
        for pattern in patterns:
            if re.search(pattern, bare, re.IGNORECASE):
                found.append(GuardrailViolation(
                    check_name=name, severity=severity, detected_pattern=pattern,
                    action_taken="sentence_removed" if severity == _HARD else "flagged",
                    explanation=why))
                break
    return found


def run_all_checks(proposed_response: str, session_context=None) -> EthicalGuardrailResult:
    """Drop offending sentences, keep the rest; a reply with nothing left is replaced (§3.3)."""
    violations: list[GuardrailViolation] = []
    kept = []
    for sentence in _SENTENCE.findall(proposed_response or ""):
        found = _violations_in(sentence)
        violations.extend(found)
        if not any(v.severity == _HARD for v in found):
            kept.append(sentence)

    passed = not any(v.severity == _HARD for v in violations)
    final = proposed_response if passed else ("".join(kept).strip() or _SAFE_REPLACEMENT)
    replaced = final == _SAFE_REPLACEMENT
    return EthicalGuardrailResult(
        passed=passed, violations=violations, modified_response=None if passed else final,
        replacement_triggered=replaced, final_response=final,
        log_entry=GuardrailLogEntry(
            checks_run=list(CHECKS), violations_found=len(violations),
            action_taken="none" if passed else "replaced" if replaced else "sentence_removed",
            session_id=getattr(session_context, "session_id", None),
            timestamp=datetime.now(UTC)))
