from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, DateTime, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from infra.db.base import Base
from infra.db.models._mixins import UserScopedMixin

_JSONB = JSON().with_variant(JSONB, "postgresql")


class JobRun(UserScopedMixin, Base):
    """The last run of one background job: when, and what it found. Lets a job that was due while
    the computer was off run at the next start instead of a week later."""
    __tablename__ = "job_run"
    __table_args__ = (UniqueConstraint("user_id", "name", name="uq_job_run_user_name"),)

    name: Mapped[str] = mapped_column(String(48), index=True)
    ran_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    payload: Mapped[dict] = mapped_column(_JSONB, default=dict)
