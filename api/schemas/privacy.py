"""What Nova knows and what the user can do about it."""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class MemoryOut(BaseModel):
    memory_id: str
    summary: str
    importance: float = 0.0
    created_at: Optional[str] = None
    topic_tags: list[str] = []
    kept_for_good: bool = False              # anchored: never fades
    faded: bool = False
    forget_on: Optional[str] = None


class EarlierOut(BaseModel):
    """What used to be so."""
    statement: str
    until: str


class EndedOut(EarlierOut):
    memory_id: str


class SemanticOut(BaseModel):
    memory_id: str
    statement: str
    confidence: float = 0.0
    learned_at: Optional[str] = None
    times_confirmed: int = 0
    earlier: list[EarlierOut] = []           # latest first


class MemoryAuditOut(BaseModel):
    episodic: list[MemoryOut] = []
    semantic: list[SemanticOut] = []


class SituationOut(BaseModel):
    situation_id: str
    description: str
    stressful: bool = False
    started_at: Optional[str] = None


class SensitivityOut(BaseModel):
    trigger_id: str
    description: str


class BeliefOut(BaseModel):
    """Something Nova believes about herself, and what she thought before a conversation changed it."""
    statement: str
    used_to_think: Optional[str] = None
    changed_at: Optional[str] = None


class KnowledgeOut(BaseModel):
    """Everything Nova holds about them as things she simply knows, in the words she would use."""
    name: Optional[str] = None
    facts: list[SemanticOut] = []
    ongoing: list[SituationOut] = []
    helps: list[str] = []
    upsets: list[SensitivityOut] = []
    noticed: list[str] = []                  # what keeps coming round for them
    used_to_be: list[EndedOut] = []        # facts that ended with nothing in their place
    nova_believes: list[BeliefOut] = []


class NameIn(BaseModel):
    name: str


class FactIn(BaseModel):
    text: str


class ForgottenOut(BaseModel):
    receipt: str


class ReceiptIn(BaseModel):
    receipt: str


class ReceiptOut(BaseModel):
    genuine: bool
    kind: Optional[str] = None
    places: int = 0
    at: Optional[str] = None


class MemoryCorrectionIn(BaseModel):
    correction_type: str                     # edit | anchor | downgrade | expire | confirm
    new_content: Optional[str] = None
    expiry_date: Optional[str] = None        # YYYY-MM-DD


class WipeIn(BaseModel):
    confirm: str


class ImportOut(BaseModel):
    restored: dict[str, int] = {}


class SettingsOut(BaseModel):
    outreach_enabled: bool = True
    outreach_quiet_until: Optional[str] = None
    timezone: str = "UTC"


class SettingsIn(BaseModel):
    outreach_enabled: Optional[bool] = None
    quiet_days: Optional[int] = None         # 0 ends a quiet period early


class IntegrityOut(BaseModel):
    status: str          # INTACT | TAMPER_DETECTED
    audit_chain_ok: bool
    privacy_chain_ok: bool
    safety_chain_ok: bool


class SyncDeltaIn(BaseModel):
    delta_id: str
    source_device: str
    seq: int = 0
    encrypted_payload: str        # opaque AES ciphertext — server never decrypts
    size_bytes: Optional[int] = None


class SyncPushOut(BaseModel):
    stored: bool
    delta_id: str


class SyncDeltaOut(BaseModel):
    cursor: int
    delta_id: str
    source_device: str
    seq: int
    encrypted_payload: str
    size_bytes: int = 0


class SyncPullOut(BaseModel):
    deltas: list[SyncDeltaOut] = []
    cursor: int = 0


class SyncStatusOut(BaseModel):
    total_deltas: int
    by_device: dict = {}
    latest_cursor: int = 0
