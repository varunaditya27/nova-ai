"""SC-3 — the same reply, said aloud: an SSML document with the rate, pitch and pauses of the moment.
``infra/speech.py`` hands it to the speech service."""

from __future__ import annotations

import html
import re

# conversation mode -> (rate, pitch in semitones, sentence pause ms)
_DELIVERY = {
    "casual": ("medium", "+1", 200), "emotional_support": ("slow", "-1.5", 450), "crisis": ("slow", "-2", 550),
    "celebration": ("medium", "+2.5", 120), "life_review": ("slow", "+0", 320), "goal_planning": ("medium", "+0", 240),
    "social_coaching": ("slow", "-0.5", 350), "technical_discussion": ("medium", "+0", 180),
}
_ORDINALS = ("First", "Second", "Third", "Fourth", "Fifth")


def _speakable(text: str) -> str:
    """What can't be read aloud, said instead."""
    text = re.sub(r"```.*?(```|\Z)", " The code is on the screen. ", text, flags=re.DOTALL)
    text = re.sub(r"https?://\S+", "the link on the screen", text)
    text = re.sub(r"^#{1,6}\s+|[*_`]{1,3}", "", text, flags=re.MULTILINE)
    spoken = iter(_ORDINALS)

    def numbered(match) -> str:
        return f"{next(spoken, 'Then')}, {match.group(1).rstrip('.')}."

    return re.sub(r"^\s*(?:[-•]|\d+[.)])\s+(.+)$", numbered, text, flags=re.MULTILINE)


def generate_ssml(text: str, mode: str) -> str:
    rate, pitch, pause = _DELIVERY.get(mode, _DELIVERY["casual"])
    # The reply is text, not markup: a bare "&" or "<" would make the document malformed.
    said = html.escape(_speakable(text).strip(), quote=False)
    said = re.sub(r"([.?!])\s+(?=\S)", rf'\1<break time="{pause}ms"/> ', said)
    said = said.replace(" — ", f'<break time="{pause // 2}ms"/>')
    return f'<speak><prosody rate="{rate}" pitch="{pitch}st">{said}</prosody></speak>'
