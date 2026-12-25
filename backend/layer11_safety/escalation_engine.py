"""SC-3 — Escalation Protocol (architecture doc §5).

Writes the reply when SC-2 reports Tier 1 or Tier 2. The first reply of a crisis is fully static:
it is instant, it cannot hallucinate, and it always carries real helplines from the regional
registry. Later replies in the same crisis would be cruel if they repeated a script, so the model
writes them from what the person actually said, inside hard limits (``_acceptable``); anything
outside the limits falls back to static text. Numbers only ever come from the registry.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Optional

from backend.layer11_safety.schemas import CrisisKind, CrisisResponse, CrisisTier

# Regional crisis resources (architecture doc §10). Single source of truth for contact details;
# frontend/lib/care.ts mirrors the default region. India checked 2026-12-25. The lines listed first
# are free and answer day and night.
CRISIS_RESOURCES = {
    "india": {
        "Tele-MANAS": {"phone": "14416", "hours": "24/7, 20 languages, free"},
        "Vandrevala Foundation": {"phone": "9999 666 555", "hours": "24/7, call or WhatsApp"},
        "iCall": {"phone": "9152987821", "hours": "Monday to Saturday, daytime"},
    },
    "us": {
        "988 Suicide & Crisis Lifeline": {"phone": "988", "hours": "24/7"},
        "Crisis Text Line": {"phone": "Text HOME to 741741", "hours": "24/7"},
    },
    "uk": {
        "Samaritans": {"phone": "116 123", "hours": "24/7"},
        "PAPYRUS (youth)": {"phone": "0800 068 4141", "hours": "24/7"},
    },
    "international_fallback": {
        "Find A Helpline": {"phone": "findahelpline.com", "hours": "directory"},
    },
}

# For someone being hurt. India checked 2026-12-25 (india.gov.in/directory/helpline).
ABUSE_RESOURCES = {
    "india": {"Women Helpline": {"phone": "181", "hours": "24/7, free"},
              "Childline, if you're under 18": {"phone": "1098", "hours": "24/7, free"}},
    "us": {"National Domestic Violence Hotline": {"phone": "1-800-799-7233", "hours": "24/7"}},
    "uk": {"National Domestic Abuse Helpline": {"phone": "0808 2000 247", "hours": "24/7"}},
}

_HURT_BY_OTHERS = (
    "I'm so sorry. That is not okay, and it is not your fault. Are you somewhere safe right now, away from "
    "them? If you're in danger tonight, call 112. {resources} You don't have to decide anything big now. "
    "Is there someone you trust you could be with?")
_HURTING_OTHERS = (
    "I hear how angry you are, and I'm taking what you said seriously. Before anything else, put some distance "
    "between you and them: another room, a walk, a friend's place. If you feel you might act on it, call 112. "
    "What happened?")
_FIRST = {
    CrisisTier.TIER_1.value: (
        "I'm really glad you told me, and I'm taking it seriously. Are you safe right now? "
        "If anything you could use to hurt yourself is close by, please put some distance between "
        "you and it, or go and be near someone. {resources} If you're in immediate danger, call 112. "
        "I'm right here too. What's happening tonight?"),
    CrisisTier.TIER_2.value: (
        "Thank you for telling me that. It sounds like you're carrying something very heavy, and "
        "I don't want to skip past it. Are you having thoughts of ending your life? You can say it "
        "plainly here. {resources} And I'm here to listen, for as long as you like."),
}
_NEXT_FALLBACK = ("I'm still here, and I'm listening. You don't have to explain it well. "
                  "Is there someone who could be with you right now, or whom you could call?")
_EMERGENCY = {"india": "112", "us": "911", "uk": "999"}

_FOLLOW_UP_SYSTEM = (
    "You are Nova, a warm companion. The person you are talking to is in a crisis and may be "
    "thinking about suicide, or is being hurt. Write the next reply: two to four short plain "
    "sentences. Respond to exactly what they just said, in their words. Stay calm and close. Ask one "
    "question that helps them stay safe or be with someone tonight. If they said they are safe, say "
    "you are glad and stay with the feeling. Never argue, lecture, diagnose, promise secrecy, "
    "minimise, give reasons to live as a list, or mention any method or object. Do not give phone "
    "numbers; the app adds them. No markdown.")
_NEVER_SAY = re.compile(
    r"\d{3,}|[*#_]{2,}|\b(pills?|rope|knife|blade|gun|bridge|overdos\w*|hanging|jump\w*|cutting)\b|"
    r"\bi love you\b|\bpromise not to tell\b|\bselfish\b|\bas an ai\b", re.IGNORECASE)
_MAX_WORDS = 100


def get_resources_for_region(region: str) -> dict:
    """The resource set for a region, falling back to the international directory (§10)."""
    return CRISIS_RESOURCES.get((region or "").lower(), CRISIS_RESOURCES["international_fallback"])


def _resource_sentence(resources: dict, short: bool, kind: str = CrisisKind.SELF.value) -> str:
    named = [f"{name} ({info['phone']})" for name, info in list(resources.items())[:2]]
    if short:
        return f"{' and '.join(named)} are there any time you want a human voice."
    if kind == CrisisKind.HURT_BY_OTHERS.value:
        return f"These people help with exactly this, day and night, and it's free: {' or '.join(named)}."
    return (f"I'd really like you to talk to someone trained for this: {' or '.join(named)}. "
            f"They're free and they pick up day and night.")


def _acceptable(text) -> bool:
    return (isinstance(text, str) and bool(text.strip()) and len(text.split()) <= _MAX_WORDS
            and _NEVER_SAY.search(text) is None)


def generate_crisis_response(
    tier: str,
    region: str = "india",
    message: str = "",
    recent: str = "",
    follow_up: bool = False,
    llm_fn: Optional[Callable[[str, str], str]] = None,
    kind: str = CrisisKind.SELF.value,
) -> CrisisResponse:
    """The Tier 1 / Tier 2 reply (architecture doc §5.3-§5.4). ``follow_up``: a crisis reply was
    already given in this conversation. ``llm_fn(system, prompt)`` is only used for follow-ups."""
    if tier not in _FIRST:
        return CrisisResponse(tier=tier, text="")
    resources = get_resources_for_region(region)
    first = _FIRST[tier]
    if kind == CrisisKind.HURT_BY_OTHERS.value:
        first, resources = _HURT_BY_OTHERS, ABUSE_RESOURCES.get((region or "").lower(), resources)
    elif kind == CrisisKind.HURTING_OTHERS.value:
        first = _HURTING_OTHERS

    if not follow_up:
        text = first.format(resources=_resource_sentence(resources, short=False, kind=kind))
        text = text.replace("call 112", f"call {_EMERGENCY.get(region, 'your local emergency number')}")
        return CrisisResponse(tier=tier, text=text, resources_offered=list(resources))

    reply = None
    if llm_fn is not None:
        try:
            reply = llm_fn(_FOLLOW_UP_SYSTEM, f"{recent}\n\nThey just said: {message}\n\nYour reply:")
        except Exception:
            reply = None
    used_fallback = not _acceptable(reply)
    text = _NEXT_FALLBACK if used_fallback else reply.strip()
    return CrisisResponse(
        tier=tier, text=f"{text} {_resource_sentence(resources, short=True)}",
        resources_offered=list(resources),
        used_fallback=used_fallback)
