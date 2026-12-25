"""Verify the tamper-evident chains: memory audit (Layer 2), safety record (11), privacy audit (12)."""
from __future__ import annotations

import logging

from infra.db.privacy_audit import PostgresPrivacyAudit
from infra.db.safety_record_store import PostgresSafetyRecordStore

logger = logging.getLogger("nova.jobs")


def run(app) -> dict:
    checks = {
        "audit_chain_ok": app.audit.verify(),
        "privacy_chain_ok": PostgresPrivacyAudit(app.session_factory, app.default_user_id).verify(),
        "safety_chain_ok": PostgresSafetyRecordStore(app.session_factory, app.default_user_id).verify_chain()}
    if not all(checks.values()):
        logger.error("integrity check failed: %s", checks)
    return {"status": "INTACT" if all(checks.values()) else "TAMPER_DETECTED", **checks}
