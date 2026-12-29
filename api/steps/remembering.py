"""Layer 2 on the live path: what comes to mind for this message.

Three ways to remember. By meaning, for every message. By time, when it names a stretch of the past: "how was my
October?" is about no topic, so no search by meaning finds it. And word for word, when they ask Nova to remember and the
answer may be a detail she never noted down."""
from __future__ import annotations

import logging
from datetime import timedelta

from api.clock import as_utc
from api.looking_back import about_back_then, asks_to_remember, period
from api.steps.bearing import HARD, bearing_on
from api.steps.tools import when_words
from api.transcript import VISIBLE_TURNS, seen_since
from api.when import gone_by
from backend.layer2_memory import cosine_similarity, recall_memories, situations_during
from backend.layer2_memory.keeper_checks import worth_reading
from backend.layer2_memory.schemas import EmotionVector

logger = logging.getLogger("nova.api")

_NEIGHBOURS = 24
_SHORT = 6            # words; "it went badly" only means something next to what Nova just asked
_ASKED_CAP = 5        # when they ask her to remember, a little more is welcome
_SITTINGS, _MOMENTS, _QUOTES, _SITUATIONS, _ENDED, _KEPT = 6, 5, 3, 3, 2, 2
_THIN = 3             # fewer notes than this from a stretch of time, and what they said then helps
_REST, _ABOUT_IT = timedelta(days=7), 0.75   # a memory just used waits, unless the message is plainly about it


def _cue(app, ctx) -> str:
    if len(ctx.message.split()) >= _SHORT or asks_to_remember(ctx.message):       # "do you remember the patient?" is whole
        return ctx.message
    previous = app.messages.history(limit=1)
    if previous and previous[0]["role"] == "nova" and previous[0]["session_key"] == ctx.session_id:
        return f"{previous[0]['content'][-200:]}\n{ctx.message}"
    return ctx.message


def _candidates(app, ctx, cue: list[float]) -> list:
    """The nearest episodes by vector search; every episode when the index is absent, down or empty."""
    if app.vector_store is not None:
        try:
            hits = app.vector_store.query("episodic", cue, n_results=_NEIGHBOURS,
                                          where={"user_id": ctx.user_id})
            found = [app.memories.get_episodic(i) for i in hits]
            found = [m for m in found if m is not None and not m.is_deleted]
            if found:
                return found
        except Exception:
            logger.exception("vector search failed; scanning every memory instead")
    return app.memories.candidate_memories(ctx.user_id)


def _out_of_view(app, ctx, memories: list) -> list:
    """Without what they said a moment ago: it is in the conversation, and nobody remembers a thing back to you in the same
    breath."""
    said = {r["message_id"] for r in app.messages.history(limit=VISIBLE_TURNS) if r["session_key"] == ctx.session_id}
    return [m for m in memories if not said.intersection(m.source_message_ids)]


def _that_time(app, ctx) -> list[str]:
    """What Nova has on the stretch of time they named, in the order it happened."""
    when = period(ctx.message, app.clock.today(ctx.now))
    if when is None:
        return []
    start, end = app.clock.at(when.start, 0), app.clock.at(when.end + timedelta(days=1), 0)
    dated = [(as_utc(s.began), s.note)
             for s in app.sittings.noted(start=start, end=end, but=ctx.session_id, limit=_SITTINGS)]
    moments = [m for m in app.memories.candidate_memories(ctx.user_id) if start <= as_utc(m.created_at) < end]
    moments.sort(key=lambda m: m.importance_score, reverse=True)
    dated += [(as_utc(m.created_at), m.summary) for m in moments[:_MOMENTS]]
    during = situations_during(app.memories.load_uwm(ctx.user_id), start, end)
    dated += [(max(start, as_utc(s.started_at)), f"going on then: {s.description}") for s in during[:_SITUATIONS]]
    if len(dated) < _THIN:
        rows = app.messages.search(start=start, end=end, limit=200)
        said = [r for r in reversed(rows) if r["role"] == "user" and not r["redacted"] and worth_reading(r["content"])]
        dated += [(as_utc(r["created_at"]), f'they said "{r["content"][:200]}"') for r in said[:_QUOTES * 2]]
    if not dated:
        return [f"You have nothing noted from {when.name}. Say so instead of guessing."]
    return [f"{when.name}, {app.clock.day_words(at)}: {text}" for at, text in sorted(dated)]


def _no_longer(app, ctx, cue: list[float]) -> list[str]:
    """What used to be so. It is not in what Nova knows any more, and "where did I work before?" is about exactly that."""
    about = [(cosine_similarity(f.embedding, cue), f) for f in app.memories.ended_semantic(ctx.user_id)]
    close = sorted((pair for pair in about if pair[0] >= app.setting("memory", "recall_min_semantic", 0.55)),
                   key=lambda pair: pair[0], reverse=True)
    return [f"until {app.clock.ago(f.ended_at, ctx.now)}: {f.statement}" for _, f in close[:_ENDED]]


def _asked_to_keep(app, ctx, cue: list[float]) -> list[str]:
    """A note or a reminder this comes round to: "what was that wifi password?" is a question for her, not for a page."""
    kept = [*app.records.open("note"), *app.records.open("reminder")]
    near = sorted(((cosine_similarity(app.embedder.embed(r.text), cue), r) for r in kept), key=lambda p: p[0], reverse=True)
    floor = app.setting("memory", "recall_min_semantic", 0.55)
    return [f"they asked you to remind them {when_words(app, r.due_at, ctx.now)}: {r.text}" if r.due_at else
            f"{app.clock.ago(r.created_at, ctx.now)} they had you note down: {r.text}"
            for close, r in near[:_KEPT] if close >= floor]


def _replaced(app, ctx) -> set[str]:
    """The messages behind what is no longer so. Asked about now, "i work nights at Manipal" is not an answer any more."""
    facts = app.memories.active_semantic(ctx.user_id)
    return {i for f in facts for was in f.earlier for i in was.source_message_ids} | \
        {i for f in app.memories.ended_semantic(ctx.user_id) for i in f.source_message_ids}


def _their_words(app, ctx) -> list[str]:
    """What they said back then, for a detail nobody wrote down. Earlier questions about it are not answers."""
    older = app.messages.said_about(ctx.message, seen_since(app, ctx), limit=_QUOTES * 3)
    gone = set() if about_back_then(ctx.message) else _replaced(app, ctx)
    said = [r for r in older if not asks_to_remember(r["content"]) and r["message_id"] not in gone]
    today = app.clock.today(ctx.now)
    return [f'{app.clock.ago(r["created_at"], ctx.now)} they said: "{r["content"][:240]}"'
            f'{gone_by(r["content"], app.clock.today(r["created_at"]), today)}' for r in said[:_QUOTES]]


def _just_had(app, ctx) -> set[str]:
    """Moments a reply was handed this past week. Handed over again each time, one bad evening came up for a month."""
    return {e["memory_id"] for r in app.messages.history(limit=60)
            if r["role"] == "nova" and ctx.now - as_utc(r["created_at"]) <= _REST for e in r["echoes"]}


def recall(app, ctx) -> list:
    emotion, asked = ctx.emotion_intent.primary_emotion, asks_to_remember(ctx.message)
    try:
        cue = app.embedder.embed(_cue(app, ctx))
        ctx.kept = _asked_to_keep(app, ctx, cue)
        then = _that_time(app, ctx)
        ctx.looking_back = [*then, *([*_no_longer(app, ctx, cue), *_their_words(app, ctx)] if asked else [])]
        if then:                   # "how was my September?" is about September, and not about whatever was said just before
            return []

        def label(then) -> str:
            return app.clock.ago(then, ctx.now)

        found = recall_memories(
            _out_of_view(app, ctx, _candidates(app, ctx, cue)), cue,
            EmotionVector(valence=emotion.valence, arousal=emotion.arousal),
            min_semantic=app.setting("memory", "recall_min_semantic", 0.55), cap=_ASKED_CAP if asked else 3, label=label)
        had = set() if asked else _just_had(app, ctx)
        found = [s for s in found if str(s.memory.memory_id) not in had or s.similarity >= _ABOUT_IT]
        if emotion.valence > HARD or asked or ctx.crisis_active:
            return found
        held = {s.memory.memory_id for s in found}
        rest = [m for m in _out_of_view(app, ctx, app.memories.candidate_memories(ctx.user_id))
                if m.memory_id not in held and str(m.memory_id) not in had]
        return [*found, *bearing_on(app, ctx, rest, label)]
    except Exception:              # a reply without memories is worse than one with, better than none
        logger.exception("recall failed; replying from what is always known")
        return []
