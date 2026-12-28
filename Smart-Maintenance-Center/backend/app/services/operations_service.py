"""Buildings/units board + performance & repair-time reports (Phase 3).

Definitions (also in README/UI):
- Response time: ticket creation (or reopen) to ``responded_at``
  (technician acceptance, or admin assigning a waiting/critical ticket).
- Repair time (total): creation to completion; repair time (work):
  ``started_at`` to completion. Reopened tickets count from their
  latest reopen for response, and total repair uses the final
  completion minus original creation (documented, not hidden).
- SLA breach: completed after ``resolution_due_at``, or still open
  past it at report time.
- Acceptance rate: accepted assignments / (accepted + rejected).
All aggregation is in Python over the filtered rows: demo-scale data,
no heavy dependency, identical results on SQLite/Postgres.
"""

import csv
import io
from collections import defaultdict
from datetime import datetime, timezone

from sqlalchemy.orm import Session, joinedload

from app.models.ticket import Ticket, TicketSeverity, TicketStatus
from app.models.ticket_assignment import AssignmentStatus, TicketAssignment
from app.models.ticket_rating import TicketRating
from app.models.user import User, UserRole
from app.services import sla_service
from app.services.assignment_service import OPEN_TICKET_STATUSES

OPEN_STATUSES = {TicketStatus.NEW, *OPEN_TICKET_STATUSES}


def _aware(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _hours(start: datetime | None, end: datetime | None) -> float | None:
    start, end = _aware(start), _aware(end)
    if start is None or end is None or end < start:
        return None
    return round((end - start).total_seconds() / 3600, 2)


def _avg(values: list[float]) -> float | None:
    return round(sum(values) / len(values), 2) if values else None


def _rate(numerator: int, denominator: int) -> float | None:
    if not denominator:
        return None
    return round(100 * numerator / denominator, 1)


# ---------------------------------------------------------------------------
# Buildings / units board
# ---------------------------------------------------------------------------

def buildings_board(db: Session, search: str | None = None) -> list[dict]:
    tickets = (
        db.query(Ticket)
        .options(joinedload(Ticket.customer))
        .order_by(Ticket.id.desc())
        .all()
    )
    customers = (
        db.query(User)
        .filter(User.role == UserRole.CUSTOMER)
        .all()
    )
    now = datetime.now(timezone.utc)

    units: dict[tuple[str, str], dict] = {}

    def unit_for(building: str, apartment: str) -> dict:
        key = (building or "—", apartment or "—")
        if key not in units:
            units[key] = {
                "building_number": key[0],
                "apartment_number": key[1],
                "customers": [],
                "open_tickets": 0,
                "critical_open": 0,
                "overdue": 0,
                "completed_tickets": 0,
                "total_tickets": 0,
                "latest_ticket": None,
            }
        return units[key]

    for customer in customers:
        if customer.building_number or customer.apartment_number:
            unit = unit_for(
                customer.building_number or "", customer.apartment_number or ""
            )
            unit["customers"].append(
                {"id": customer.id, "full_name": customer.full_name,
                 "username": customer.username,
                 "is_active": customer.is_active}
            )

    for ticket in tickets:
        unit = unit_for(ticket.building_number, ticket.apartment_number)
        unit["total_tickets"] += 1
        if ticket.status in OPEN_STATUSES:
            unit["open_tickets"] += 1
            if ticket.severity == TicketSeverity.CRITICAL:
                unit["critical_open"] += 1
            if sla_service.sla_state(ticket, now)["is_overdue"]:
                unit["overdue"] += 1
        if ticket.status == TicketStatus.COMPLETED:
            unit["completed_tickets"] += 1
        if unit["latest_ticket"] is None:
            unit["latest_ticket"] = {
                "id": ticket.id,
                "title": ticket.title,
                "status": ticket.status.value,
                "severity": ticket.severity.value,
                "maintenance_type": ticket.maintenance_type,
                "created_at": _aware(ticket.created_at),
            }

    buildings: dict[str, dict] = {}
    for unit in units.values():
        building = buildings.setdefault(
            unit["building_number"],
            {
                "building_number": unit["building_number"],
                "units": [],
                "open_tickets": 0,
                "critical_open": 0,
                "overdue": 0,
                "completed_tickets": 0,
                "total_tickets": 0,
            },
        )
        building["units"].append(unit)
        for field in ("open_tickets", "critical_open", "overdue",
                      "completed_tickets", "total_tickets"):
            building[field] += unit[field]

    result = sorted(
        buildings.values(),
        key=lambda b: (-b["critical_open"], -b["overdue"],
                       -b["open_tickets"], b["building_number"]),
    )
    for building in result:
        building["units"].sort(
            key=lambda u: (-u["critical_open"], -u["overdue"],
                           -u["open_tickets"], u["apartment_number"])
        )
    if search:
        needle = search.strip()
        result = [
            b for b in result
            if needle in b["building_number"]
            or any(
                needle in u["apartment_number"]
                or any(needle in c["full_name"] for c in u["customers"])
                for u in b["units"]
            )
        ]
    return result


# ---------------------------------------------------------------------------
# Performance reports
# ---------------------------------------------------------------------------

def performance_report(
    db: Session,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> dict:
    now = datetime.now(timezone.utc)
    query = db.query(Ticket).options(
        joinedload(Ticket.technician), joinedload(Ticket.customer)
    )
    if date_from is not None:
        query = query.filter(Ticket.created_at >= date_from)
    if date_to is not None:
        query = query.filter(Ticket.created_at <= date_to)
    tickets = query.all()
    ticket_ids = {t.id for t in tickets}

    assignments = (
        db.query(TicketAssignment)
        .filter(TicketAssignment.ticket_id.in_(ticket_ids))
        .all()
        if ticket_ids else []
    )
    ratings = (
        db.query(TicketRating)
        .filter(TicketRating.ticket_id.in_(ticket_ids))
        .all()
        if ticket_ids else []
    )
    technicians = (
        db.query(User)
        .filter(User.role == UserRole.TECHNICIAN)
        .order_by(User.id.asc())
        .all()
    )

    def response_hours(ticket: Ticket) -> float | None:
        base = ticket.reopened_at or ticket.created_at
        return _hours(base, ticket.responded_at)

    def sla_breached(ticket: Ticket) -> bool:
        due = _aware(ticket.resolution_due_at)
        if due is None or ticket.status == TicketStatus.CANCELLED:
            return False
        end = _aware(ticket.completed_at) or now
        return end > due

    # Per technician -------------------------------------------------------
    by_tech_assign: dict[int, list[TicketAssignment]] = defaultdict(list)
    for assignment in assignments:
        by_tech_assign[assignment.technician_id].append(assignment)
    by_tech_tickets: dict[int, list[Ticket]] = defaultdict(list)
    for ticket in tickets:
        if ticket.technician_id is not None:
            by_tech_tickets[ticket.technician_id].append(ticket)
    by_tech_ratings: dict[int, list[int]] = defaultdict(list)
    for rating in ratings:
        if rating.technician_id is not None:
            by_tech_ratings[rating.technician_id].append(rating.stars)

    technician_rows = []
    for tech in technicians:
        tech_assignments = by_tech_assign.get(tech.id, [])
        tech_tickets = by_tech_tickets.get(tech.id, [])
        accepted = sum(
            1 for a in tech_assignments
            if a.status in (AssignmentStatus.ACCEPTED,
                            AssignmentStatus.COMPLETED)
        )
        rejected = sum(
            1 for a in tech_assignments
            if a.status == AssignmentStatus.REJECTED
        )
        withdrawn = sum(
            1 for a in tech_assignments
            if a.status == AssignmentStatus.WITHDRAWN
        )
        completed = [
            t for t in tech_tickets
            if t.status == TicketStatus.COMPLETED
        ]
        breached = sum(1 for t in tech_tickets if sla_breached(t))
        stars = by_tech_ratings.get(tech.id, [])
        technician_rows.append({
            "technician_id": tech.id,
            "full_name": tech.full_name,
            "username": tech.username,
            "is_active": tech.is_active,
            "assigned": len(tech_assignments),
            "accepted": accepted,
            "rejected": rejected,
            "withdrawn": withdrawn,
            "completed": len(completed),
            "open_now": sum(
                1 for t in tech_tickets if t.status in OPEN_TICKET_STATUSES
            ),
            "acceptance_rate": _rate(accepted, accepted + rejected),
            "avg_response_hours": _avg([
                h for h in (response_hours(t) for t in tech_tickets)
                if h is not None
            ]),
            "avg_repair_hours": _avg([
                h for h in (
                    _hours(t.created_at, t.completed_at) for t in completed
                ) if h is not None
            ]),
            "avg_work_hours": _avg([
                h for h in (
                    _hours(t.started_at, t.completed_at) for t in completed
                ) if h is not None
            ]),
            "sla_breaches": breached,
            "sla_breach_rate": _rate(breached, len(tech_tickets)),
            "rating_count": len(stars),
            "rating_average": _avg([float(s) for s in stars]),
        })

    # Per type / building --------------------------------------------------
    def group_rows(key_of) -> list[dict]:
        groups: dict[str, list[Ticket]] = defaultdict(list)
        for ticket in tickets:
            groups[key_of(ticket)].append(ticket)
        rows = []
        for name, group in groups.items():
            completed = [
                t for t in group if t.status == TicketStatus.COMPLETED
            ]
            overdue = sum(
                1 for t in group
                if t.status in OPEN_STATUSES
                and sla_service.sla_state(t, now)["is_overdue"]
            )
            rows.append({
                "name": name,
                "total": len(group),
                "open": sum(1 for t in group if t.status in OPEN_STATUSES),
                "completed": len(completed),
                "cancelled": sum(
                    1 for t in group
                    if t.status == TicketStatus.CANCELLED
                ),
                "critical": sum(
                    1 for t in group
                    if t.severity == TicketSeverity.CRITICAL
                ),
                "overdue": overdue,
                "overdue_rate": _rate(overdue, len(group)),
                "avg_repair_hours": _avg([
                    h for h in (
                        _hours(t.created_at, t.completed_at)
                        for t in completed
                    ) if h is not None
                ]),
                "avg_response_hours": _avg([
                    h for h in (response_hours(t) for t in group)
                    if h is not None
                ]),
            })
        return sorted(rows, key=lambda r: -r["total"])

    completed_all = [
        t for t in tickets if t.status == TicketStatus.COMPLETED
    ]
    breached_all = sum(1 for t in tickets if sla_breached(t))
    all_stars = [float(r.stars) for r in ratings]
    return {
        "date_from": _aware(date_from),
        "date_to": _aware(date_to),
        "kpis": {
            "total_tickets": len(tickets),
            "open_tickets": sum(
                1 for t in tickets if t.status in OPEN_STATUSES
            ),
            "completed_tickets": len(completed_all),
            "cancelled_tickets": sum(
                1 for t in tickets if t.status == TicketStatus.CANCELLED
            ),
            "critical_tickets": sum(
                1 for t in tickets
                if t.severity == TicketSeverity.CRITICAL
            ),
            "waiting_assignment": sum(
                1 for t in tickets if t.status == TicketStatus.NEW
            ),
            "reopened_tickets": sum(
                1 for t in tickets if (t.reopen_count or 0) > 0
            ),
            "avg_response_hours": _avg([
                h for h in (response_hours(t) for t in tickets)
                if h is not None
            ]),
            "avg_repair_hours": _avg([
                h for h in (
                    _hours(t.created_at, t.completed_at)
                    for t in completed_all
                ) if h is not None
            ]),
            "sla_breaches": breached_all,
            "sla_breach_rate": _rate(breached_all, len(tickets)),
            "rating_count": len(all_stars),
            "rating_average": _avg(all_stars),
        },
        "technicians": technician_rows,
        "by_type": group_rows(lambda t: t.maintenance_type),
        "by_building": group_rows(lambda t: t.building_number or "—"),
    }


def report_to_csv(report: dict) -> bytes:
    """Excel-compatible CSV (UTF-8 BOM), honestly labelled like Phase 1."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["تقرير أداء مركز الصيانة"])
    writer.writerow(["من", report["date_from"] or "البداية",
                     "إلى", report["date_to"] or "الآن"])
    writer.writerow([])
    writer.writerow(["مؤشرات عامة"])
    for key, value in report["kpis"].items():
        writer.writerow([key, "" if value is None else value])
    writer.writerow([])
    writer.writerow([
        "الفني", "اسم المستخدم", "مسند", "مقبول", "مرفوض", "معتذر",
        "مكتمل", "مفتوح الآن", "نسبة القبول %", "متوسط الاستجابة (ساعة)",
        "متوسط الإصلاح (ساعة)", "متوسط العمل (ساعة)", "تجاوزات SLA",
        "نسبة تجاوز SLA %", "عدد التقييمات", "متوسط التقييم",
    ])
    for row in report["technicians"]:
        writer.writerow([
            row["full_name"], row["username"], row["assigned"],
            row["accepted"], row["rejected"], row["withdrawn"],
            row["completed"], row["open_now"],
            row["acceptance_rate"] if row["acceptance_rate"] is not None else "",
            row["avg_response_hours"] if row["avg_response_hours"] is not None else "",
            row["avg_repair_hours"] if row["avg_repair_hours"] is not None else "",
            row["avg_work_hours"] if row["avg_work_hours"] is not None else "",
            row["sla_breaches"],
            row["sla_breach_rate"] if row["sla_breach_rate"] is not None else "",
            row["rating_count"],
            row["rating_average"] if row["rating_average"] is not None else "",
        ])
    for title, rows in (("حسب نوع الصيانة", report["by_type"]),
                        ("حسب المبنى", report["by_building"])):
        writer.writerow([])
        writer.writerow([title, "الإجمالي", "مفتوح", "مكتمل", "ملغى",
                         "حرج", "متأخر", "نسبة التأخر %",
                         "متوسط الإصلاح (ساعة)", "متوسط الاستجابة (ساعة)"])
        for row in rows:
            writer.writerow([
                row["name"], row["total"], row["open"], row["completed"],
                row["cancelled"], row["critical"], row["overdue"],
                row["overdue_rate"] if row["overdue_rate"] is not None else "",
                row["avg_repair_hours"] if row["avg_repair_hours"] is not None else "",
                row["avg_response_hours"] if row["avg_response_hours"] is not None else "",
            ])
    return ("\ufeff" + buffer.getvalue()).encode("utf-8")
