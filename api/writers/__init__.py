"""What a turn leaves behind.

``record`` runs before the reply is returned and is quick: the transcript, the session, the safety
record. ``reflect`` runs behind it (``api/post_turn.py``) and is where the model reads the turn again
to decide what to keep. Each writer stands alone: one failing never costs another its work."""
from __future__ import annotations

import logging

from api import sittings
from api.steps import onboarding
from api.writers import bookkeeping, goals, keeping, self_model, transcript

logger = logging.getLogger("nova.api")

_NOW = (transcript.write_messages, transcript.write_session, transcript.write_safety, transcript.close_loops)
_LATER = (keeping.keep, bookkeeping.reinforce, goals.follow, bookkeeping.know_them_better,
          onboarding.settle_in, self_model.reconsider, sittings.catch_up)


def forgotten(app, ctx) -> bool:
    """They asked to forget this message while its notes were still being written."""
    message = app.messages.get(ctx.user_message_id)
    return message is None or message["redacted"]


def _run(writers, app, ctx) -> None:
    for writer in writers:
        if ctx.user_message_id and forgotten(app, ctx):
            return
        try:
            writer(app, ctx)
        except Exception:
            logger.exception("%s failed; the reply is unaffected", writer.__name__)


def record(app, ctx) -> None:
    _run(_NOW, app, ctx)
    app.post_turn.submit(ctx)


def reflect(app, ctx) -> None:
    """A crisis is answered and logged, and otherwise left alone: it is not material to mine."""
    if not ctx.crisis_active:
        _run(_LATER, app, ctx)
