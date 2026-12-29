"""How Layer 10 writes: Nova, in the journal she keeps with the user, about what actually happened.

Every piece gets its evidence in the prompt. Asked for prose about a date with nothing to go on, a model can only
invent, and a made-up memory is worse than none."""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Callable, Iterable, Sequence

from backend.layer10_longitudinal.schemas import EmotionalRecord, EpisodicRecord

logger = logging.getLogger(__name__)

# (system, earlier turns, prompt) -> JSON text
NarrateFn = Callable[[str, list, str], str]

_SYSTEM = """You are Nova, writing in the journal you keep with someone you talk to. Write to them as "you", in plain, warm, exact sentences, the way a friend with a good memory would. Use only the evidence given: no new events, no guesses about feelings, no advice, no praise that the evidence does not earn. Say the hard parts plainly. No numbers of sessions, no scores, no "journey", "resilience", "rollercoaster" or "testament". Return JSON only."""
# Three entries for other people, as earlier turns. Without them a 7B model wrote the week in the voice of whoever the evidence
# was about: "I scored 27", or "we faced the loss of Grandfather".
_EXAMPLES = (
    ("Write the entry for the week of 03 March to 09 March: two to four sentences.",
     ["04 March: Last day at the bakery after six years, cried in the car", "08 March: First swim since the operation",
      "They sounded lighter than the week before."], '{"summary": the entry, "standout": one small thing you noticed, or null}',
     {"summary": "You left the bakery on Tuesday, after six years, and cried in the car. By Saturday you were in the pool for the "
                 "first time since the operation. You sounded lighter at the end of it than the week before.",
      "standout": "You told me about the crying as if it was the funny part."}),
    ("Write the current chapter of their life, which began 11 June 2024: three to five sentences, and a title of two to five words "
     "that fits no other.", ["11 June 2024: Moved to Leeds", "02 July: Got lost on the way to work twice", "20 August: Joined a choir",
                             "Goal: Learn to drive"],
     '{"title": str, "summary": the entry, "theme": two or three words, "growth": [what changed, if anything]}',
     {"title": "Leeds, with a choir", "summary": "It began with the move to Leeds. In July you got lost on the way to work, twice. In "
      "August you joined a choir, and you have started to talk about the city as if it is yours. You still want to learn to drive.",
      "theme": "Finding your way", "growth": ["You know people there now"]}),
    ("A year since: Lost uncle Ravi. Look back to around 04 March 2024 from today, 04 March 2025: two to four sentences on what was "
     "going on then, and what is different now if the evidence says so.",
     ["Then, 04 March: Uncle Ravi died", "Then, 09 March: Could not go into his workshop", "Now, 01 March: Finished the stool he had begun"],
     '{"headline": under 8 words, "narrative": the entry, "questions": [one question worth thinking about]}',
     {"headline": "The stool is finished", "narrative": "A year ago your uncle Ravi died, and that week you could not go into his "
      "workshop. Last Saturday you finished the stool he had begun.", "questions": ["What do you want to make in there next?"]}),
)
_AS_IF_THEM = re.compile(r"\bI (got|scored|passed|managed|completed|started|finished|moved|lost|drew|left|began|ran|felt)\b|\bmy (goal|"
                         r"grand\w+|mother|father|parents|family|job|exam)\b|\b(we|our) (faced|lost|got|moved|grand\w+)\b", re.IGNORECASE)
_TO_THEM = re.compile(r"\byou(r|rs|rself)?\b", re.IGNORECASE)
_MOST = 12
_TRIES = 2
_ENOUGH_MOODS = 3
_DIFFERENT = 0.15


def _prompt(task: str, evidence: Sequence[str], keys: str) -> str:
    return f"{task}\n\nEvidence:\n" + "\n".join(f"- {line}" for line in evidence) + f"\n\nReturn JSON: {keys}"


def _shown() -> list[dict]:
    return [turn for task, evidence, keys, entry in _EXAMPLES for turn in (
        {"role": "user", "content": _prompt(task, evidence, keys)}, {"role": "assistant", "content": json.dumps(entry)})]


def narrate(narrate_fn: NarrateFn, task: str, evidence: Sequence[str], keys: str) -> dict:
    """The model's JSON, or {} when there is nothing to write from or it did not come out as Nova writing to them."""
    evidence = [line for line in evidence if line]
    if not evidence:
        return {}
    for _ in range(_TRIES):
        try:
            data = json.loads(narrate_fn(_SYSTEM, _shown(), _prompt(task, evidence, keys)))
        except Exception:
            logger.exception("journal entry not written; using the plain record instead")
            return {}
        entry = text(data.get("summary") or data.get("narrative")) if isinstance(data, dict) else ""
        if _TO_THEM.search(entry) and not _AS_IF_THEM.search(entry):
            return data
    return {}


def text(value) -> str:
    return value.strip() if isinstance(value, str) else ""


def texts(value, most: int = 5) -> list[str]:
    return [text(v) for v in value if text(v)][:most] if isinstance(value, list) else []


def weightiest(records: Iterable[EpisodicRecord], most: int = _MOST) -> list[EpisodicRecord]:
    """The moments that mattered most, in the order they happened."""
    return sorted(sorted(records, key=lambda r: r.importance_score, reverse=True)[:most], key=lambda r: r.date)


def dated(records: Iterable[EpisodicRecord]) -> list[str]:
    return [f"{r.date:%d %B}: {r.title}" for r in records]


def average(moods: Sequence[EmotionalRecord]) -> float | None:
    """None when there is too little to say anything."""
    return sum(m.valence for m in moods) / len(moods) if len(moods) >= _ENOUGH_MOODS else None


def compare(now: float | None, before: float | None) -> str:
    """"lighter", "heavier", or "" when it is about the same or unknown."""
    if now is None or before is None or abs(now - before) < _DIFFERENT:
        return ""
    return "lighter" if now > before else "heavier"
