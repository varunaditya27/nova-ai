"""SC-1 — the few things worth asking someone new (doc §4).

Never a form. A question is offered only when what they just said opens the door to it, at most one a
sitting, never twice, and never about something Nova already knows."""

from __future__ import annotations

import re
from collections.abc import Collection
from dataclasses import dataclass
from typing import Optional

_EARLY_SITTINGS = 3


@dataclass(frozen=True)
class Question:
    about: str
    ask: str
    opens_when: re.Pattern
    also_early: bool = False           # worth asking in the first sittings even without an opening


QUESTIONS = (
    Question("name", "What should I call you?", re.compile(r"\b(hi|hello|hey|heya|yo|namaste)\b", re.I),
             also_early=True),
    Question("life", "Are you a student, or working, or something else entirely?", re.compile(
        r"\b(exams?|study(ing)?|class(es)?|homework|assignments?|college|semester|work(ing)?|job|office|boss|shift|"
        r"deadlines?|stress(ed)?|burnt? out|productiv\w+)\b", re.I)),
    Question("reason", "What made you want to try this?", re.compile(
        r"\b((want|need) to change|turn things around|start over|lonely|by myself|no one to talk to|"
        r"someone to talk to|off my chest)\b", re.I)),
    Question("goal", "Is there something you've been working toward lately?", re.compile(
        r"\b(i want to|i'd like to|i wanna|hoping to|i've been meaning|my plan|planning to)\b", re.I)),
)


def next_question(message: str, sitting: int, settled: Collection[str]) -> Optional[Question]:
    """The question this message opens the door to. ``settled``: already asked, or already known."""
    for question in QUESTIONS:
        if question.about in settled:
            continue
        if question.opens_when.search(message) or (question.also_early and sitting <= _EARLY_SITTINGS):
            return question
    return None
