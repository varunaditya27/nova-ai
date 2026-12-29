"""The whole app, for real, with only the model scripted.

Every test here goes through the actual composition root, orchestrator, stores and routes. The one
stand-in is ``ScriptedModel``: it tells the app's different questions apart by their system prompt and
answers each from what the test set up. By default the database is in-memory SQLite; set
``NOVA_TEST_DATABASE_URL`` to a throwaway Postgres to run the same tests against the real thing."""
from __future__ import annotations

import json
import os
import re
from datetime import datetime, timedelta, timezone

import pytest
import sqlalchemy as sa
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool

from api import main
from api.state import build_app_state
from backend.layer2_memory.embedding import DeterministicEmbedder
from config import load_config
from infra.db import init_db
from infra.db.base import Base

NOON = datetime(2026, 12, 21, 6, 30, tzinfo=timezone.utc)          # Monday 21 December, 12:00 in India
CALM = {"primary_label": "neutral", "valence": 0.0, "arousal": 0.1, "confidence": 0.9, "crisis_flag": False,
        "crisis_confidence": 0.0, "primary_intent": "casual_chat", "needs_advice": False, "topic_domain": "other"}


class ModelDown(ConnectionError):
    pass


def _without_examples(history: list) -> tuple[list, bool]:
    """The conversation itself, and whether the examples of how Nova writes came before it."""
    marks = [n for n, turn in enumerate(history) if turn["content"].startswith("(That was other people")]
    return (history[marks[0] + 2:], True) if marks else (history, False)


class ScriptedModel:
    """What the model says, by which question it was asked."""

    def __init__(self) -> None:
        self.reading: dict = {}           # merged over CALM: Layer 3's reading of the next messages
        self.notes: dict | None = {}      # the Keeper's notes; None is unreadable output
        self.reply = "Tell me the rest."
        self.goal: dict = {"about": None}
        self.steps: dict = {"milestones": [], "habits": []}
        self.journal: dict = {}
        self.verdict = "both"
        self.danger = True
        self.doubts: dict = {"contradictions": []}
        self.written = "Noted."
        self.still_open: str | None = None
        self.over: list = []              # ids of facts the latest message has ended
        self.bears: list = []             # ids of earlier moments that bear on bad news
        self.lasting: list = []           # facts the second look finds
        self.now: dict = {}               # facts the change step rewords
        self.down = False
        self.shown_examples = False
        self.calls: list[tuple[str, str, list, str]] = []           # (question, system, history, prompt)
        self._words = DeterministicEmbedder(dim=512)

    def complete(self, prompt, *, system=None, history=None, temperature=None, max_tokens=None, json_mode=False):
        if self.down:
            raise ModelDown("connection refused")
        question = self._question(system or "")
        history, self.shown_examples = _without_examples(list(history or []))
        self.calls.append((question, system or "", history, prompt))
        answer = {"reading": {**CALM, **self.reading}, "notes": self.notes, "journal": self.journal,
                  "doubts": self.doubts, "verdict": {"verdict": self.verdict}, "danger": {"danger": self.danger}, "goal": self.goal, "steps": self.steps,
                  "log": {"about": self.written, "open": self.still_open}, "over": {"over": self.over, "now": self.now}, "bearing": {"bears": self.bears}, "lasting": {"facts": self.lasting}}
        if question == "reply":
            return self.reply(prompt) if callable(self.reply) else self.reply
        if question == "written":
            return self.written
        return "not json" if answer[question] is None else json.dumps(answer[question])

    model = "scripted"

    def trouble(self):
        return "unreachable" if self.down else None

    def embed(self, texts):
        if self.down:
            raise ModelDown("connection refused")
        return [self._words.embed(re.sub(r"[^\w\s]", " ", t)) for t in texts]

    @staticmethod
    def _question(system: str) -> str:
        for mark, question in (("You are Nova, writing in the journal", "journal"), ("You are Nova, ", "reply"),
                               ("You keep the memory notes", "notes"), ("holds the beliefs about herself", "doubts"),
                               ("You keep track of what one person", "goal"), ("You break a goal", "steps"),
                               ("Two notes about one person", "verdict"), ("Read this one message", "danger"), ("You keep a private log", "log"),
                               ("Facts Nova holds about one person", "over"),
                               ("Things this person told you earlier", "bearing"),
                               ("What one person just said", "lasting"), ("primary_label", "reading")):
            if mark in system:
                return question
        return "written"

    def asked(self, question: str) -> list[tuple[str, list, str]]:
        return [(system, history, prompt) for q, system, history, prompt in self.calls if q == question]

    @property
    def last_brief(self) -> str:
        """Everything the most recent reply was told: the system prompt and the note beside the message."""
        system, _, prompt = self.asked("reply")[-1]
        return system + prompt


def _engine():
    url = os.environ.get("NOVA_TEST_DATABASE_URL")
    if not url:
        engine = sa.create_engine("sqlite+pysqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
        init_db(engine)
        return engine
    engine = sa.create_engine(url)
    init_db(engine)
    with engine.begin() as connection:
        for table in reversed(Base.metadata.sorted_tables):
            connection.execute(sa.delete(table))
    return engine


@pytest.fixture
def model():
    return ScriptedModel()


@pytest.fixture
def nova(model, tmp_path, monkeypatch):
    """The running app. Post-turn work runs inline, so what a turn leaves behind is there to look at."""
    monkeypatch.setattr("api.state.connect_vector_store", lambda config: None)
    config = load_config(env={"NOVA_DATA_DIR": str(tmp_path / "nova-data")})
    config["system"]["post_turn_background"] = False
    config["scheduler"]["enabled"] = False
    config["memory"].update(recall_min_semantic=0.3, reinforcement_similarity=0.3)     # word overlap, not nomic
    app = build_app_state(config, llm_clients={"system1": model, "system2": model, "embed": model}, engine=_engine())
    yield app
    app.engine.dispose()


@pytest.fixture
def client(nova, monkeypatch):
    """HTTP, through the real middleware and routes."""
    monkeypatch.setattr(main, "build_app_state", lambda: nova)
    monkeypatch.setattr(nova.engine, "dispose", lambda *a, **k: None)
    app: FastAPI = main.create_app()
    with TestClient(app, raise_server_exceptions=False) as http:
        yield http


@pytest.fixture
def say(nova, model):
    """``say("hello", days=1)``: one turn at noon that many days in, optionally with the reading, notes or
    reply it should get. Returns the finished turn."""
    def _say(message, *, days=0.0, minutes=0.0, session="s1", reading=None, notes=None, reply=None, typing=None):
        if reading is not None:
            model.reading = reading
        if notes is not None:
            model.notes = notes
        if reply is not None:
            model.reply = reply
        try:
            return nova.orchestrator.run_turn(
                nova.default_user_id, message, now=NOON + timedelta(days=days, minutes=minutes), session_id=session,
                client_metadata=typing)
        finally:
            model.notes = {}
    return _say


@pytest.fixture
def friends(nova):
    """They have known each other for a while: cold start is over and outreach is allowed."""
    for n in range(12):
        nova.onboarding.record_turn(f"earlier-{n}")
        nova.relationship.record_turn(f"earlier-{n}")
    nova.onboarding.settle()
