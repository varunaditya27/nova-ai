"""The real backend with a scripted model and a few weeks of history, for the browser tests.

    python -m tests.app.server            # http://127.0.0.1:8000, a throwaway database

Everything but the model is the app itself. ``frontend/playwright.config.ts`` starts it."""
from __future__ import annotations

import os
import sys
import tempfile
from datetime import UTC, datetime, timedelta

import sqlalchemy as sa
import uvicorn

from api import main, sittings
from api.state import build_app_state
from background import consolidation_job, life_calendar_job, narrative_arc_job, social_pattern_job, weekly_summary_job
from config import load_config
from infra.db import init_db
from tests.app.conftest import ScriptedModel

CODE = """Two ways to think about it:

1. **Token bucket** allows short bursts, then holds a steady rate.
2. **Sliding window** never allows more than the limit in any window.

```python
class Bucket:
    def allow(self) -> bool:
        self.refill()
        if self.tokens < 1:
            return False
        self.tokens -= 1
        return True
```

I'd say token bucket, and mention the burst before they ask."""

SAD = {"primary_label": "sadness", "valence": -0.6, "arousal": 0.4}
JOY = {"primary_label": "joy", "valence": 0.9, "arousal": 0.8, "primary_intent": "share_good_news"}

# days ago, hour, message, reply, reading, notes
HISTORY = [
    (24, 20, "hey, I'm Asha", "Hi Asha. What brings you here tonight?", {}, {"name": "Asha"}),
    (24, 20.05, "third year of college, information science in Bengaluru. mostly tired",
     "Tired from the work, or tired of it?", {},
     {"facts": ["Studies information science in Bengaluru, third year"], "ongoing": [{"what": "Third year of college", "stressful": True}]}),
    (17, 22, "my sister Priya is moving to Pune and it's weirdly sad",
     "That is sad. Who's going to steal your chargers now?", SAD,
     {"people": [{"name": "Priya", "relationship": "family", "note": "Moving to Pune"}],
      "moment": {"summary": "Her sister Priya is moving to Pune, and it made her sadder than she expected", "topics": ["family"], "importance": 4}}),
    (17, 22.1, "please don't give me pep talks when I'm low. just help me plan",
     "Noted. No pep talks. What's first on the list?", {},
     {"helps": ["Help with planning"], "upsets": ["Pep talks when she is low"]}),
    (12, 19, "Rohan and I fought about the project again. he never does his part",
     "Again. What did he say when you called it out?", {"primary_label": "anger", "valence": -0.5, "arousal": 0.7},
     {"people": [{"name": "Rohan", "relationship": "classmate", "note": "Does not do his part of the project"}]}),
    (12, 19.1, "explain token bucket vs sliding window, with python", CODE, {"primary_intent": "seek_information", "topic_domain": "technical"}, {}),
    (9, 21, "interview at Razorpay on thursday, kinda terrified. my goal is to get an internship this year",
     "Pick one project and be able to explain every decision in it. Which one would you defend?", {"primary_label": "fear", "valence": -0.5, "arousal": 0.7},
     {"ongoing": [{"what": "Interviewing at Razorpay", "stressful": True}]}),
    (3, 18, "GOT THE OFFER!!!!", "ASHA. Yes! Who heard first?", JOY,
     {"facts": ["Has an internship at Razorpay starting in June"],
      "moment": {"summary": "She got the internship offer from Razorpay", "topics": ["career"], "importance": 5},
      "life_event": {"title": "Got the internship at Razorpay", "kind": "career_transition"}}),
    (1, 22, "telling amma about the offer tonight, a bit nervous about moving out",
     "Tell her about the offer first, and the moving part over tea. How do you think she'll take it?", {},
     {"people": [{"name": "Amma", "relationship": "family", "note": "Hearing about the offer"}]}),
]
GOAL = {"about": "new", "title": "Get an internship this year", "why": "To find out if they are any good at this",
        "in_the_way": "Freezes on graph questions", "helps": "Explaining it to Priya first", "sure": 0.95}
JOURNAL = {
    "title": "The year of the offer", "summary": "You began this one tired, in the third year, not sure if it was the work or "
    "something else. Then Priya's move, the fights with Rohan over the project, and the interview you were "
    "terrified of. On a Tuesday evening you wrote in capital letters: you got it.",
    "growth": ["You say what helps you now: plans, not pep talks."], "theme": "Work and home",
    "headline": "A month of talking", "narrative": "A month ago you told me your name and that you were tired.",
    "questions": ["Who did you want to tell first?"], "standout": "You told your mother over tea."}


def live_in(nova, model) -> None:
    now = datetime.now(UTC)
    today = nova.clock.local(now).replace(hour=0, minute=0, second=0, microsecond=0)
    model.steps = {"milestones": [{"title": "Finish the resume", "days_from_now": -5}, {"title": "Three mock interviews", "days_from_now": 12}],
                   "habits": [{"title": "One practice problem", "frequency": "daily"}]}
    for n, (ago, hour, message, reply, reading, notes) in enumerate(HISTORY):
        model.reading, model.notes, model.reply = reading, notes, reply
        model.goal = GOAL if "my goal is" in message else {"about": None}
        nova.orchestrator.run_turn(nova.default_user_id, message, now=(today - timedelta(days=ago) + timedelta(hours=hour)).astimezone(UTC),
                                   session_id=f"day-{ago}")
        if n == 2:
            nova.onboarding.settle()
    model.reading, model.notes, model.goal, model.journal = {}, {}, {"about": None}, JOURNAL
    for job in (sittings, consolidation_job, weekly_summary_job, narrative_arc_job, social_pattern_job, life_calendar_job):
        job.run(nova)


def answer(message: str) -> str:
    if "code" in message.lower():
        return CODE
    return "That sounds like a day. What was the best ten minutes of it?"


def build(empty: bool = False):
    os.environ.setdefault("NOVA_DATA_DIR", tempfile.mkdtemp())
    model = ScriptedModel()
    config = load_config()
    config["system"].update(post_turn_background=False, chroma_host="127.0.0.1", chroma_port=1)
    config["scheduler"]["enabled"] = False
    config["memory"].update(recall_min_semantic=0.3, reinforcement_similarity=0.3)
    # A file, unlike the tests' own database: a browser asks for several things at once, and one connection cannot answer them.
    engine = sa.create_engine(f"sqlite+pysqlite:///{tempfile.mkdtemp()}/nova.db", connect_args={"timeout": 30})
    init_db(engine)
    nova = build_app_state(config, llm_clients={"system1": model, "system2": model, "embed": model}, engine=engine)
    if not empty:
        live_in(nova, model)
    model.reply = answer
    return nova


if __name__ == "__main__":
    app_state = build(empty="--empty" in sys.argv)
    main.build_app_state = lambda: app_state
    uvicorn.run(main.create_app(), host="127.0.0.1", port=int(os.environ.get("PORT", "8000")), log_level="warning")
