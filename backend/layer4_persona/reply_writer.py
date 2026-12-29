"""The reply: one model call, then a deterministic polish that takes out what anybody would say. Only when nothing of her own
is left does the model try again, twice at most. Told what was wrong it did worse, so it is told where to go instead."""

from __future__ import annotations

import re
from collections.abc import Callable

from backend.layer4_persona.reply_brief import (
    ASK_NOTHING,
    BORROWED,
    ReplyBrief,
    beside,
    build_system_prompt,
    voice_examples,
)

# (system, history, message) -> reply text. Raises when the model is unreachable.
ChatFn = Callable[[str, list, str], str]

_SPEAKER = re.compile(r"^\s*(you|nova|assistant)\s*:\s*", re.IGNORECASE)
_NEXT_SPEAKER = re.compile(r"\n\s*(them|user|human)\s*:.*\Z", re.IGNORECASE | re.DOTALL)
_ECHOED_NOTE = re.compile(r"\(?note to nova\b[^)\n]*\)?", re.IGNORECASE)
_PLACEHOLDER = re.compile(r"\[(current|today'?s?|your|insert|user'?s?|the)?\s*[a-z' ]{2,30}\]|\{[a-z_ ]+\}",
                          re.IGNORECASE)
_SENTENCE = re.compile(r"(?:[^.!?\n]|(?<=\b[DM]r)\.|(?<=\bMrs)\.|(?<=\bMs)\.|[.!?](?=[\w,]))+[.!?…]*[\"')\]]*[ \t]*"
                       r"|[.!?]+[ \t]*|\n+")
# Filler a small model falls back on. Dropped only when something real is left to say.
_STOCK = re.compile(
    r"^\W*((i'?m|i am) (always )?here (for you|to (listen|help|chat|support))"
    r"|(let me know|feel free|don'?t hesitate|remember,? (i'?m|you'?re not alone))"
    r"|(how|what) (else )?can i (help|assist|do for)|is there anything (else|specific)"
    r"|(i )?hope (your day|you'?re|this helps|you have|that helps)|(please )?take care( of yourself)?\b"
    r"|if you (need|want|ever need) (anything|to talk|someone)|i understand (how|that|your)"
    r"|it'?s (completely |totally |perfectly )?(okay|normal|natural|important) to"
    r"|good for you\b"
    r"|([\w'\u2019]+ ){1,6}(must|can) (have )?(be|been|feel|felt) ((so|really|pretty|very) )?"
    r"(tough|hard|heavy|rough|difficult|painful|overwhelming|exhausting|a lot)\b"
    r"|it'?s (so |really |always )?(tough|hard|frustrating|never easy) when\b"
    r"|([\w'\u2019]+ ){1,10}(is|was|are|sounds|feels|seems) ((so|really|pretty|always) )?(tough|hard|rough|never easy)\W*$"
    r"|([\w'\u2019]+ ){1,8}(sounds like|is|was) (a|an|such a) ((really|pretty|very) )?(great|wonderful|perfect|lovely"
    r"|amazing|beautiful|(big|huge|great|real|major) (achievement|accomplishment|milestone|step|win))\b"
    r"|(and |so )?how (are|do|did|does) (you|it|that|this) (feel(ing)?|hold(ing)? up|mak(e|ing) you feel)\b"
    r"|you'?re doing (great|amazing|so well)|keep (it up|going)\W*$|i'?m (so )?glad to see your)", re.IGNORECASE)
# What anybody would say to the news. Dropped when the sentence has nothing else in it: "that's amazing!" goes, "that's a
# long way up from the nine you got in January" stays.
_ANYBODY = re.compile(
    r"^\W*((oh|wow|oof|ah|yeah|yes|well|hey)\b\W*)*"
    r"((that|it|this|you) must \w+|(so,? )?(it|that) (just )?(seems|sounds) (like|as)"
    r"|(that|this|it|what)('s| is| was| can be| sounds| feels like)? (an? )?((so|just|really|such|quite|pretty|always) )*"
    r"(an? )?"
    r"(great|awesome|amazing|wonderful|incredible|fantastic|huge|tough|rough|hard|heartwarming|inspiring|exciting|frustrating"
    r"|impressive|tricky|sweet|lovely|big (step|change|jump|improvement))"
    r"|congrat\w*|i('m| am) ((so|really) )*(sorry to hear|happy for you|glad to hear|proud)"
    r"|(great|good|nice|amazing|awesome) (job|work|going)|way to go|keep (it|that|up)"
    r"|you're (really |totally )?(nailing|crushing|killing|making|on fire|on a roll)"
    r"|(so )?(inspiring|heartwarming|impressive|amazing|awesome|fantastic|incredible|wow)\W*$"
    r"|how are you (feeling|coping|holding|dealing|doing)"
    r"|([\w.']+ ){1,3}sounds (like|amazing|great|perfect|nice|good|lovely))\b",
    re.IGNORECASE)
_NOTHING_ELSE = 7            # words after it
_TRIES = 3
_THIN = 5                    # fewer words than this, once the stock is out, is not a reply
_ASKS = re.compile(r"\W*((so|and|but|hey|oh|wait|well)\b\W*)*(who|what|when|where|which|why|how|are|is|was|were|did|do|does"
                   r"|have|has|had|can|could|will|would|should|any)\b", re.IGNORECASE)
_OFFERS = re.compile(r"\W*(how|what) about\b", re.IGNORECASE)          # "how about eggs?" is a suggestion
_CHEER_ALONE = re.compile(r"^\W*(YES|F(?i:inally))\W*$")          # copied from the examples into sad news
_DETAIL = " (Skip the praise and the sympathy: go straight to the detail.)"
_REMEMBER = " (Bring in what you remember.)"

# Cheering at bad news. The reading is right and the note says so, and a 7B model still does it about one time in three. When
# they are hurting, these sentences go like the stock ones do.
_CHEERS = re.compile(
    r"\b(congrat\w*|well done|(great|good|nice) (job|work|news|to hear)"
    r"|that'?s (great|amazing|awesome|fantastic|wonderful|good)|(a )?(decent|solid|respectable) (score|result|mark)"
    r"|(isn'?t|not) (that |so |too |as )?bad( at all)?|(big )?step forward|small steps?|((great|amazing) |that'?s )progress"
    r"|keep (it up|at it|going)"
    r"|so glad|proud of you|at least you|(it'?s|that'?s) a start|better than (nothing|zero)|more than a? ?zero)\b",
    re.IGNORECASE)
_NOT_GOOD_NEWS = " (That was not good news to them. Do not cheer, praise or look for an upside.)"


def _stock(sentence: str) -> bool:
    sentence = sentence.replace("\u2019", "'")
    anybody = _ANYBODY.search(sentence)
    return bool(_STOCK.search(sentence)) or bool(anybody and len(sentence[anybody.end():].split()) < _NOTHING_ELSE)


def _questions(pieces: list[str], limit: int) -> list[str]:
    """Keep the first question, or none. A small model asks two or three at once, which reads as an intake form. Next to a
    real one, "A letter?" and "The final round, huh?" are only her saying it back."""
    questions = [n for n, p in enumerate(pieces) if p.rstrip().endswith("?") and not _OFFERS.match(p)]
    real = [n for n in questions if _ASKS.match(pieces[n])] or questions
    return [p for n, p in enumerate(pieces) if n not in real[limit:]]


def _own_words(text: str, *, bad_news: bool = False, glad: bool = True, questions: int = 1,
               whole: bool = False) -> tuple[str, str]:
    """The text without role echoes, and what is left of it without stock filler and extra questions. Code is left alone, and
    so is the answer to "do you remember": what looks like filler in it may be the thing they asked for."""
    text = _NEXT_SPEAKER.sub("", _SPEAKER.sub("", _ECHOED_NOTE.sub("", text or "").strip())).strip()
    if not glad and "```" not in text:                # also in an answer from memory: "YES." before a death
        text = "".join(p for p in _SENTENCE.findall(text) if not _CHEER_ALONE.match(p)).strip()
    if whole or "```" in text:
        return text, text
    kept = [p for p in _SENTENCE.findall(text) if p.isspace() or not (_stock(p) or bad_news and _CHEERS.search(p))]
    own = "".join(_questions(kept, questions)).strip() or "".join(_questions(kept, 1)).strip()
    return text, own


def polish(text: str) -> str:
    """What she says in her own words; all of it when there is nothing else in it."""
    text, own = _own_words(text)
    return own if re.search(r"\w", own) else text


def _not_borrowed(reply: str, held: str) -> str:
    """Without the sentences about things that are only in the examples. "Did you take the one with the balcony?" was asked
    of somebody who had never mentioned a flat."""
    words = [w for w in BORROWED if not re.search(rf"\b{w.split()[-1]}\b", held, re.IGNORECASE)]
    if not words:
        return reply
    foreign = re.compile(rf"\b(?:{'|'.join(words)})\b", re.IGNORECASE)
    return "".join(p for p in _SENTENCE.findall(reply) if not foreign.search(p)).strip()


def write_reply(message: str, brief: ReplyBrief, history: list, chat_fn: ChatFn) -> str:
    """The finished reply. Model errors propagate: the orchestrator owns how to say so honestly."""
    system, message = build_system_prompt(brief), beside(message, brief)
    held = " ".join([system, message, *(turn["content"] for turn in history)])
    if not brief.remembering:                      # other people's lives must not be in reach of "what did I tell you?"
        history = [*voice_examples(), *history]

    def attempt(aside: str = "") -> tuple[str, str]:
        said = _not_borrowed(chat_fn(system, history, message + aside), held)
        return _own_words(said, bad_news=brief.bad_news, glad=brief.good_news,
                          questions=0 if ASK_NOTHING in brief.moment else 1,
                          whole=brief.remembering or bool(brief.looking_back))

    text, own = attempt()
    aside = (_NOT_GOOD_NEWS if brief.bad_news else _DETAIL) + (_REMEMBER if brief.memories else "")
    for _ in range(_TRIES - 1):
        if own == text or len(own.split()) >= _THIN:
            break
        text, own = max((text, own), attempt(aside), key=lambda t: len(t[1]))
    reply = own or _SENTENCE.findall(text or " ")[0].strip()       # nothing but stock, three times: one line of it will do
    if not reply or _PLACEHOLDER.search(reply):
        retry = system + "\n\nWrite the actual words. Never leave a blank or a bracketed placeholder."
        reply = polish(chat_fn(retry, history, message))
        reply = _PLACEHOLDER.sub("", reply).strip()
    if not reply:
        raise RuntimeError("the model returned an empty reply twice")
    return reply
