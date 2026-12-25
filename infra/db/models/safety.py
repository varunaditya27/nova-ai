from __future__ import annotations

from sqlalchemy import JSON, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from infra.db.base import Base
from infra.db.models._mixins import UserScopedMixin

_JSONB = JSON().with_variant(JSONB, "postgresql")


class SafetyEvent(UserScopedMixin, Base):
    __tablename__ = "safety_event"
    tier: Mapped[str] = mapped_column(String(16), index=True)
    payload: Mapped[dict] = mapped_column(_JSONB)


class SafetyRecordEntry(UserScopedMixin, Base):
    """One link of the tamper-evident chain (payload = serialized SafetyRecordEntry)."""
    __tablename__ = "safety_record_entry"
    entry_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    payload: Mapped[dict] = mapped_column(_JSONB)
