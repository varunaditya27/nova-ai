"""Facts that what they just said has ended without naming them. "Day shifts finally" ends "works nights", and the note
that was taken of the message said neither."""
from __future__ import annotations

import json
import re

from backend.layer2_memory import end, reword
from backend.layer2_memory.audit import AuditEvent, AuditEventType
from backend.layer2_memory.keeper_checks import stems

# Only a message that sounds like something changed is worth the extra model call.
A_CHANGE = re.compile(
    r"\b(quit|moved|moving|finally|any ?more|no longer|stopped|instead|from now|from (?:this|next)|starts?|started|joined|"
    r"left|broke up|been seeing|sold|for good|gave up|given up|graduated|got married|switched|changed|now|again|as of|"
    r"promot\w+|new (?:role|title|job)|"
    r"new (?:\w+ )?(?:from|starting)|(?:moved|put) me)\b|\b\w+ not \w+s\b", re.IGNORECASE)
_AIM = re.compile(r"^(wants?|hopes?|plans?|aims?)\b", re.IGNORECASE)      # goals have their own life, in Layer 7
_SYSTEM = """Facts Nova holds about one person, and what that person just said. Reply with JSON:
{"over": [ids], "now": {id: sentence}}. "over" holds the facts that are no longer so because of what they said; "now"
rewords a fact that is still so but different. Usually both are empty. A new workplace does not end their profession. A
pause, a bad day, a trip, a smell or somebody else's news ends nothing. When in doubt, leave it out."""
_EXAMPLES = [
    ("F1: Lives in a dorm\nF2: Plays the guitar\nF3: Drives to work", "got the keys to my own place today, and sold the car",
     ["F1", "F3"]),
    ("F1: Works as a chef\nF2: Works the morning batch\nF3: Eats no meat",
     "left the Grand, starting at the Taj on monday, evenings finally", ["F2"]),
    ("F1: Eats no meat\nF2: Has a brother", "the whole office smells of kebabs", []),
    ("F1: Works as a teacher\nF2: Likes long walks", "no time for anything this week, new school is mad", []),
    ("F1: Has a brother who is a chef\nF2: Their brother lives with them", "my brother is moving to Delhi for a hotel job",
     ["F2"]),
]
_REWORDED = [("F1: Works as a junior designer at Northwind\nF2: Has a cat", "they made me senior designer today!!",
              {"F1": "Works as a senior designer at Northwind"})]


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
    shown = [(a, b, {"over": ids, "now": {}}) for a, b, ids in _EXAMPLES] \
        + [(a, b, {"over": [], "now": now}) for a, b, now in _REWORDED]
    history = [turn for lines, said, answer in shown for turn in (
        {"role": "user", "content": _asked(lines, said)}, {"role": "assistant", "content": json.dumps(answer)})]
    lines = "\n".join(f"{key}: {f.statement}" for key, f in open_.items())
    try:
        answer = json.loads(app.read_json(_SYSTEM, history, _asked(lines, ctx.message)))
        over = [open_[k] for k in answer.get("over") or [] if isinstance(k, str) and k in open_]
        now = {k: str(v).strip()[:300] for k, v in (answer.get("now") or {}).items() if k in open_}
    except (ValueError, AttributeError, TypeError):               # not JSON, or not the shape: leave them all
        return
    for fact in over:
        end(fact, ctx.now)
        _keep(app, ctx, fact, "What they said means it is over")
    for fact, text in ((open_[k], v) for k, v in now.items()):
        if fact not in over and stems(text) & stems(fact.statement) and stems(text) != stems(fact.statement):
            reword(fact, text, app.embedder.embed(text), ctx.now, ctx.user_message_id, changed=True)
            _keep(app, ctx, fact, "The user said this changed")


def _keep(app, ctx, fact, reason: str) -> None:
    app.memories.save_semantic(fact)
    app.audit.append(AuditEvent(user_id=ctx.user_id, timestamp=ctx.now, event_type=AuditEventType.MEMORY_UPDATED,
                                memory_id=fact.memory_id, session_id=ctx.session_id, reason=reason, triggered_by="keeper"))
