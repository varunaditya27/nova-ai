"""AppState: the running app. One user, one set of stores, one clock."""
from __future__ import annotations

import threading
from dataclasses import dataclass, field
from typing import Any

from api.clock import Clock
from api.embedding import CachedEmbedder
from infra.db.audit_trail import PostgresAuditTrail
from infra.db.goal_store import PostgresGoalStore
from infra.db.job_store import PostgresJobStore
from infra.db.longitudinal_store import PostgresLongitudinalStore
from infra.db.memory_store import PostgresMemoryStore
from infra.db.message_store import PostgresMessageStore
from infra.db.onboarding_store import PostgresOnboardingStore
from infra.db.proactive_store import PostgresProactiveQueue
from infra.db.relationship_store import PostgresRelationshipStore
from infra.db.safety_store import PostgresSafetyLog
from infra.db.session_store import Sittings
from infra.db.settings_store import PostgresSettings
from infra.db.social_store import PostgresSocialStore
from infra.db.thread_store import PostgresThreadStore
from infra.db.tool_record_store import PostgresToolRecords


@dataclass
class AppState:
    config: dict
    llm_clients: dict
    engine: Any
    session_factory: Any
    vector_store: Any
    default_user_id: str
    clock: Clock = None
    embedder: CachedEmbedder = None
    tools: Any = None
    speaker: Any = None
    listener: Any = None
    post_turn: Any = None
    orchestrator: Any = None
    turn_lock: threading.Lock = field(default_factory=threading.Lock)   # one conversation, one turn at a time
    # Stores for the one user, built once in __post_init__.
    messages: PostgresMessageStore = field(init=False)
    memories: PostgresMemoryStore = field(init=False)
    audit: PostgresAuditTrail = field(init=False)
    people: PostgresSocialStore = field(init=False)
    goals: PostgresGoalStore = field(init=False)
    threads: PostgresThreadStore = field(init=False)
    queue: PostgresProactiveQueue = field(init=False)
    longitudinal: PostgresLongitudinalStore = field(init=False)
    relationship: PostgresRelationshipStore = field(init=False)
    onboarding: PostgresOnboardingStore = field(init=False)
    safety: PostgresSafetyLog = field(init=False)
    jobs: PostgresJobStore = field(init=False)
    settings: PostgresSettings = field(init=False)
    records: PostgresToolRecords = field(init=False)
    sittings: Sittings = field(init=False)

    def __post_init__(self) -> None:
        sf, uid = self.session_factory, self.default_user_id
        self.clock = self.clock or Clock(self.config)
        self.embedder = self.embedder or CachedEmbedder(self.llm_clients["embed"])
        self.messages = PostgresMessageStore(sf, uid)
        self.memories = PostgresMemoryStore(sf)
        self.audit = PostgresAuditTrail(sf, uid)
        self.people = PostgresSocialStore(sf)
        self.goals = PostgresGoalStore(sf, uid)
        self.threads = PostgresThreadStore(sf, uid)
        self.queue = PostgresProactiveQueue(sf, uid)
        self.longitudinal = PostgresLongitudinalStore(sf, uid)
        self.relationship = PostgresRelationshipStore(sf, uid)
        self.onboarding = PostgresOnboardingStore(sf, uid)
        self.safety = PostgresSafetyLog(sf)
        self.jobs = PostgresJobStore(sf, uid)
        self.settings = PostgresSettings(sf, uid)
        self.records = PostgresToolRecords(sf, uid)
        self.sittings = Sittings(sf, uid)

    def setting(self, section: str, key: str, default):
        return (self.config.get(section) or {}).get(key, default)

    def their_name(self) -> str:
        """What they go by; "" until they have said."""
        uwm = self.memories.load_uwm(self.default_user_id)
        return (uwm.profile.preferred_name if uwm else None) or ""

    def read_json(self, system: str, history: list, prompt: str) -> str:
        """The reading voice of the main model: deterministic, JSON only."""
        return self.llm_clients["system1"].complete(
            prompt, system=system, history=history, temperature=0.0, json_mode=True)

    def write_text(self, system: str, prompt: str, max_tokens: int = 220) -> str:
        """The writing voice, for anything that is not a chat reply (summaries, outreach)."""
        return self.llm_clients["system2"].complete(prompt, system=system, max_tokens=max_tokens)
