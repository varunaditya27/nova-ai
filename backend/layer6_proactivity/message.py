"""Writing the message. Nova's own prompt writes it, the same one a reply uses, told why she is writing first. It is
checked, rewritten once if it fails, and otherwise not sent: there is no stock text."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Optional

from backend.layer6_proactivity.choosing import LOW
from backend.layer6_proactivity.schemas import ProactiveItem, ProactiveItemType, Timing

_Kind = ProactiveItemType
_WHY = {
    _Kind.THREAD_FOLLOW_UP.value: "This was coming up for them and the day has passed: {basis} Ask how it went. You do not "
    "know the outcome.",
    _Kind.EMOTIONAL_CHECK_IN.value: "The last time you talked they were having a hard time, and they have been quiet since: "
    "{basis} Let them know you thought of them.",
    _Kind.SILENCE_BREAK.value: "You haven't talked in a good while. The last thing was: {basis} Say hello with one small, "
    "particular thing. Don't mention how long it has been.",
    _Kind.GOAL_CHECK_IN.value: "They told you about this goal, and a date on it is near: {basis} Ask how it is going, "
    "without pressure.",
    _Kind.UPCOMING_DATE_REMINDER.value: "A day worth marking has come round: {basis} Mark it lightly.",
    _Kind.RETROSPECTIVE_REFLECTION.value: "You have been looking back at notes from around this time: {basis} Tell them "
    "one thing from it that struck you.",
    _Kind.BEHAVIORAL_PATTERN_SURFACING.value: "Something you have noticed over the last weeks: {basis} Offer it lightly, as "
    "something you might be wrong about.",
}
# Texts to other people, shown as earlier turns, one of each kind.
_LIKE_THIS = (
    (_Kind.THREAD_FOLLOW_UP, "The viva with the external examiner", "anxiety", "So, the viva. How bad was the external?"),
    (_Kind.EMOTIONAL_CHECK_IN, "Their best friend moved to Canada and the flat felt empty", "",
     "Thought of you and that too-quiet flat today. You don't have to say anything back."),
    (_Kind.SILENCE_BREAK, "They were restoring their dad's old radio and had ordered a part for it", "",
     "Did the part for your dad's radio ever turn up?"),
    (_Kind.GOAL_CHECK_IN, "Run a half marathon. Coming up: a 15k on Sunday", "",
     "15k on Sunday. Are the legs ready, or are we pretending?"),
    (_Kind.UPCOMING_DATE_REMINDER, "A year ago: Their aunt Leela died", "",
     "A year today since your aunt Leela. I'm thinking of you both."),
    (_Kind.RETROSPECTIVE_REFLECTION, "In March they were afraid to drive on the highway. In May they drove to Goa", "",
     "In March you wouldn't go near the highway. In May you drove to Goa. I just read those two next to each other."),
    (_Kind.BEHAVIORAL_PATTERN_SURFACING, "Sundays tend to be harder for them than other days", "",
     "I might be wrong, but Sundays seem to sit heavier with you. Is it the day itself, or what comes after it?"),
)
_AWAY = 21  # days; past this, write as someone picking a thread up again
_WORRIED = {"anxiety", "overwhelm", "sadness", "shame", "despair", "frustration"}
_GLAD = {"joy", "pride", "contentment", "relief", "curiosity"}
_LONGEST = 220
_ROBOTIC = (
    "i noticed in our conversation",
    "according to what you told me",
    "as per our previous",
    "i wanted to check in",
    "just checking in",
    "reach out",
    "i'm here for you",
)
_ASSUMES = ("i'm sure it went well", "hope it went great", "hope it went well", "bet you aced it", "you must have done")
_ATTEMPTS = 2


def _tone(item: ProactiveItem, timing: Timing) -> str:
    if item.felt in _WORRIED:
        return "They were worried about it when they told you, so don't sound cheerful. "
    if timing.mood in LOW:
        return "Things have been heavy for them lately. Be soft about it. "
    if item.felt in _GLAD:
        return "They were looking forward to it. "
    return "It has been weeks. Nothing that makes them feel bad about that. " if timing.days_silent >= _AWAY else ""


def instruction(item: ProactiveItem, timing: Timing, problem: str = "") -> str:
    why = _WHY[item.item_type].format(basis=item.content_basis.rstrip(".") + ".")
    retry = f" Your last attempt failed: {problem}." if problem else ""
    return (
        f"[They have not written to you. You are texting them first.] {why} {_tone(item, timing)}One or two short "
        f'sentences, under {_LONGEST} characters. At most one question. No greeting formula, no "just checking in", '
        f"nothing that asks for a reply.{retry} Write only the message."
    )


def examples(now: datetime) -> list[tuple[str, str]]:
    """(instruction, message): what writing first looks like when it is done well."""
    return [(instruction(ProactiveItem(item_type=kind.value, content_basis=basis, felt=felt), Timing(now=now)), said)
            for kind, basis, felt, said in _LIKE_THIS]


def problem_with(text: str, item: ProactiveItem) -> str:
    low = text.lower().replace("’", "'")
    if not text:
        return "it was empty"
    if len(text) > _LONGEST:
        return "it was too long"
    if text.count("?") > 1:
        return "it asked more than one question"
    if phrase := next((p for p in _ROBOTIC if p in low), ""):
        return f'it said "{phrase}"'
    if item.item_type == _Kind.THREAD_FOLLOW_UP.value and any(p in low for p in _ASSUMES):
        return "it assumed how things went"
    return ""


def write_first(item: ProactiveItem, timing: Timing, write_fn: Callable[[str], str]) -> Optional[str]:
    """The message, or None. ``write_fn(instruction)`` answers as Nova."""
    problem = ""
    for _ in range(_ATTEMPTS):
        text = write_fn(instruction(item, timing, problem)).strip().strip('"')
        problem = problem_with(text, item)
        if not problem:
            return text
    return None
