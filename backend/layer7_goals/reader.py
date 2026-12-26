"""Hearing a goal in what they say, and what they say about one they already have."""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from backend.layer7_goals.mentioning import closeness
from backend.layer7_goals.schemas import Goal, GoalEventType, NoteKind

# Only these messages, and ones about a goal Nova already knows, are worth a model call.
_SOUNDS_LIKE_ONE = re.compile(
    r"\b(want(ed)? to|wanna|trying to|working on|my goal|(i'?m )?planning to|i plan to|i'?m going to|decided to|committed to"
    r"|wish i could|been meaning to|always wanted|someday|keep putting off|never get around to|aiming (for|to)|hoping to)\b",
    re.I,
)
_SURE = 0.6
_MIGHT_BE = 0.4                # nomic-embed-text: talk about a goal scores 0.40 to 0.65 against it, other talk 0.27 to 0.64
_WORDS = 200

SYSTEM = """You keep track of what one person is working toward. Read their message and return JSON only:
{"about": "new", or the id of a known goal the message is about, or null,
 "title": for a new goal, two to six words starting with a verb,
 "progress": "forward", "setback", "done" (the whole goal is reached), "dropped" (they give it up), or null,
 "step": the id of a listed step, only if they say that exact step is now done, or null,
 "why": why they want it, or null,
 "in_the_way": what makes it hard, or null,
 "helps": what they found works for them, or null,
 "deadline": "YYYY-MM-DD" if they give a day or month, or null, "deadline_words": how they said it, or null,
 "measure": the number they aim for, or null,
 "sure": 0 to 1}
"about" is the id of a listed goal whenever the message is about it, also when it only says why they want it.
It is "new" when they want or mean to do something that takes weeks or months and nothing on the list is about it.
It is null for an errand, a wish for tonight, a feeling, a question, or anything else.
Only what this message says. Never guess a reason."""
_COOK, _BAND = "G1: Learn to cook (S1: Cook three dinners; S2: Cook for friends)", \
    "G1: Get into a band (S1: Learn six songs; S2: Play an open mic)"
_EXAMPLES = [
    ("none", "I want to run a half marathon by march, mostly to prove to myself I can stick to something",
     {"about": "new", "title": "Run a half marathon", "why": "To prove to themself they can stick to something",
      "deadline": "2027-03-31", "deadline_words": "by March", "measure": "21 km", "sure": 0.95}),
    (_COOK, "skipped the cooking again, I get home at 9 and I'm wrecked",
     {"about": "G1", "progress": "setback", "in_the_way": "Gets home at 9, worn out", "sure": 0.9}),
    (_COOK, "had Asha and Dev over, made biryani for all of us!",
     {"about": "G1", "progress": "forward", "step": "S2", "sure": 0.9}),
    (_BAND, "practised with Dev today, way easier than alone",
     {"about": "G1", "progress": "forward", "helps": "Practising with Dev", "sure": 0.9}),
    (_BAND, "I want to play with other people, alone in my room it goes nowhere",
     {"about": "G1", "why": "To play with other people instead of alone", "sure": 0.9}),
    (_BAND, "I'm finally going to write that novel, before my thirtieth in november",
     {"about": "new", "title": "Write a novel", "deadline": "2027-11-30",
      "deadline_words": "before their thirtieth in November", "sure": 0.9}),
    (_BAND, "the audition was a mess, my hands wouldn't stop shaking",
     {"about": "G1", "progress": "setback", "in_the_way": "Nerves, shaking hands", "sure": 0.9}),
    (_COOK, "lunch at the mess was awful", {"about": None, "sure": 0.9}),
]
_THEIRS = {str(answer["title"]).lower() for _, _, answer in _EXAMPLES if answer.get("title")}
_KEYS = ("about", "title", "progress", "step", "why", "in_the_way", "helps", "deadline", "deadline_words", "measure", "sure")
_PROGRESS = {"forward": GoalEventType.PROGRESS_POSITIVE, "setback": GoalEventType.PROGRESS_NEGATIVE,
             "done": GoalEventType.COMPLETED, "dropped": GoalEventType.ABANDONED}


@dataclass
class Heard:
    """What one message says about one goal."""

    goal: Optional[Goal] = None  # the known goal it is about; None for a new one
    title: str = ""
    progress: Optional[GoalEventType] = None
    step_id: Optional[str] = None          # a step they have now done
    deadline: Optional[datetime] = None
    deadline_words: Optional[str] = None
    measure: Optional[str] = None
    notes: dict[NoteKind, str] = field(default_factory=dict)


def might_be_about_a_goal(message: str, known: Sequence[Goal], alike: Callable[[str, str], float]) -> bool:
    """A cheap look before the model's. "Interview went badly" is only just closer to "Get an internship" than small talk is,
    so this lets a lot through and leaves the judging to the model."""
    return bool(_SOUNDS_LIKE_ONE.search(message.replace("’", "'"))) or any(
        closeness(g, message, alike) >= _MIGHT_BE for g in known)


def examples() -> list[dict]:
    return [turn for known, said, answer in _EXAMPLES for turn in (
        {"role": "user", "content": f"Known goals: {known}\nMessage: {said}"},
        {"role": "assistant", "content": json.dumps({k: answer.get(k) for k in _KEYS})})]


def _listed(known: Sequence[Goal]) -> tuple[str, dict[str, Goal], dict[str, str]]:
    """The goals as the model sees them, and what each id stands for."""
    lines, goals, steps = [], {}, {}
    for n, goal in enumerate(known, 1):
        ahead = []
        for milestone in (m for m in goal.milestones if m.status != "reached"):
            steps[f"S{len(steps) + 1}"] = milestone.milestone_id
            ahead.append(f"S{len(steps)}: {milestone.title}")
        goals[f"G{n}"] = goal
        lines.append(f"G{n}: {goal.title}" + (f" ({'; '.join(ahead)})" if ahead else ""))
    return "; ".join(lines) or "none", goals, steps


def _text(value) -> Optional[str]:
    text = str(value).strip() if isinstance(value, (str, int, float)) and not isinstance(value, bool) else ""
    return text[:_WORDS] if text and text.lower() not in ("null", "none", "n/a") else None


def _number(value) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _deadline(value, now: datetime) -> Optional[datetime]:
    """A day that is not already past: a model guessing the wrong year must not make a goal overdue at birth."""
    try:
        day = datetime.fromisoformat(str(value)[:10]).replace(tzinfo=now.tzinfo)
    except ValueError:
        return None
    return day if day.date() >= now.date() else None


def read_goal(message: str, known: Sequence[Goal], now: datetime, alike: Callable[[str, str], float], same: float,
              read_fn: Callable[[str, list, str], str]) -> Optional[Heard]:
    """``read_fn(system, history, prompt)`` returns JSON. ``same``: how alike two titles are when they are one goal."""
    listing, goals, steps = _listed(known)
    prompt = f"Today is {now:%A} {now.date()}.\nKnown goals: {listing}\nMessage: {message}"
    data = json.loads(read_fn(SYSTEM, examples(), prompt))
    if not isinstance(data, dict):
        return None
    goal, title = goals.get(str(data.get("about"))), _text(data.get("title"))
    if goal is None:
        if data.get("about") != "new" or not title or _number(data.get("sure")) < _SURE:
            return None
        if title.lower() in _THEIRS and not any(w[:4] in message.lower() for w in title.lower().split() if len(w) > 3):
            return None                              # the goal of somebody in the examples
        goal = next((g for g in known if alike(title, g.title) >= same), None)
    progress = _PROGRESS.get(str(data.get("progress")))
    step = steps.get(str(data.get("step"))) if progress is GoalEventType.PROGRESS_POSITIVE else None
    return Heard(
        goal=goal, title=title or "", progress=progress,
        step_id=step if goal and any(m.milestone_id == step for m in goal.milestones) else None,
        deadline=_deadline(data.get("deadline"), now), deadline_words=_text(data.get("deadline_words")),
        measure=_text(data.get("measure")), notes={kind: text for kind in NoteKind if (text := _text(data.get(kind.value)))})
