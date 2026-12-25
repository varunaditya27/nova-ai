"""Layer 2 SC-4 on the live path: what a conversation teaches Nova about herself."""
from __future__ import annotations

import re

from backend.layer2_memory import apply_identity_update, detect_identity_contradictions

_ABOUT_NOVA = re.compile(r"\b(you|your|you're|youre|nova|tum|tu)\b", re.IGNORECASE)


def _revise(app, belief, contradiction) -> str:
    """The belief rewritten in light of the evidence; unchanged text means "leave it as it was"."""
    text = app.write_text(
        "You rewrite one belief an AI companion holds about herself. Reply with one sentence in the "
        "third person that starts with \"Nova\". No quotes, no commentary.",
        f"Belief: {belief.statement}\nWhat happened: {contradiction.evidence_summary}\nRevised belief:",
        max_tokens=60).strip().strip('"')
    return text if text.startswith("Nova") else belief.statement


def reconsider(app, ctx) -> None:
    """Only a message that talks to or about Nova can say anything about her."""
    if not _ABOUT_NOVA.search(ctx.message) or len(ctx.message.split()) < 4:
        return
    beliefs = app.memories.identity_beliefs()
    by_id = {b.belief_id: b for b in beliefs}
    for contradiction in detect_identity_contradictions(app.read_json, ctx.message, beliefs, ctx.session_id):
        belief = by_id[contradiction.belief_id]
        apply_identity_update(belief, contradiction, now=ctx.now,
                              generate_fn=lambda b, c: _revise(app, b, c))
        app.memories.save_identity(belief)
