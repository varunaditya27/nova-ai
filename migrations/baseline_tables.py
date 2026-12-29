"""The schema as it was at 0001, frozen (one function per table).

0001 used to call ``Base.metadata.create_all``, which creates whatever the models say *today*: a database
from July and one from December both read "0001" with different tables in them. 0002 uses the same
functions to add whatever an older database is missing."""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

_JSON = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def _conversation_message():
    op.create_table(
        "conversation_message",
        sa.Column('message_id', sa.String(length=64), nullable=False),
        sa.Column('session_key', sa.String(length=64), nullable=False),
        sa.Column('role', sa.String(length=16), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('bookmarked', sa.Boolean(), nullable=False),
        sa.Column('is_milestone', sa.Boolean(), nullable=False),
        sa.Column('payload', _JSON, nullable=False),
        sa.Column('user_id', sa.String(length=64), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_conversation_message')),
    )
    op.create_index("ix_conversation_message_bookmarked", "conversation_message", ["bookmarked"], unique=False)
    op.create_index("ix_conversation_message_is_milestone", "conversation_message", ["is_milestone"], unique=False)
    op.create_index("ix_conversation_message_message_id", "conversation_message", ["message_id"], unique=True)
    op.create_index("ix_conversation_message_role", "conversation_message", ["role"], unique=False)
    op.create_index("ix_conversation_message_session_key", "conversation_message", ["session_key"], unique=False)
    op.create_index("ix_conversation_message_user_id", "conversation_message", ["user_id"], unique=False)


def _episodic_memory():
    op.create_table(
        "episodic_memory",
        sa.Column('memory_id', sa.String(length=36), nullable=False),
        sa.Column('is_deleted', sa.Boolean(), nullable=False),
        sa.Column('is_archived', sa.Boolean(), nullable=False),
        sa.Column('vector_id', sa.String(length=64), nullable=True),
        sa.Column('payload', _JSON, nullable=False),
        sa.Column('user_id', sa.String(length=64), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_episodic_memory')),
    )
    op.create_index("ix_episodic_memory_is_archived", "episodic_memory", ["is_archived"], unique=False)
    op.create_index("ix_episodic_memory_is_deleted", "episodic_memory", ["is_deleted"], unique=False)
    op.create_index("ix_episodic_memory_memory_id", "episodic_memory", ["memory_id"], unique=True)
    op.create_index("ix_episodic_memory_user_id", "episodic_memory", ["user_id"], unique=False)


def _format_profile():
    op.create_table(
        "format_profile",
        sa.Column('payload', _JSON, nullable=False),
        sa.Column('user_id', sa.String(length=64), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_format_profile')),
        sa.UniqueConstraint('user_id', name='uq_format_profile_user_id'),
    )
    op.create_index("ix_format_profile_user_id", "format_profile", ["user_id"], unique=False)


def _goal():
    op.create_table(
        "goal",
        sa.Column('goal_id', sa.String(length=36), nullable=False),
        sa.Column('status', sa.String(length=32), nullable=False),
        sa.Column('payload', _JSON, nullable=False),
        sa.Column('user_id', sa.String(length=64), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_goal')),
    )
    op.create_index("ix_goal_goal_id", "goal", ["goal_id"], unique=True)
    op.create_index("ix_goal_status", "goal", ["status"], unique=False)
    op.create_index("ix_goal_user_id", "goal", ["user_id"], unique=False)


def _identity_memory():
    op.create_table(
        "identity_memory",
        sa.Column('belief_id', sa.String(length=36), nullable=False),
        sa.Column('is_immutable', sa.Boolean(), nullable=False),
        sa.Column('payload', _JSON, nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_identity_memory')),
    )
    op.create_index("ix_identity_memory_belief_id", "identity_memory", ["belief_id"], unique=True)


def _life_calendar_entry():
    op.create_table(
        "life_calendar_entry",
        sa.Column('entry_id', sa.String(length=64), nullable=False),
        sa.Column('has_fired', sa.Boolean(), nullable=False),
        sa.Column('payload', _JSON, nullable=False),
        sa.Column('user_id', sa.String(length=64), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_life_calendar_entry')),
    )
    op.create_index("ix_life_calendar_entry_entry_id", "life_calendar_entry", ["entry_id"], unique=True)
    op.create_index("ix_life_calendar_entry_has_fired", "life_calendar_entry", ["has_fired"], unique=False)
    op.create_index("ix_life_calendar_entry_user_id", "life_calendar_entry", ["user_id"], unique=False)


def _life_event():
    op.create_table(
        "life_event",
        sa.Column('event_id', sa.String(length=64), nullable=False),
        sa.Column('event_date', sa.String(length=10), nullable=False),
        sa.Column('payload', _JSON, nullable=False),
        sa.Column('user_id', sa.String(length=64), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_life_event')),
    )
    op.create_index("ix_life_event_event_date", "life_event", ["event_date"], unique=False)
    op.create_index("ix_life_event_event_id", "life_event", ["event_id"], unique=True)
    op.create_index("ix_life_event_user_id", "life_event", ["user_id"], unique=False)


def _longitudinal_pattern():
    op.create_table(
        "longitudinal_pattern",
        sa.Column('pattern_id', sa.String(length=64), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('payload', _JSON, nullable=False),
        sa.Column('user_id', sa.String(length=64), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_longitudinal_pattern')),
    )
    op.create_index("ix_longitudinal_pattern_is_active", "longitudinal_pattern", ["is_active"], unique=False)
    op.create_index("ix_longitudinal_pattern_pattern_id", "longitudinal_pattern", ["pattern_id"], unique=True)
    op.create_index("ix_longitudinal_pattern_user_id", "longitudinal_pattern", ["user_id"], unique=False)


def _longitudinal_summary():
    op.create_table(
        "longitudinal_summary",
        sa.Column('summary_id', sa.String(length=64), nullable=False),
        sa.Column('period', sa.String(length=32), nullable=False),
        sa.Column('payload', _JSON, nullable=False),
        sa.Column('user_id', sa.String(length=64), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_longitudinal_summary')),
    )
    op.create_index("ix_longitudinal_summary_period", "longitudinal_summary", ["period"], unique=False)
    op.create_index("ix_longitudinal_summary_summary_id", "longitudinal_summary", ["summary_id"], unique=True)
    op.create_index("ix_longitudinal_summary_user_id", "longitudinal_summary", ["user_id"], unique=False)


def _memory_audit():
    op.create_table(
        "memory_audit",
        sa.Column('entry_hash', sa.String(length=64), nullable=False),
        sa.Column('prev_hash', sa.String(length=64), nullable=True),
        sa.Column('event_type', sa.String(length=64), nullable=False),
        sa.Column('payload', _JSON, nullable=False),
        sa.Column('user_id', sa.String(length=64), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_memory_audit')),
    )
    op.create_index("ix_memory_audit_entry_hash", "memory_audit", ["entry_hash"], unique=True)
    op.create_index("ix_memory_audit_event_type", "memory_audit", ["event_type"], unique=False)
    op.create_index("ix_memory_audit_user_id", "memory_audit", ["user_id"], unique=False)


def _narrative_chain():
    op.create_table(
        "narrative_chain",
        sa.Column('chain_id', sa.String(length=36), nullable=False),
        sa.Column('status', sa.String(length=32), nullable=False),
        sa.Column('payload', _JSON, nullable=False),
        sa.Column('user_id', sa.String(length=64), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_narrative_chain')),
    )
    op.create_index("ix_narrative_chain_chain_id", "narrative_chain", ["chain_id"], unique=True)
    op.create_index("ix_narrative_chain_status", "narrative_chain", ["status"], unique=False)
    op.create_index("ix_narrative_chain_user_id", "narrative_chain", ["user_id"], unique=False)


def _narrative_thread():
    op.create_table(
        "narrative_thread",
        sa.Column('thread_id', sa.String(length=36), nullable=False),
        sa.Column('status', sa.String(length=32), nullable=False),
        sa.Column('follow_up_due_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('payload', _JSON, nullable=False),
        sa.Column('user_id', sa.String(length=64), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_narrative_thread')),
    )
    op.create_index("ix_narrative_thread_follow_up_due_at", "narrative_thread", ["follow_up_due_at"], unique=False)
    op.create_index("ix_narrative_thread_status", "narrative_thread", ["status"], unique=False)
    op.create_index("ix_narrative_thread_thread_id", "narrative_thread", ["thread_id"], unique=True)
    op.create_index("ix_narrative_thread_user_id", "narrative_thread", ["user_id"], unique=False)


def _onboarding_state():
    op.create_table(
        "onboarding_state",
        sa.Column('cold_start_active', sa.Boolean(), nullable=False),
        sa.Column('payload', _JSON, nullable=False),
        sa.Column('user_id', sa.String(length=64), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_onboarding_state')),
        sa.UniqueConstraint('user_id', name='uq_onboarding_state_user_id'),
    )
    op.create_index("ix_onboarding_state_user_id", "onboarding_state", ["user_id"], unique=False)


def _output_pref():
    op.create_table(
        "output_pref",
        sa.Column('channel', sa.String(length=32), nullable=False),
        sa.Column('voice', sa.String(length=48), nullable=True),
        sa.Column('user_id', sa.String(length=64), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_output_pref')),
    )
    op.create_index("ix_output_pref_user_id", "output_pref", ["user_id"], unique=False)


def _persona_state():
    op.create_table(
        "persona_state",
        sa.Column('warmth', sa.Float(), nullable=False),
        sa.Column('verbosity', sa.Float(), nullable=False),
        sa.Column('formality', sa.Float(), nullable=False),
        sa.Column('user_id', sa.String(length=64), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_persona_state')),
    )
    op.create_index("ix_persona_state_user_id", "persona_state", ["user_id"], unique=False)


def _privacy_audit():
    op.create_table(
        "privacy_audit",
        sa.Column('action', sa.String(length=48), nullable=False),
        sa.Column('detail', sa.Text(), nullable=False),
        sa.Column('prev_hash', sa.String(length=64), nullable=True),
        sa.Column('entry_hash', sa.String(length=64), nullable=False),
        sa.Column('user_id', sa.String(length=64), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_privacy_audit')),
    )
    op.create_index("ix_privacy_audit_user_id", "privacy_audit", ["user_id"], unique=False)


def _proactive_item():
    op.create_table(
        "proactive_item",
        sa.Column('item_id', sa.String(length=64), nullable=False),
        sa.Column('item_type', sa.String(length=48), nullable=False),
        sa.Column('status', sa.String(length=32), nullable=False),
        sa.Column('payload', _JSON, nullable=False),
        sa.Column('user_id', sa.String(length=64), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_proactive_item')),
    )
    op.create_index("ix_proactive_item_item_id", "proactive_item", ["item_id"], unique=True)
    op.create_index("ix_proactive_item_item_type", "proactive_item", ["item_type"], unique=False)
    op.create_index("ix_proactive_item_status", "proactive_item", ["status"], unique=False)
    op.create_index("ix_proactive_item_user_id", "proactive_item", ["user_id"], unique=False)


def _relationship_state():
    op.create_table(
        "relationship_state",
        sa.Column('stage', sa.String(length=32), nullable=False),
        sa.Column('payload', _JSON, nullable=False),
        sa.Column('user_id', sa.String(length=64), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_relationship_state')),
    )
    op.create_index("ix_relationship_state_stage", "relationship_state", ["stage"], unique=False)
    op.create_index("ix_relationship_state_user_id", "relationship_state", ["user_id"], unique=False)


def _retrospective():
    op.create_table(
        "retrospective",
        sa.Column('packet_id', sa.String(length=64), nullable=False),
        sa.Column('has_been_surfaced', sa.Boolean(), nullable=False),
        sa.Column('payload', _JSON, nullable=False),
        sa.Column('user_id', sa.String(length=64), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_retrospective')),
    )
    op.create_index("ix_retrospective_has_been_surfaced", "retrospective", ["has_been_surfaced"], unique=False)
    op.create_index("ix_retrospective_packet_id", "retrospective", ["packet_id"], unique=True)
    op.create_index("ix_retrospective_user_id", "retrospective", ["user_id"], unique=False)


def _safety_event():
    op.create_table(
        "safety_event",
        sa.Column('tier', sa.String(length=16), nullable=False),
        sa.Column('resolved', sa.Boolean(), nullable=False),
        sa.Column('payload', _JSON, nullable=False),
        sa.Column('user_id', sa.String(length=64), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_safety_event')),
    )
    op.create_index("ix_safety_event_tier", "safety_event", ["tier"], unique=False)
    op.create_index("ix_safety_event_user_id", "safety_event", ["user_id"], unique=False)


def _safety_record_entry():
    op.create_table(
        "safety_record_entry",
        sa.Column('entry_id', sa.String(length=64), nullable=False),
        sa.Column('payload', _JSON, nullable=False),
        sa.Column('user_id', sa.String(length=64), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_safety_record_entry')),
    )
    op.create_index("ix_safety_record_entry_entry_id", "safety_record_entry", ["entry_id"], unique=True)
    op.create_index("ix_safety_record_entry_user_id", "safety_record_entry", ["user_id"], unique=False)


def _semantic_memory():
    op.create_table(
        "semantic_memory",
        sa.Column('memory_id', sa.String(length=36), nullable=False),
        sa.Column('is_deprecated', sa.Boolean(), nullable=False),
        sa.Column('payload', _JSON, nullable=False),
        sa.Column('user_id', sa.String(length=64), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_semantic_memory')),
    )
    op.create_index("ix_semantic_memory_is_deprecated", "semantic_memory", ["is_deprecated"], unique=False)
    op.create_index("ix_semantic_memory_memory_id", "semantic_memory", ["memory_id"], unique=True)
    op.create_index("ix_semantic_memory_user_id", "semantic_memory", ["user_id"], unique=False)


def _session():
    op.create_table(
        "session",
        sa.Column('session_key', sa.String(length=64), nullable=False),
        sa.Column('turn_count', sa.Integer(), nullable=False),
        sa.Column('last_delivered_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('user_id', sa.String(length=64), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_session')),
        sa.UniqueConstraint('session_key', name=op.f('uq_session_session_key')),
    )
    op.create_index("ix_session_user_id", "session", ["user_id"], unique=False)


def _social_event():
    op.create_table(
        "social_event",
        sa.Column('event_id', sa.String(length=36), nullable=False),
        sa.Column('person_id', sa.String(length=36), nullable=False),
        sa.Column('payload', _JSON, nullable=False),
        sa.Column('user_id', sa.String(length=64), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_social_event')),
    )
    op.create_index("ix_social_event_event_id", "social_event", ["event_id"], unique=True)
    op.create_index("ix_social_event_person_id", "social_event", ["person_id"], unique=False)
    op.create_index("ix_social_event_user_id", "social_event", ["user_id"], unique=False)


def _social_graph():
    op.create_table(
        "social_graph",
        sa.Column('payload', _JSON, nullable=False),
        sa.Column('user_id', sa.String(length=64), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_social_graph')),
        sa.UniqueConstraint('user_id', name='uq_social_graph_user_id'),
    )
    op.create_index("ix_social_graph_user_id", "social_graph", ["user_id"], unique=False)


def _social_pattern():
    op.create_table(
        "social_pattern",
        sa.Column('pattern_id', sa.String(length=36), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('payload', _JSON, nullable=False),
        sa.Column('user_id', sa.String(length=64), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_social_pattern')),
    )
    op.create_index("ix_social_pattern_is_active", "social_pattern", ["is_active"], unique=False)
    op.create_index("ix_social_pattern_pattern_id", "social_pattern", ["pattern_id"], unique=True)
    op.create_index("ix_social_pattern_user_id", "social_pattern", ["user_id"], unique=False)


def _sync_delta():
    op.create_table(
        "sync_delta",
        sa.Column('delta_id', sa.String(length=64), nullable=False),
        sa.Column('source_device', sa.String(length=64), nullable=False),
        sa.Column('seq', sa.Integer(), nullable=False),
        sa.Column('payload', sa.Text(), nullable=False),
        sa.Column('size_bytes', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.String(length=64), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_sync_delta')),
    )
    op.create_index("ix_sync_delta_delta_id", "sync_delta", ["delta_id"], unique=True)
    op.create_index("ix_sync_delta_source_device", "sync_delta", ["source_device"], unique=False)
    op.create_index("ix_sync_delta_user_id", "sync_delta", ["user_id"], unique=False)


def _tool_action():
    op.create_table(
        "tool_action",
        sa.Column('action_id', sa.String(length=64), nullable=False),
        sa.Column('tool_name', sa.String(length=48), nullable=False),
        sa.Column('action_type', sa.String(length=16), nullable=False),
        sa.Column('outcome', sa.String(length=16), nullable=False),
        sa.Column('payload', _JSON, nullable=False),
        sa.Column('user_id', sa.String(length=64), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_tool_action')),
    )
    op.create_index("ix_tool_action_action_id", "tool_action", ["action_id"], unique=True)
    op.create_index("ix_tool_action_action_type", "tool_action", ["action_type"], unique=False)
    op.create_index("ix_tool_action_outcome", "tool_action", ["outcome"], unique=False)
    op.create_index("ix_tool_action_tool_name", "tool_action", ["tool_name"], unique=False)
    op.create_index("ix_tool_action_user_id", "tool_action", ["user_id"], unique=False)


def _user_world_model():
    op.create_table(
        "user_world_model",
        sa.Column('payload', _JSON, nullable=False),
        sa.Column('user_id', sa.String(length=64), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_user_world_model')),
        sa.UniqueConstraint('user_id', name='uq_user_world_model_user_id'),
    )
    op.create_index("ix_user_world_model_user_id", "user_world_model", ["user_id"], unique=False)


TABLES = {
    "conversation_message": _conversation_message,
    "episodic_memory": _episodic_memory,
    "format_profile": _format_profile,
    "goal": _goal,
    "identity_memory": _identity_memory,
    "life_calendar_entry": _life_calendar_entry,
    "life_event": _life_event,
    "longitudinal_pattern": _longitudinal_pattern,
    "longitudinal_summary": _longitudinal_summary,
    "memory_audit": _memory_audit,
    "narrative_chain": _narrative_chain,
    "narrative_thread": _narrative_thread,
    "onboarding_state": _onboarding_state,
    "output_pref": _output_pref,
    "persona_state": _persona_state,
    "privacy_audit": _privacy_audit,
    "proactive_item": _proactive_item,
    "relationship_state": _relationship_state,
    "retrospective": _retrospective,
    "safety_event": _safety_event,
    "safety_record_entry": _safety_record_entry,
    "semantic_memory": _semantic_memory,
    "session": _session,
    "social_event": _social_event,
    "social_graph": _social_graph,
    "social_pattern": _social_pattern,
    "sync_delta": _sync_delta,
    "tool_action": _tool_action,
    "user_world_model": _user_world_model,
}
