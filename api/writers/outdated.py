"""Facts that what they just said has ended without naming them. "Day shifts finally" ends "works nights", and the note
that was taken of the message said neither."""
from __future__ import annotations

import json
import re

from backend.layer2_memory import end
from backend.layer2_memory.audit import AuditEvent, AuditEventType

# Only a message that sounds like something changed is worth the extra model call.
A_CHANGE = re.compile(
    r"\b(quit|moved|moving|finally|any ?more|no longer|stopped|instead|from now|from (?:this|next)|starts?|started|joined|"
    r"left|broke up|been seeing|sold|for good|gave up|given up|graduated|got married|switched|changed|now|again|as of|"
    r"new (?:\w+ )?(?:from|starting)|(?:moved|put) me)\b|\b\w+ not \w+s\b", re.IGNORECASE)
_AIM = re.compile(r"^(wants?|hopes?|plans?|aims?)\b", re.IGNORECASE)      # goals have their own life, in Layer 7
_SYSTEM = """Facts Nova holds about one person, and what that person just said. Reply with JSON: {"over": [ids]},
the facts that are no longer so because of what they said. Usually the list is empty. A new workplace does not end their
profession. A
pause, a bad day, a trip, a smell or somebody else's news ends nothing. When in doubt, leave it out."""
_EXAMPLES = [
    ("F1: Lives in a dorm\nF2: Plays the guitar\nF3: Drives to work", "got the keys to my own place today, and sold the car",
     ["F1", "F3"]),
    ("F1: Works as a chef\nF2: Works the morning batch\nF3: Eats no meat",
     "left the Grand, starting at the Taj on monday, evenings finally", ["F2"]),
    ("F1: Eats no meat\nF2: Has a brother", "the whole office smells of kebabs", []),
    ("F1: Works as a teacher\nF2: Likes long walks", "no time for anything this week, new school is mad", []),
]


def _asked(lines: str, said: str) -> str:
    return f"{lines}\nSaid: {said}"


def retire(app, ctx, facts: list) -> None:
    """``facts``: what was known before this message, closest first. Ones it already touched are left alone."""
    if not A_CHANGE.search(ctx.message):
        return
    open_ = {f"F{n}": f for n, f in enumerate(
        (f for f in facts if not f.is_deprecated and ctx.user_message_id not in f.source_message_ids
         and not _AIM.match(f.statement)), 1)}
    if not open_:
        return
    history = [turn for lines, said, ids in _EXAMPLES for turn in (
        {"role": "user", "content": _asked(lines, said)}, {"role": "assistant", "content": json.dumps({"over": ids})})]
    lines = "\n".join(f"{key}: {f.statement}" for key, f in open_.items())
    try:
        over = json.loads(app.read_json(_SYSTEM, history, _asked(lines, ctx.message))).get("over") or []
    except (ValueError, AttributeError):                          # not JSON, or not an object: leave them all
        return
    for fact in (open_[key] for key in over if isinstance(key, str) and key in open_):
        end(fact, ctx.now)
        app.memories.save_semantic(fact)
        app.audit.append(AuditEvent(user_id=ctx.user_id, timestamp=ctx.now, event_type=AuditEventType.MEMORY_UPDATED,
                                    memory_id=fact.memory_id, session_id=ctx.session_id,
                                    reason="What they said means it is over", triggered_by="keeper"))
