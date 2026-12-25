"""Layer 9 — Output: how a finished, checked reply lands.

    SC-1  format_adapter.py        what it looks like: prose, lists, code, emoji
    SC-2  pacing.py                how fast it appears
    SC-3  speech.py                how it sounds
    SC-4  user_format_profile.py   what they have asked for, and their habits

Everything here is deterministic and runs after the safety checks, so nothing it does can add words.
"""

from backend.layer9_output.format_adapter import format_reply
from backend.layer9_output.pacing import word_delays
from backend.layer9_output.schemas import UserFormatProfile
from backend.layer9_output.speech import generate_ssml
from backend.layer9_output.user_format_profile import classify_format_feedback, update_format_profile

__all__ = ["UserFormatProfile", "classify_format_feedback", "format_reply", "generate_ssml", "update_format_profile",
           "word_delays"]
