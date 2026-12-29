"""The note-taker, asked for everything at once, often files "we have a daughter, Zoya" as a moment and no fact. Facts
are what every reply is told, so a message that sounds like it states one and yielded none is asked about on its own."""
from __future__ import annotations

import json
import re

from api.writers.outdated import A_CHANGE
from backend.layer2_memory.keeper_checks import stems

_STATES_ONE = re.compile(
    r"\b(i'?m (?:a(?! (?:bit|little|lot)\b)|an|the|\d)|i am (?:a|an|\d)|"
    r"i (?:work|live|study|teach|run|own|take|play|retired|love|hate|like|prefer|"
    r"can'?t stand|have|am learning)|i'?ve (?:been|got)|we (?:have|live|own)|my (?:[\w-]+ ){1,2}(?:is|lives|works|has)|"
    r"(?:his|her|their) name is|(?:our|a) (?:daughter|son|baby)|[\w-]+ years (?:at|with|as|of)|"
    r"(?:i )?used to (?:be|work)|i worked|we'?ve been|separated|divorced|married|engaged)\b", re.IGNORECASE)
_SYSTEM = """What one person just said. Reply with JSON: {"facts": [short third-person sentences]}: what is true about their
life for months or years, such as work, home, family by name, habits and tastes. Something that happened, a mood, a plan
for the day or an opinion about the moment is not one. Often the list is empty."""
_EXAMPLES = [
    ("honestly i'm a night nurse so mornings are useless to me", ["Works as a night nurse"]),
    ("our son Idris is four and he will not sleep", ["Has a son called Idris, four years old"]),
    ("my dad lives in Cork now, we talk every week", ["Their dad lives in Cork"]),
    ("they let me go today, after six years driving for the depot", ["Drove for a depot for six years"]),
    ("different shift from next week, mornings not evenings", ["Works morning shifts"]),
    ("i have had the worst afternoon", []),
    ("i like how quiet it is tonight", []),
]


def add_lasting(app, message: str, notes) -> None:
    """Fills ``notes.facts`` when it is empty and the message sounds like it should not be."""
    text = message.replace("’", "'")
    stated = _STATES_ONE.search(text) or A_CHANGE.search(text)
    if notes.facts or notes.changed or text.rstrip().endswith("?") or not stated:
        return
    history = [turn for said, facts in _EXAMPLES for turn in (
        {"role": "user", "content": said}, {"role": "assistant", "content": json.dumps({"facts": facts})})]
    try:
        facts = json.loads(app.read_json(_SYSTEM, history, message)).get("facts") or []
    except (ValueError, AttributeError):                          # not JSON, or not an object: the moment still stands
        return
    said = stems(message)
    notes.facts = [f.strip()[:300] for f in facts if isinstance(f, str) and stems(f) & said]   # not an example, copied
