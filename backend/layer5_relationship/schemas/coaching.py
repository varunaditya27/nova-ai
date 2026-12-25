"""SC-4 Coaching Opportunity (architecture doc §6)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .enums import DeliveryMode, Urgency
from .events import SocialEvent
from .patterns import SocialPattern


@dataclass
class CoachingOpportunity:
    opportunity_detected: bool = False
    coaching_type: Optional[str] = None

    triggering_pattern: Optional[SocialPattern] = None
    triggering_event: Optional[SocialEvent] = None
    triggering_person: Optional[str] = None     # person_id

    delivery_mode: str = DeliveryMode.DEFERRED.value
    urgency: str = Urgency.LOW.value

    observation_text: str = ""
    observation_framing: str = ""

