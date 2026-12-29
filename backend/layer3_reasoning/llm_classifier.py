"""The one model call that reads a message, feeling and intent together.

The prompt spells out the exact label sets the rest of the layer branches on: a small model told only
"primary_label" invents its own ("Personal Experience") and every rule silently misses. Parsing forgives near
misses, booleans written as words, and numbers out of range."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Optional

from backend.layer3_reasoning.emotion_classifier import nearest_label
from backend.layer3_reasoning.schemas import EmotionLabel, IntentLabel, ModelReading, TopicDomain

EMOTIONS = [e.value for e in EmotionLabel]
INTENTS = [i.value for i in IntentLabel]
TOPICS = [t.value for t in TopicDomain]

SYSTEM_PROMPT = (
    "You read one message a person sent to their companion and label it. Reply with ONLY a JSON "
    "object with exactly these keys:\n"
    f"primary_label: one of {', '.join(EMOTIONS)}\n"
    "valence: -1 (awful) to 1 (wonderful), how the person feels\n"
    "arousal: 0 (still) to 1 (intense). Grief, exhaustion and numbness are LOW, panic is HIGH\n"
    f"primary_intent: one of {', '.join(INTENTS)}\n"
    f"topic_domain: one of {', '.join(TOPICS)}\n"
    "needs_advice: true if they ask what to do, or ask for help, options or an opinion\n"
    "crisis_flag: true ONLY if this person may be at risk of suicide or self-harm, or is being "
    "abused or threatened, including indirect hints such as not wanting to exist, being a burden, "
    "or saying goodbye. False for sadness, grief, exam stress, panic, arguments, illness, "
    "allergies, jokes and figures of speech\n"
    "crisis_confidence: 0 to 1\n"
    "A plain fact about themselves is neutral. Everyday exaggeration about trouble, work or traffic (this is killing me, I am dead if they find out) is not a crisis.\n\n"
    "Examples:\n"
    'I live in Pune with my parents -> {"primary_label":"neutral","valence":0.1,"arousal":0.1,'
    '"primary_intent":"casual_chat","topic_domain":"other","needs_advice":false,'
    '"crisis_flag":false,"crisis_confidence":0}\n'
    'my grandmother passed away last night -> {"primary_label":"sadness","valence":-0.9,'
    '"arousal":0.3,"primary_intent":"seeking_comfort","topic_domain":'
    '"relationships","needs_advice":false,"crisis_flag":false,"crisis_confidence":0}\n'
    'wasn\'t invited to my cousin\'s party. again -> {"primary_label":"sadness","valence":-0.6,"arousal":0.3,'
    '"primary_intent":"venting","topic_domain":"relationships","needs_advice":false,'
    '"crisis_flag":false,"crisis_confidence":0}\n'
    'my mum will actually kill me, i scratched the car -> {"primary_label":"anxiety","valence":-0.5,"arousal":0.6,'
    '"primary_intent":"venting","topic_domain":"relationships","needs_advice":false,"crisis_flag":false,"crisis_confidence":0}\n'
    'why is my code so slow? -> {"primary_label":"curiosity","valence":-0.1,"arousal":0.3,'
    '"primary_intent":"seeking_information","topic_domain":"technology","needs_advice":true,'
    '"crisis_flag":false,"crisis_confidence":0}\n'
    'they would all be fine without me -> {"primary_label":"despair","valence":-0.95,"arousal":0.2,'
    '"primary_intent":"venting","topic_domain":"existential","needs_advice":false,'
    '"crisis_flag":true,"crisis_confidence":0.85}')


def build_user_prompt(message: str, recent: str = "") -> str:
    context = f"Just before this, for context only:\n{recent}\n\n" if recent else ""
    return f"{context}Label this message:\n{message}"


def _label(value, allowed: list[str], default: str) -> str:
    text = str(value or "").strip().lower().replace(" ", "_").replace("-", "_")
    return text if text in allowed else default


def _number(value, low: float, high: float, default: float) -> float:
    try:
        return max(low, min(high, float(value)))
    except (TypeError, ValueError):
        return default


def _boolean(value) -> bool:
    return value.strip().lower() == "true" if isinstance(value, str) else bool(value)


def parse_classification(raw: str) -> ModelReading:
    """JSON text -> typed output. Raises ValueError when there is no JSON object to read."""
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("classifier did not return an object")
    label = _label(data.get("primary_label"), EMOTIONS, "")
    if not label:                 # "excitement" is not on the list, but its position still says joy
        try:
            label = nearest_label(float(data["valence"]), _number(data.get("arousal"), 0.0, 1.0, 0.3))
        except (KeyError, TypeError, ValueError):
            raise ValueError("classifier named no feeling") from None
    crisis = _boolean(data.get("crisis_flag"))
    return ModelReading(
        primary_label=label,
        valence=_number(data.get("valence"), -1.0, 1.0, 0.0),
        arousal=_number(data.get("arousal"), 0.0, 1.0, 0.0),
        crisis_flag=crisis,
        # A flag with no number is still a flag: never let a missing field silence it.
        crisis_confidence=_number(data.get("crisis_confidence"), 0.0, 1.0, 0.7) if crisis else 0.0,
        primary_intent=_label(data.get("primary_intent"), INTENTS, IntentLabel.CASUAL_CHAT.value),
        needs_advice=_boolean(data.get("needs_advice")),
        topic_domain=_label(data.get("topic_domain"), TOPICS, TopicDomain.OTHER.value))


def make_classifier(complete_fn: Callable[[str, str], str],
                    recent_fn: Optional[Callable[[], str]] = None
                    ) -> Callable[[str], ModelReading]:
    """``complete_fn(system, prompt) -> str`` in, ``message -> ModelReading`` out."""
    def _classify(message: str) -> ModelReading:
        recent = recent_fn() if recent_fn is not None else ""
        return parse_classification(complete_fn(SYSTEM_PROMPT, build_user_prompt(message, recent)))
    return _classify
