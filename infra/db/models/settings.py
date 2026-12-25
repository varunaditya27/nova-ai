from __future__ import annotations

from sqlalchemy import JSON, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from infra.db.base import Base
from infra.db.models._mixins import UserScopedMixin

_JSONB = JSON().with_variant(JSONB, "postgresql")


class UserSetting(UserScopedMixin, Base):
    """One choice the user made about how Nova behaves."""
    __tablename__ = "user_setting"
    __table_args__ = (UniqueConstraint("user_id", "name", name="uq_user_setting_user_name"),)

    name: Mapped[str] = mapped_column(String(48))
    payload: Mapped[dict] = mapped_column(_JSONB)
