"""Audit-log recording and admin queries.

``record_audit`` only adds a row; the caller owns the transaction so
the audit entry commits atomically with the change it describes.
Snapshots must contain only safe, non-secret field values.
"""

import json
from datetime import datetime

from sqlalchemy.orm import Session, joinedload

from app.models.audit_log import AuditLog

_FORBIDDEN_KEYS = {"password", "new_password", "hashed_password", "token"}


def _clean(snapshot: dict | None) -> str | None:
    if not snapshot:
        return None
    safe = {
        key: (value.value if hasattr(value, "value") else value)
        for key, value in snapshot.items()
        if key not in _FORBIDDEN_KEYS
    }
    return json.dumps(safe, ensure_ascii=False, default=str)


def record_audit(
    db: Session,
    *,
    actor_id: int | None,
    action: str,
    entity_type: str,
    entity_id: int | None = None,
    before: dict | None = None,
    after: dict | None = None,
    reason: str | None = None,
) -> AuditLog:
    entry = AuditLog(
        actor_id=actor_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        before=_clean(before),
        after=_clean(after),
        reason=reason,
    )
    db.add(entry)
    return entry


def list_audit_logs(
    db: Session,
    *,
    actor_id: int | None = None,
    action: str | None = None,
    entity_type: str | None = None,
    entity_id: int | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[AuditLog]:
    query = db.query(AuditLog).options(joinedload(AuditLog.actor))
    if actor_id is not None:
        query = query.filter(AuditLog.actor_id == actor_id)
    if action:
        query = query.filter(AuditLog.action == action)
    if entity_type:
        query = query.filter(AuditLog.entity_type == entity_type)
    if entity_id is not None:
        query = query.filter(AuditLog.entity_id == entity_id)
    if date_from is not None:
        query = query.filter(AuditLog.created_at >= date_from)
    if date_to is not None:
        query = query.filter(AuditLog.created_at <= date_to)
    return (
        query.order_by(AuditLog.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
