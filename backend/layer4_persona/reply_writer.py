"""SC-6 — the Reply Writer: one model call, then a deterministic polish (architecture doc §8).

Replaces the draft-then-refine pair (Agents 4a/4b). On the 7B model that ships, the second pass
halved the speed and made replies worse: it dropped facts, re-inserted them as "To be clear: ...",
and could not know the date. Tone is now part of the brief instead of a repair step.
"""

from __future__ import annotations

import re
from collections.abc import Callable

from backend.layer4_persona.reply_brief import ReplyBrief, build_note, build_system_prompt, voice_examples

# (system, history, message) -> reply text. Raises when the model is unreachable.
ChatFn = Callable[[str, list, str], str]

_SPEAKER = re.compile(r"^\s*(you|nova|assistant)\s*:\s*", re.IGNORECASE)
_NEXT_SPEAKER = re.compile(r"\n\s*(them|user|human)\s*:.*\Z", re.IGNORECASE | re.DOTALL)
_ECHOED_NOTE = re.compile(r"\(?note to nova\b[^)\n]*\)?", re.IGNORECASE)
_PLACEHOLDER = re.compile(r"\[(current|today'?s?|your|insert|user'?s?|the)?\s*[a-z' ]{2,30}\]|\{[a-z_ ]+\}",
                          re.IGNORECASE)
_SENTENCE = re.compile(r"(?:[^.!?\n]|[.!?](?=[\w,]))+[.!?…]*[\"')\]]*[ \t]*|[.!?]+[ \t]*|\n+")
# Filler a small model falls back on. Dropped only when something real is left to say.
_STOCK = re.compile(
    r"^\W*((i'?m|i am) (always )?here (for you|to (listen|help|chat|support))"
    r"|(let me know|feel free|don'?t hesitate|remember,? (i'?m|you'?re not alone))"
    r"|(how|what) (else )?can i (help|assist|do for)|is there anything (else|specific)"
    r"|(i )?hope (your day|you'?re|this helps|you have|that helps)|(please )?take care( of yourself)?\b"
    r"|if you (need|want|ever need) (anything|to talk|someone)|i understand (how|that|your)"
    r"|it'?s (completely |totally |perfectly )?(okay|normal|natural|important) to"
    r"|(that|it|this|you) must (be|have been|feel|have felt) "
    r"|(and |so )?how (are|do|did|does) (you|it|that|this) (feel(ing)?|hold(ing)? up|mak(e|ing) you feel)\b"
    r"|you'?re doing (great|amazing|so well)|keep (it up|going)\W*$|i'?m (so )?glad to see your)", re.IGNORECASE)


# Cheering at bad news. The reading is right and the note says so, and a 7B model still does it about one time in three.
_CHEERS = re.compile(
    r"\b(congrat\w*|well done|(great|good|nice) (job|work|news|to hear)"
    r"|that'?s (great|amazing|awesome|fantastic|wonderful|good)"
    r"|(isn'?t|not) (that |so |too )?bad( at all)?|big step( forward)?|(great|amazing) progress|keep (it up|at it|going)"
    r"|so glad|proud of you)\b", re.IGNORECASE)
_NOT_GOOD_NEWS = " (That was not good news to them. Do not cheer, praise or look for an upside.)"


def _one_question(pieces: list[str]) -> list[str]:
    """Keep the first question. A small model asks two or three at once, which reads as an intake form."""
    kept, asked = [], False
    for piece in pieces:
        if piece.rstrip().endswith("?"):
            if asked:
                continue
            asked = True
        kept.append(piece)
    return kept


def polish(text: str) -> str:
    """Strip role echoes, stock filler and extra questions. Code blocks pass through untouched."""
    text = _NEXT_SPEAKER.sub("", _SPEAKER.sub("", _ECHOED_NOTE.sub("", text or "").strip())).strip()
    if "```" in text:
        return text
    pieces = _SENTENCE.findall(text)
    kept = _one_question([p for p in pieces if p.isspace() or not _STOCK.search(p)])
    cleaned = "".join(kept).strip()
    return cleaned if re.search(r"\w", cleaned) else text


def write_reply(message: str, brief: ReplyBrief, history: list, chat_fn: ChatFn) -> str:
    """The finished reply. Model errors propagate: the orchestrator owns how to say so honestly."""
    system, message = build_system_prompt(brief), message + build_note(brief)
    if not brief.remembering:                      # other people's lives must not be in reach of "what did I tell you?"
        history = [*voice_examples(), *history]
    reply = polish(chat_fn(system, history, message))
    if brief.bad_news and _CHEERS.search(reply):
        reply = polish(chat_fn(system, history, message + _NOT_GOOD_NEWS))
    if not reply or _PLACEHOLDER.search(reply):
        retry = system + "\n\nWrite the actual words. Never leave a blank or a bracketed placeholder."
        reply = polish(chat_fn(retry, history, message))
        reply = _PLACEHOLDER.sub("", reply).strip()
    if not reply:
        raise RuntimeError("the model returned an empty reply twice")
    return reply
