# Layer 3 — Emotion & Reasoning

What a message means, from this person, today: the feeling, what they want from the reply, and what kind of moment it
is.

**Code:** `backend/layer3_reasoning/`, called from `api/steps/listening.py`.

<p align="center"><img src="diagrams/reading.svg" alt="One model call reads feeling and intent. How the message was written, the last two weeks and how close they are are weighed with it by fixed rules, which choose the stance and the kind of moment." width="100%"></p>

*Figure: one model call, then fixed rules.*

## In order

1. **Read** (`llm_classifier.py`). One model call names the feeling, valence and arousal, the intent, the topic,
   whether they ask for advice, and whether they may be in danger. The prompt spells out every allowed label, because
   a small model told only the key invents its own. The last four lines of the conversation come along for context.
   English, Hindi, Kannada and mixtures work.
2. **Feeling and intent** (`emotion_classifier.py`, `intent_classifier.py`). The reading, corrected by plain wording
   ("should I…" asks for advice whatever the model says).
3. **The last two weeks** (`background_state.py`). The moods on record, the latest counting most, their trend, and
   what is weighing on them, make one label from *stable positive* to *significant negative drift*. It needs three
   moods. It colours the reading of a message and never overrides it.
4. **"I'm fine"** (`stated_vs_felt.py`). Words much rosier than the way they were written, or brushing off a bad
   stretch. If they barely know each other Nova does nothing with it; later she leaves a small opening; once they are
   close she may say that she noticed.
5. **Stance** (`posture.py`): hold, help, celebrate, think along, inform, change the subject with them, or say very
   little. Each comes with one concrete instruction. Someone who asks for advice gets it: withholding help is not
   listening either.
6. **Kind of moment** (`mode_resolver.py`): the first of these that fits.

| Mode | When |
|---|---|
| `crisis` | Flagged with confidence over 0.65. Layer 11 decides what happens |
| `social_coaching` | Asks what to do about a person |
| `emotional_support` | Valence below -0.4, however quiet; hurt by someone without asking what to do; or "I'm fine" in a bad stretch |
| `celebration` | Joy, pride or relief, sharing good news |
| `technical_discussion` | A question about studies or work |
| `goal_planning` | Setting a goal or weighing a decision |
| `life_review` | They ask to look back |
| `casual` | Everything else |

The mode sets the length of the reply (Layer 4), its layout and pace (Layer 9), and what may be brought up (Layers 5
and 7).

## When the model cannot be reached

The packet says so (`classifier_ok`), the message counts as neutral and casual, and nothing is recorded as a mood.
Layer 11 then errs towards care.

## Decisions

- **The rules decide the stance, not the writing model.** That is what makes it testable.
- **Instructions are concrete.** "Acknowledge their feelings" gets a 7B model to say "that must be tough". "Use a
  detail from their message, then stop" does not.
- **Grief is quiet.** Low arousal never hides a bad time.

`python -m evals reading` measures the classifier.
