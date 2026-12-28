"""Ticket costs & spare parts (Phase 4).

Money is integer halalas. Entries are drafts until an admin approves.
Technicians add/edit/delete only their own draft entries on tickets
currently assigned to them, and only before completion; admins may
edit/delete any entry. Customers see no entries at all — only the
approved total when an admin marks costs visible on the ticket
(default hidden). Tracked part stock is decremented on entry create
and restored exactly once on edit/delete.
"""

import csv
import io
from collections import defaultdict
from datetime import datetime, timezone

from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.models.costs import CostKind, CostStatus, Part, TicketCostEntry
from app.models.ticket import Ticket, TicketStatus
from app.models.user import User, UserRole
from app.services.audit_service import record_audit
from app.services.errors import ServiceError
from app.services.transactions import write_transaction


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _aware(value):
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _visible_ticket(db: Session, user: User, ticket_id: int) -> Ticket:
    ticket = db.get(Ticket, ticket_id)
    if ticket is None:
        raise ServiceError(404, "البلاغ غير موجود")
    if user.role == UserRole.ADMIN:
        return ticket
    if user.role == UserRole.CUSTOMER and ticket.customer_id == user.id:
        return ticket
    if user.role == UserRole.TECHNICIAN and ticket.technician_id == user.id:
        return ticket
    raise ServiceError(404, "البلاغ غير موجود")


def entry_to_dict(entry: TicketCostEntry) -> dict:
    return {
        "id": entry.id,
        "ticket_id": entry.ticket_id,
        "kind": entry.kind.value if hasattr(entry.kind, "value")
        else str(entry.kind),
        "part_id": entry.part_id,
        "part_name": entry.part.name if entry.part else None,
        "description": entry.description,
        "quantity": entry.quantity,
        "unit_price_halalas": entry.unit_price_halalas,
        "total_halalas": entry.total_halalas,
        "status": entry.status.value if hasattr(entry.status, "value")
        else str(entry.status),
        "created_by": entry.created_by,
        "created_by_name": entry.creator.full_name if entry.creator else None,
        "approved_by": entry.approved_by,
        "approved_at": _aware(entry.approved_at),
        "created_at": _aware(entry.created_at),
        "updated_at": _aware(entry.updated_at),
    }


def list_costs(db: Session, user: User, ticket_id: int) -> dict:
    ticket = _visible_ticket(db, user, ticket_id)
    entries = (
        db.query(TicketCostEntry)
        .options(
            joinedload(TicketCostEntry.part),
            joinedload(TicketCostEntry.creator),
        )
        .filter(TicketCostEntry.ticket_id == ticket_id)
        .order_by(TicketCostEntry.id.asc())
        .all()
    )
    draft = sum(
        e.total_halalas for e in entries if e.status == CostStatus.DRAFT
    )
    approved = sum(
        e.total_halalas for e in entries if e.status == CostStatus.APPROVED
    )
    if user.role == UserRole.CUSTOMER:
        # Entries and draft figures never reach the customer.
        return {
            "entries": [],
            "currency": settings.CURRENCY,
            "totals": {
                "draft_halalas": 0,
                "approved_halalas": approved
                if ticket.cost_visible_to_customer else 0,
                "total_halalas": approved
                if ticket.cost_visible_to_customer else 0,
            },
            "customer_visible_total_halalas": (
                approved if ticket.cost_visible_to_customer else None
            ),
            "cost_visible_to_customer": bool(
                ticket.cost_visible_to_customer
            ),
        }
    return {
        "entries": [entry_to_dict(e) for e in entries],
        "currency": settings.CURRENCY,
        "totals": {
            "draft_halalas": draft,
            "approved_halalas": approved,
            "total_halalas": draft + approved,
        },
        "customer_visible_total_halalas": (
            approved if ticket.cost_visible_to_customer else None
        ),
        "cost_visible_to_customer": bool(ticket.cost_visible_to_customer),
    }


def _validate_entry_data(data: dict) -> dict:
    cleaned = dict(data)
    if cleaned.get("kind") is not None:
        cleaned["kind"] = CostKind(cleaned["kind"])
    if cleaned.get("quantity") is not None:
        qty = int(cleaned["quantity"])
        if qty < 1 or qty > 100000:
            raise ServiceError(422, "الكمية يجب أن تكون بين 1 و100000")
        cleaned["quantity"] = qty
    if cleaned.get("unit_price_halalas") is not None:
        price = int(cleaned["unit_price_halalas"])
        if price < 0 or price > 100_000_000_00:
            raise ServiceError(422, "سعر الوحدة غير صالح")
        cleaned["unit_price_halalas"] = price
    if cleaned.get("description") is not None:
        cleaned["description"] = str(cleaned["description"]).strip()
        if not cleaned["description"]:
            raise ServiceError(422, "وصف بند التكلفة مطلوب")
    return cleaned


def _apply_stock(db: Session, entry: TicketCostEntry, direction: int) -> None:
    """direction +1 deduct, -1 restore; only for tracked stock."""
    if not entry.part_id:
        return
    part = db.get(Part, entry.part_id)
    if part is None or part.stock_qty is None:
        return
    if direction > 0:
        if entry.stock_decremented:
            return
        if part.stock_qty < entry.quantity:
            raise ServiceError(
                409,
                f"المخزون غير كافٍ لقطعة «{part.name}» "
                f"(المتاح {part.stock_qty})",
            )
        part.stock_qty -= entry.quantity
        entry.stock_decremented = True
    else:
        if not entry.stock_decremented:
            return
        part.stock_qty += entry.quantity
        entry.stock_decremented = False


def _require_can_write(user: User, ticket: Ticket) -> None:
    if user.role == UserRole.ADMIN:
        return
    if user.role == UserRole.TECHNICIAN and ticket.technician_id == user.id:
        if ticket.status == TicketStatus.COMPLETED:
            raise ServiceError(
                409, "لا يمكن تعديل التكاليف بعد إنهاء البلاغ؛ راجع الإدارة"
            )
        if ticket.status == TicketStatus.CANCELLED:
            raise ServiceError(409, "البلاغ ملغى")
        return
    raise ServiceError(403, "إضافة التكاليف متاحة للفني المسند أو الإدارة")


def add_cost(
    db: Session, user: User, ticket_id: int, data: dict
) -> TicketCostEntry:
    with write_transaction(db):
        ticket = _visible_ticket(db, user, ticket_id)
        _require_can_write(user, ticket)
        cleaned = _validate_entry_data(data)
        if cleaned.get("part_id"):
            part = db.get(Part, cleaned["part_id"])
            if part is None or not part.is_active:
                raise ServiceError(422, "قطعة الغيار غير موجودة")
            cleaned.setdefault("description", part.name)
            if cleaned.get("unit_price_halalas") is None:
                cleaned["unit_price_halalas"] = part.default_price_halalas
        entry = TicketCostEntry(
            ticket_id=ticket_id, created_by=user.id, **cleaned
        )
        entry.total_halalas = entry.quantity * entry.unit_price_halalas
        db.add(entry)
        db.flush()
        _apply_stock(db, entry, +1)
        db.flush()
        record_audit(
            db, actor_id=user.id, action="ticket_cost_added",
            entity_type="ticket", entity_id=ticket_id,
            after={"entry_id": entry.id, "kind": entry.kind.value,
                   "total_halalas": entry.total_halalas},
        )
        entry_id = entry.id
    return db.get(TicketCostEntry, entry_id)


def _get_entry(db: Session, ticket_id: int, entry_id: int) -> TicketCostEntry:
    entry = (
        db.query(TicketCostEntry)
        .options(
            joinedload(TicketCostEntry.part),
            joinedload(TicketCostEntry.creator),
        )
        .filter(
            TicketCostEntry.id == entry_id,
            TicketCostEntry.ticket_id == ticket_id,
        )
        .first()
    )
    if entry is None:
        raise ServiceError(404, "بند التكلفة غير موجود")
    return entry


def _require_can_modify(
    user: User, ticket: Ticket, entry: TicketCostEntry
) -> None:
    if user.role == UserRole.ADMIN:
        return
    _require_can_write(user, ticket)
    if entry.created_by != user.id:
        raise ServiceError(403, "يمكنك تعديل بنود التكلفة التي أضفتها فقط")
    if entry.status == CostStatus.APPROVED:
        raise ServiceError(
            409, "البند معتمد من الإدارة؛ لا يمكن تعديله أو حذفه"
        )


def update_cost(
    db: Session, user: User, ticket_id: int, entry_id: int, data: dict
) -> TicketCostEntry:
    with write_transaction(db):
        ticket = _visible_ticket(db, user, ticket_id)
        entry = _get_entry(db, ticket_id, entry_id)
        _require_can_modify(user, ticket, entry)
        cleaned = _validate_entry_data(data)
        _apply_stock(db, entry, -1)
        for field, value in cleaned.items():
            setattr(entry, field, value)
        if entry.part_id:
            part = db.get(Part, entry.part_id)
            if part is None or not part.is_active:
                raise ServiceError(422, "قطعة الغيار غير موجودة")
        entry.total_halalas = entry.quantity * entry.unit_price_halalas
        db.flush()
        _apply_stock(db, entry, +1)
        db.flush()
        record_audit(
            db, actor_id=user.id, action="ticket_cost_updated",
            entity_type="ticket", entity_id=ticket_id,
            after={"entry_id": entry.id,
                   "total_halalas": entry.total_halalas},
        )
    return _get_entry(db, ticket_id, entry_id)


def delete_cost(
    db: Session, user: User, ticket_id: int, entry_id: int
) -> None:
    with write_transaction(db):
        ticket = _visible_ticket(db, user, ticket_id)
        entry = _get_entry(db, ticket_id, entry_id)
        _require_can_modify(user, ticket, entry)
        _apply_stock(db, entry, -1)
        record_audit(
            db, actor_id=user.id, action="ticket_cost_deleted",
            entity_type="ticket", entity_id=ticket_id,
            before={"entry_id": entry.id,
                    "total_halalas": entry.total_halalas},
        )
        db.delete(entry)
        db.flush()


def approve_cost(
    db: Session, admin: User, ticket_id: int, entry_id: int
) -> TicketCostEntry:
    with write_transaction(db):
        _visible_ticket(db, admin, ticket_id)
        entry = _get_entry(db, ticket_id, entry_id)
        entry.status = CostStatus.APPROVED
        entry.approved_by = admin.id
        entry.approved_at = _now()
        db.flush()
        record_audit(
            db, actor_id=admin.id, action="ticket_cost_approved",
            entity_type="ticket", entity_id=ticket_id,
            after={"entry_id": entry.id,
                   "total_halalas": entry.total_halalas},
        )
    return _get_entry(db, ticket_id, entry_id)


def set_cost_visibility(
    db: Session, admin: User, ticket_id: int, visible: bool
) -> Ticket:
    with write_transaction(db):
        ticket = _visible_ticket(db, admin, ticket_id)
        ticket.cost_visible_to_customer = visible
        db.flush()
        record_audit(
            db, actor_id=admin.id, action="ticket_cost_visibility",
            entity_type="ticket", entity_id=ticket_id,
            after={"cost_visible_to_customer": visible},
        )
    return db.get(Ticket, ticket_id)


# ---------------------------------------------------------------------------
# Parts catalog
# ---------------------------------------------------------------------------

def part_to_dict(part: Part) -> dict:
    low = (
        part.stock_qty is not None
        and part.low_stock_threshold is not None
        and part.stock_qty <= part.low_stock_threshold
    )
    return {
        "id": part.id,
        "name": part.name,
        "default_price_halalas": part.default_price_halalas,
        "stock_qty": part.stock_qty,
        "low_stock_threshold": part.low_stock_threshold,
        "low_stock": low,
        "is_active": part.is_active,
        "created_at": _aware(part.created_at),
        "updated_at": _aware(part.updated_at),
    }


def list_parts(db: Session, include_inactive: bool = False) -> list[dict]:
    query = db.query(Part)
    if not include_inactive:
        query = query.filter(Part.is_active.is_(True))
    return [part_to_dict(p) for p in query.order_by(Part.name).all()]


def _validate_part_data(data: dict) -> dict:
    cleaned = dict(data)
    if cleaned.get("name") is not None:
        cleaned["name"] = str(cleaned["name"]).strip()
        if not cleaned["name"]:
            raise ServiceError(422, "اسم القطعة مطلوب")
    for field in ("default_price_halalas", "stock_qty",
                  "low_stock_threshold"):
        if cleaned.get(field) is not None:
            value = int(cleaned[field])
            if value < 0:
                raise ServiceError(422, "القيم الرقمية لا تكون سالبة")
            cleaned[field] = value
    return cleaned


def create_part(db: Session, admin: User, data: dict) -> dict:
    with write_transaction(db):
        part = Part(**_validate_part_data(data))
        db.add(part)
        db.flush()
        record_audit(
            db, actor_id=admin.id, action="part_created",
            entity_type="part", entity_id=part.id,
            after={"name": part.name, "stock_qty": part.stock_qty},
        )
        part_id = part.id
    return part_to_dict(db.get(Part, part_id))


def update_part(
    db: Session, admin: User, part_id: int, data: dict
) -> dict:
    with write_transaction(db):
        part = db.get(Part, part_id)
        if part is None:
            raise ServiceError(404, "قطعة الغيار غير موجودة")
        before = {"name": part.name, "stock_qty": part.stock_qty,
                  "default_price_halalas": part.default_price_halalas}
        for field, value in _validate_part_data(data).items():
            setattr(part, field, value)
        db.flush()
        record_audit(
            db, actor_id=admin.id, action="part_updated",
            entity_type="part", entity_id=part.id, before=before,
            after={"name": part.name, "stock_qty": part.stock_qty,
                   "default_price_halalas": part.default_price_halalas},
        )
    return part_to_dict(db.get(Part, part_id))


def delete_part(db: Session, admin: User, part_id: int) -> None:
    """Soft delete: deactivate so historical entries keep their part."""
    with write_transaction(db):
        part = db.get(Part, part_id)
        if part is None:
            raise ServiceError(404, "قطعة الغيار غير موجودة")
        part.is_active = False
        db.flush()
        record_audit(
            db, actor_id=admin.id, action="part_deactivated",
            entity_type="part", entity_id=part.id,
        )


# ---------------------------------------------------------------------------
# Cost report
# ---------------------------------------------------------------------------

def cost_report(
    db: Session,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> dict:
    query = (
        db.query(TicketCostEntry)
        .options(
            joinedload(TicketCostEntry.ticket).joinedload(Ticket.technician)
        )
    )
    if date_from is not None:
        query = query.filter(TicketCostEntry.created_at >= date_from)
    if date_to is not None:
        query = query.filter(TicketCostEntry.created_at <= date_to)
    entries = query.all()

    def group(key_fn):
        buckets: dict[str, dict] = defaultdict(
            lambda: {"key": "", "total_halalas": 0,
                     "approved_halalas": 0, "count": 0}
        )
        for entry in entries:
            key = key_fn(entry) or "—"
            bucket = buckets[key]
            bucket["key"] = key
            bucket["total_halalas"] += entry.total_halalas
            if entry.status == CostStatus.APPROVED:
                bucket["approved_halalas"] += entry.total_halalas
            bucket["count"] += 1
        return sorted(
            buckets.values(), key=lambda b: -b["total_halalas"]
        )

    return {
        "currency": settings.CURRENCY,
        "total_approved_halalas": sum(
            e.total_halalas for e in entries
            if e.status == CostStatus.APPROVED
        ),
        "total_draft_halalas": sum(
            e.total_halalas for e in entries
            if e.status == CostStatus.DRAFT
        ),
        "by_building": group(lambda e: e.ticket.building_number),
        "by_type": group(lambda e: e.ticket.maintenance_type),
        "by_technician": group(
            lambda e: e.ticket.technician.full_name
            if e.ticket.technician else "غير مسند"
        ),
    }


def cost_report_csv(report: dict) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["تقرير التكاليف", report["currency"]])
    writer.writerow(
        ["إجمالي المعتمد (هللة)", report["total_approved_halalas"]]
    )
    writer.writerow(["إجمالي المسودة (هللة)", report["total_draft_halalas"]])
    for title, rows in (
        ("حسب المبنى", report["by_building"]),
        ("حسب النوع", report["by_type"]),
        ("حسب الفني", report["by_technician"]),
    ):
        writer.writerow([])
        writer.writerow([title, "الإجمالي (هللة)", "المعتمد (هللة)", "العدد"])
        for row in rows:
            writer.writerow(
                [row["key"], row["total_halalas"],
                 row["approved_halalas"], row["count"]]
            )
    return ("﻿" + buffer.getvalue()).encode("utf-8")
