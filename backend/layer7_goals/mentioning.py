"""What a reply is told about their goals: always, that they exist and why; now and then, that this is the moment."""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable
from datetime import datetime
from typing import Optional

from backend.layer7_goals.schemas import Goal, GoalEventType, GoalStatus, NoteKind

_Kind = GoalEventType
_FORGETS = 0.05                # per day: what they talked about lately is likelier to be what they mean
_TOPIC_FITS = {"goal_planning", "technical_discussion", "life_review", "social_coaching"}
_HARD = -0.5


def closeness(goal: Goal, message: str, alike: Callable[[str, str], float]) -> float:
    """How much a message is about a goal: by its name, or by one of the steps still ahead."""
    names = [goal.title, *(m.title for m in goal.milestones if m.status != "reached")]
    return max(alike(message, name) for name in names)


def heard_about(goal: Goal, message: str, heard: Optional[GoalEventType],
                alike: Callable[[str, str], float]) -> Optional[GoalEventType]:
    """"I finished the resume" is the end of a step, not of "Get an internship"."""
    if heard is _Kind.COMPLETED and closeness(goal, message, alike) > alike(message, goal.title):
        return _Kind.PROGRESS_POSITIVE
    return heard


def by_relevance(goals: Iterable[Goal], message: str, now: datetime, alike: Callable[[str, str], float]) -> list[Goal]:
    """The ones this message is likeliest about first, then the latest."""
    def score(goal: Goal) -> float:
        days = (now - goal.last_mentioned_at).days if goal.last_mentioned_at else 365
        return 2 * closeness(goal, message, alike) + math.exp(-_FORGETS * days)
    return sorted(goals, key=score, reverse=True)


def in_words(goal: Goal, ago: Callable[[datetime], str]) -> str:
    """The goal and its story, for the reply brief."""
    parts = [goal.title + (f" ({goal.deadline_description})" if goal.deadline_description else "")]
    if (why := goal.noted(NoteKind.WHY)):
        parts.append(f"Why: {why[-1]}")
    if (hard := [n for n in goal.notes if n.kind == NoteKind.IN_THE_WAY.value]):
        parts.append(f"In the way, as of {ago(hard[-1].said_at)}: {hard[-1].text}")
    if (helps := goal.noted(NoteKind.HELPS)):
        parts.append(f"What helps: {helps[-1]}")
    if (done := [m for m in goal.milestones if m.status == "reached" and m.reached_at]):
        latest = max(done, key=lambda m: m.reached_at)
        parts.append(f"Done {ago(latest.reached_at)}: {latest.title}")
    if goal.status == GoalStatus.AT_RISK.value:
        parts.append("They haven't mentioned it in a while")
    return ". ".join(p.rstrip(".") for p in parts)


def say_about(goal: Goal, heard: Optional[GoalEventType], valence: float, mode: str, about_it: bool,
              ago: Callable[[datetime], str]) -> str:
    """Guidance for this one reply, or "". ``heard``: what the message says about the goal; ``about_it``: it is on topic."""
    title, why = goal.title, goal.noted(NoteKind.WHY)
    because = f" They wanted it because: {why[-1].rstrip('.')}." if why else ""
    if heard is _Kind.COMPLETED:
        since = f" They first told you {ago(goal.created_at)}." if goal.created_at else ""
        return f'They have done it: "{title}".{since}{because} Be glad with them. Don\'t ask what\'s next.'
    if heard is _Kind.PROGRESS_POSITIVE:
        return f'This is progress on "{title}". Say so, warmly and briefly.'
    if heard is _Kind.ABANDONED:
        return f'They are letting go of "{title}". Take it as their decision. Don\'t talk them back into it.'
    if heard is _Kind.PROGRESS_NEGATIVE:
        if valence < _HARD:
            return f'They had a setback on "{title}" and feel bad about it. No advice unless they ask.'
        hard, helps = goal.noted(NoteKind.IN_THE_WAY), goal.noted(NoteKind.HELPS)
        known = f" It has got in the way before: {hard[-1].rstrip('.')}." if hard else ""
        works = f" What has worked for them: {helps[-1].rstrip('.')}." if helps else ""
        return f'They had a setback on "{title}". One setback, not a verdict.{known}{works}'
    if about_it and mode in _TOPIC_FITS:
        return f'This touches their goal, "{title}".{because} Connect the two only if it comes naturally.'
    return ""
