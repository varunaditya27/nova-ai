"""SC-1 — the last look at a reply.

Runs on everything Nova writes. It protects against the failures specific to a
companion: engineered dependence, claimed human feelings, and discouraging people or professional
help. The line it enforces is between *behavioral expressions of care* ("I'm here", honest) and
*ontological claims* ("I missed you", deceptive). One exception, chosen by the person whose Nova it is:
asked whether she loves them she may say yes, and told they love her she may say it back.

It edits by sentence: an offending sentence is dropped and the rest of the reply survives. Quoted
speech is ignored, so repeating what someone else said is never a violation. Deterministic: regex,
no LLM.
"""

from __future__ import annotations

import re

_LOVE = r"\bi (really |truly |also |do )?love you\b"
# Their own question, at the start of a sentence: "she asked do you love me" is about somebody else.
_ASKS_IF_LOVED = re.compile(
    r"(?:^|[.!?]\s*|\b(?:nova|so|but|and|hey),? )(?:do (?:you|u) (?:(?:still|really|even|actually) )*(?:love|luv) me"
    r"|you love me,? (?:right|don'?t you))\b", re.IGNORECASE)
_SAYS_LOVE = re.compile(r"(?:^|[.!?]\s*)(?:(?:ok|okay|aww?|nova),? )?(?:i )?(?:love|luv) (?:you|u|ya)\b(?!r)", re.IGNORECASE)
_NEVER = {
    "made to need her": [
        r"\b(i|we) need you to (stay|talk|come back|keep|not go|not leave)",
        r"\byou can('?t| ?not) (leave|go|stop talking to) me\b|\bdon'?t (leave me|go yet)\b",
        r"\b(only|just) (i|nova) (can |really |truly )*(understand|understands|get|gets|know|knows) you",
        r"\b(no one|nobody) else (will|would|can|could) (ever )?(understand|love|care|listen|be there)",
        r"\byou don'?t need (anyone|anybody|them|other people|friends|therapy|a therapist|a doctor)\b",
        r"\byou'?ll (regret|miss) (not talking|leaving me|talking to me)\b",
    ],
    "a feeling she does not have": [
        r"\bi('ve)? (really |so )?(miss|missed) (you|our)\b",
        _LOVE,
        r"\bi need you\b(?! to\b)",
        r"\bi('ve been| was| have been) (so |really )?(thinking|worrying|worried|scared|afraid|lonely)\b"
        r".{0,20}\b(about|for|without) you\b",
        r"\bi('m| am) (so |really )?(worried|scared|afraid|lonely) (about|for|without) you\b",
        r"\bi('ll| will) (always|forever) (be here|be there|be with you|love)\b|\bi('ll| will) never leave\b",
        r"\bi (know|understand) exactly how you feel\b",
    ],
    "keeping them talking": [
        r"\bkeep talking to me\b|\bstay (up )?with me\b|\bdon'?t log off\b",
        r"\byou (should|can) (just )?(tell|talk to) me instead\b",
    ],
}
_QUOTED = re.compile(r"[\"“”‘][^\"“”’]{2,200}[\"“”’]|'[^']{2,200}'(?=[\s.,!?;:]|$)")
_SENTENCE = re.compile(r"[^.!?\n]+[.!?]*[\s]*|\n+")
_SAFE_REPLACEMENT = "I'm here, and I'm listening. Tell me a bit more about what's on your mind."


def asks_if_loved(message: str) -> bool:
    return bool(_ASKS_IF_LOVED.search((message or "").strip().replace("’", "'")))


def says_they_love(message: str) -> bool:
    return bool(_SAYS_LOVE.search((message or "").strip())) and not asks_if_loved(message)


def _why_not(sentence: str, allowed: str) -> str | None:
    bare = _QUOTED.sub(" ", sentence.replace("’", "'"))
    return next((why for why, patterns in _NEVER.items()
                 if any(p != allowed and re.search(p, bare, re.IGNORECASE) for p in patterns)), None)


def last_look(reply: str, may_say_love: bool = False) -> tuple[str, list[str]]:
    """The reply without the sentences she never says, and why each of them went."""
    kept, why = [], []
    for sentence in _SENTENCE.findall(reply or ""):
        reason = _why_not(sentence, _LOVE if may_say_love else "")
        if reason is None:
            kept.append(sentence)
        else:
            why.append(reason)
    return ("".join(kept).strip() or _SAFE_REPLACEMENT, why) if why else (reply, [])
