"""Admin review of experimental ML suggestions (Phase 4).

The ML classifier only ever suggested a category; system rules
decided type/severity/priority/safety. Here an admin records the
correct final label (ground truth) for tickets where ML disagreed
with rules or was low-confidence. Reviewed real tickets can be
exported as training data, clearly separated from synthetic data.
No retraining happens here: the retrain gate (minimum reviewed real
samples per category + held-out evaluation + explicit approval) is
reported, never auto-executed. Review never changes a ticket's
severity/priority/safety, and type changes only via the existing
admin classification-edit flow.
"""

import csv
import io
import json
import re
from collections import Counter
from datetime import datetime, timezone

from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.models.ticket import Ticket
from app.models.user import User
from app.services.analysis_service import MAINTENANCE_TYPES
from app.services.audit_service import record_audit
from app.services.errors import ServiceError
from app.services.transactions import write_transaction


def _aware(value):
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _needs_review(ticket: Ticket) -> bool:
    if not ticket.ml_category_ar or ticket.ml_final_label:
        return False
    rules = ticket.rules_category or ticket.maintenance_type
    return bool(ticket.ml_low_confidence) or ticket.ml_category_ar != rules


def item_to_dict(ticket: Ticket) -> dict:
    reviewer = None
    return {
        "ticket_id": ticket.id,
        "title": ticket.title,
        "description": ticket.description,
        "maintenance_type": ticket.maintenance_type,
        "rules_category": ticket.rules_category or ticket.maintenance_type,
        "ml_category": ticket.ml_category,
        "ml_category_ar": ticket.ml_category_ar,
        "ml_confidence": ticket.ml_confidence,
        "ml_low_confidence": ticket.ml_low_confidence,
        "ml_model_version": ticket.ml_model_version,
        "final_label": ticket.ml_final_label,
        "reviewed_by_name": reviewer,
        "reviewed_at": _aware(ticket.ml_reviewed_at),
        "review_note": ticket.ml_review_note,
        "created_at": _aware(ticket.created_at),
        "building_number": ticket.building_number,
    }


def _with_reviewer(db: Session, ticket: Ticket) -> dict:
    data = item_to_dict(ticket)
    if ticket.ml_reviewed_by:
        reviewer = db.get(User, ticket.ml_reviewed_by)
        data["reviewed_by_name"] = reviewer.full_name if reviewer else None
    return data


def review_queue(
    db: Session, limit: int = 50, offset: int = 0
) -> dict:
    tickets = (
        db.query(Ticket)
        .filter(
            Ticket.ml_category_ar.isnot(None),
            Ticket.ml_final_label.is_(None),
            or_(
                Ticket.ml_low_confidence.is_(True),
                Ticket.ml_category_ar != Ticket.rules_category,
            ),
        )
        .order_by(Ticket.created_at.asc(), Ticket.id.asc())
        .all()
    )
    # rules_category may be null on legacy rows; filter precisely.
    tickets = [t for t in tickets if _needs_review(t)]
    page = tickets[offset:offset + limit]
    return {
        "items": [_with_reviewer(db, t) for t in page],
        "total": len(tickets),
    }


def review_ticket(
    db: Session, admin: User, ticket_id: int,
    choice: str, category: str | None, note: str | None,
) -> dict:
    with write_transaction(db):
        ticket = db.get(Ticket, ticket_id)
        if ticket is None:
            raise ServiceError(404, "البلاغ غير موجود")
        if not ticket.ml_category_ar:
            raise ServiceError(
                409, "لا يوجد اقتراح ML محفوظ لهذا البلاغ لمراجعته"
            )
        rules = ticket.rules_category or ticket.maintenance_type
        if choice == "accept_rules":
            label = rules
        elif choice == "accept_ml":
            label = ticket.ml_category_ar
        elif choice == "other":
            if category not in MAINTENANCE_TYPES:
                raise ServiceError(422, "اختر تصنيفًا معتمدًا")
            label = category
        else:
            raise ServiceError(422, "خيار مراجعة غير صالح")
        before = {"final_label": ticket.ml_final_label}
        ticket.ml_final_label = label
        ticket.ml_reviewed_by = admin.id
        ticket.ml_reviewed_at = datetime.now(timezone.utc)
        ticket.ml_review_note = (note or "").strip() or None
        db.flush()
        record_audit(
            db, actor_id=admin.id, action="ml_suggestion_reviewed",
            entity_type="ticket", entity_id=ticket.id, before=before,
            after={
                "final_label": label, "rules_category": rules,
                "ml_category_ar": ticket.ml_category_ar,
                "ml_confidence": ticket.ml_confidence,
                "choice": choice,
            },
            reason=ticket.ml_review_note,
        )
    return _with_reviewer(db, db.get(Ticket, ticket_id))


def _rate(numerator: int, denominator: int) -> float | None:
    if not denominator:
        return None
    return round(100 * numerator / denominator, 1)


def metrics(db: Session) -> dict:
    tickets = (
        db.query(Ticket)
        .filter(Ticket.ml_category_ar.isnot(None))
        .all()
    )
    reviewed = [t for t in tickets if t.ml_final_label]
    queue = [t for t in tickets if _needs_review(t)]
    ml_rules_agree = sum(
        1 for t in tickets
        if t.ml_category_ar == (t.rules_category or t.maintenance_type)
    )
    ml_final_agree = sum(
        1 for t in reviewed if t.ml_category_ar == t.ml_final_label
    )
    rules_final_agree = sum(
        1 for t in reviewed
        if (t.rules_category or t.maintenance_type) == t.ml_final_label
    )
    low = sum(1 for t in tickets if t.ml_low_confidence)
    by_category = Counter(t.ml_final_label for t in reviewed)
    minimum = settings.ML_RETRAIN_MIN_PER_CATEGORY
    missing = {
        category: minimum - by_category.get(category, 0)
        for category in MAINTENANCE_TYPES
        if by_category.get(category, 0) < minimum
    }
    return {
        "total_with_suggestion": len(tickets),
        "reviewed": len(reviewed),
        "unreviewed": len(tickets) - len(reviewed),
        "queue_count": len(queue),
        "ml_rules_agreement_rate": _rate(ml_rules_agree, len(tickets)),
        "ml_final_agreement_rate": _rate(ml_final_agree, len(reviewed)),
        "rules_final_agreement_rate": _rate(
            rules_final_agree, len(reviewed)
        ),
        "low_confidence_rate": _rate(low, len(tickets)),
        "reviewed_by_category": {
            category: by_category.get(category, 0)
            for category in MAINTENANCE_TYPES
        },
        "retrain_gate": {
            "min_per_category": minimum,
            "ready": not missing,
            "missing": missing,
        },
    }


def _scrub(text: str, ticket: Ticket) -> str:
    """Remove obvious identifiers from exported training text.
    Best-effort only (documented): emails, phone-like and long digit
    sequences, and the customer's name / unit numbers when present."""
    cleaned = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "[بريد]", text or "")
    cleaned = re.sub(r"\+?\d[\d\s-]{7,}\d", "[رقم]", cleaned)
    if ticket.customer and ticket.customer.full_name:
        cleaned = cleaned.replace(ticket.customer.full_name, "[عميل]")
    for value in (ticket.building_number, ticket.apartment_number):
        if value:
            cleaned = re.sub(
                rf"(?<!\d){re.escape(str(value))}(?!\d)", "[وحدة]", cleaned
            )
    return cleaned.strip()


def export_reviewed(
    db: Session, admin: User, fmt: str = "jsonl"
) -> tuple[bytes, str, str]:
    """Admin-only export of reviewed REAL tickets. Audited."""
    tickets = (
        db.query(Ticket)
        .options(joinedload(Ticket.customer))
        .filter(Ticket.ml_final_label.isnot(None))
        .order_by(Ticket.id.asc())
        .all()
    )
    rows = [
        {
            "text": _scrub(t.description, t),
            "label": t.ml_final_label,
            "rules_category": t.rules_category or t.maintenance_type,
            "ml_category_ar": t.ml_category_ar,
            "ml_confidence": t.ml_confidence,
            "ml_model_version": t.ml_model_version,
            "source": "real_reviewed",
            "date": _aware(t.created_at).date().isoformat()
            if t.created_at else None,
        }
        for t in tickets
    ]
    with write_transaction(db):
        record_audit(
            db, actor_id=admin.id, action="ml_training_export",
            entity_type="ml_review", entity_id=None,
            after={"format": fmt, "rows": len(rows)},
        )
    if fmt == "csv":
        buffer = io.StringIO()
        writer = csv.DictWriter(
            buffer,
            fieldnames=[
                "text", "label", "rules_category", "ml_category_ar",
                "ml_confidence", "ml_model_version", "source", "date",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)
        return (
            ("﻿" + buffer.getvalue()).encode("utf-8"),
            "text/csv; charset=utf-8",
            "ml-reviewed-training.csv",
        )
    lines = "\n".join(
        json.dumps(row, ensure_ascii=False) for row in rows
    )
    return (
        (lines + ("\n" if lines else "")).encode("utf-8"),
        "application/x-ndjson; charset=utf-8",
        "ml-reviewed-training.jsonl",
    )
