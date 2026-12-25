"""Does the right memory come back? A year of moments, cues that should bring one back, and small talk that shouldn't.

Only the embedding model runs, so this takes a minute. Change nothing about recall without looking at it."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

from backend.layer2_memory import decay_rate, decayed_strength, has_faded, recall_memories
from backend.layer2_memory.schemas import EmotionVector, EpisodicMemory
from evals.a_year import ASKED_ON, CUES, MOMENTS, NO_CUE
from evals.nova import fresh

_START = datetime(2026, 1, 1, 12, tzinfo=UTC)
_MOODS = {"calm": EmotionVector(valence=0.0, arousal=0.2), "low": EmotionVector(valence=-0.8, arousal=0.7),
          "bright": EmotionVector(valence=0.8, arousal=0.7)}


def _remembered(app) -> tuple[dict[str, int], list[EpisodicMemory]]:
    days, memories = {}, []
    for day, summary, valence, arousal, importance in MOMENTS:
        rate = decay_rate(importance)
        strength = decayed_strength(1.0, rate, ASKED_ON - day)
        memories.append(EpisodicMemory(
            user_id=app.default_user_id, summary=summary, embedding=app.embedder.embed(summary), decay_rate=rate,
            created_at=_START + timedelta(days=day - 1), emotion_vector=EmotionVector(valence=valence, arousal=arousal),
            importance_score=importance, S_current=strength, is_archived=has_faded(strength)))
        days[summary] = day
    return days, memories


def run(report) -> None:
    app = fresh()
    days, memories = _remembered(app)
    floor = app.setting("memory", "recall_min_semantic", 0.55)

    def ask(cue: str, mood) -> list[str]:
        return [s.memory.summary for s in recall_memories(
            memories, app.embedder.embed(cue), mood, min_semantic=floor, label=str)]

    for mood, feeling in _MOODS.items():
        first = 0
        for cue, wanted in CUES:
            found = ask(cue, feeling)
            first += bool(found) and days[found[0]] in wanted
            report(f"comes back ({mood})", cue, any(days[f] in wanted for f in found), found[0] if found else "nothing", quiet=True)
        print(f"  {mood}: the right one first for {first} of {len(CUES)}")
    for cue in NO_CUE:
        found = ask(cue, _MOODS["calm"])
        report("stays quiet", cue, not found, found[0] if found else "", quiet=True)
