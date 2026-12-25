"""Layers 1 and 3 on the live path: what was said, when, and what it is like to be them right now."""
from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import timedelta

from api.clock import as_utc
from api.steps.temporal_profile import temporal_profile
from api.transcript import earlier_lines
from backend.layer1_input import ClientMetadata, process_input_event
from backend.layer1_input.config import Layer1Config
from backend.layer1_input.schemas import UserBehaviorBaseline
from backend.layer2_memory import current_stressors
from backend.layer3_reasoning import build_emotion_intent_packet
from backend.layer3_reasoning.background_state import WINDOW_DAYS
from backend.layer3_reasoning.llm_classifier import make_classifier

logger = logging.getLogger("nova.api")


class _OneProfile:
    """Layer 1's profile store for the one user this app has."""

    def __init__(self, profile) -> None:
        self._profile = profile

    def get(self, _user_id):
        return self._profile


def _client_metadata(app, ctx) -> ClientMetadata:
    raw = ctx.client_metadata
    return ClientMetadata(
        session_id=ctx.session_id or str(uuid.uuid4()),
        nova_last_delivered_at=as_utc(app.messages.last_from("nova", ctx.session_id)),
        user_typing_started_at=raw.get("user_typing_started_at"),
        deletion_occurred=bool(raw.get("deletion_occurred")),
        deletion_count=int(raw.get("deletion_count") or 0),
        peak_draft_length_chars=int(raw.get("peak_draft_length_chars") or 0),
        final_draft_length_chars=int(raw.get("final_draft_length_chars") or 0),
        is_burst=bool(raw.get("is_burst")), burst_count=int(raw.get("burst_count") or 1),
        is_reply_to_proactive=app.messages.last_was_outreach())


def perceive(app, ctx):
    profile, median_length = temporal_profile(app, ctx.now)
    return asyncio.run(process_input_event(
        profile.user_id, ctx.message, ctx.now, [], _client_metadata(app, ctx),
        profile_store=_OneProfile(profile), thread_store=app.threads,
        behavior_baseline=UserBehaviorBaseline(message_length_median_chars=median_length),
        config=Layer1Config.from_dict(app.config)))


def classify(app, ctx):
    packet, uwm = ctx.input_packet, app.memories.load_uwm(ctx.user_id)
    reader = make_classifier(
        lambda system, prompt: app.read_json(system, [], prompt),
        recent_fn=lambda: earlier_lines(app, ctx, 4))
    return build_emotion_intent_packet(
        ctx.message, now=ctx.now, llm_fn=reader,
        composite_prior=packet.composite_emotional_prior or 0.0,
        prior_confidence=packet.prior_confidence or 0.0,
        signal_mismatch_flag=packet.signal_mismatch,
        episodic_memories=app.messages.moods_since(ctx.now - timedelta(days=WINDOW_DAYS)),
        active_stressors=current_stressors(uwm, ctx.now),
        psychological_model=uwm.psychological_model if uwm else None,
        relationship_depth=app.relationship.load().tie_strength)
