"""What they are low about may answer to something in other words. "Lost the match again" and "has been at the nets every
morning" share no words and sit far apart for the embedder, so on bad news the model picks as well."""
from __future__ import annotations

import json
from datetime import timedelta

from api.clock import as_utc
from backend.layer2_memory.schemas import ScoredMemory

HARD = -0.4                       # valence at which a message is plainly bad news
_SINCE, _CHOICES, _PICKS = timedelta(days=90), 12, 2
_SYSTEM = """Things this person told you earlier, and what they have just said. Reply with JSON: {"bears": [ids]}, the things
that are about the same effort, person or worry, so that a friend would bring them up now. Usually the list is empty.
Being sad or being recent is not a reason."""
_EXAMPLES = [
    ("M1: Has been baking every weekend for the fair\nM2: Their cousin moved to Canada", "nobody tried my cake", ["M1"]),
    ("M1: Saved for a year to buy the scooter\nM2: Started a pottery class", "had a horrible headache all day", []),
    ("M1: Practised the speech with their dad\nM2: Bought new curtains", "froze up there in front of everyone", ["M1"]),
    ("M1: Someone spilled paint on their door\nM2: Is saving for a trip", "just so tired", []),
    ("M1: Their sourdough finally rose\nM2: Passed the swimming test", "the landlord raised the rent again", []),
]


def _asked(lines: str, said: str) -> str:
    return f"{lines}\nSaid: {said}"


def bearing_on(app, ctx, candidates: list, label) -> list[ScoredMemory]:
    """``candidates``: every moment still in view of recall. The newest few are offered to the model."""
    recent = sorted((m for m in candidates if m.created_at and ctx.now - as_utc(m.created_at) <= _SINCE),
                    key=lambda m: as_utc(m.created_at), reverse=True)[:_CHOICES]
    if not recent:
        return []
    offered = {f"M{n}": m for n, m in enumerate(recent, 1)}
    history = [turn for lines, said, ids in _EXAMPLES for turn in (
        {"role": "user", "content": _asked(lines, said)}, {"role": "assistant", "content": json.dumps({"bears": ids})})]
    lines = "\n".join(f"{key}: {m.summary}" for key, m in offered.items())
    try:
        picked = json.loads(app.read_json(_SYSTEM, history, _asked(lines, ctx.message))).get("bears") or []
    except (ValueError, AttributeError):                          # not JSON, or not an object: nothing comes to mind
        return []
    return [ScoredMemory(memory=m, fuzzy_temporal_label=label(m.created_at))
            for m in [offered[k] for k in picked if isinstance(k, str) and k in offered][:_PICKS]]
