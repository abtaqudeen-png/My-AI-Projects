"""Technician profile helpers (Phase 3): specialties, zones, schedule.

Stored as JSON-encoded lists in Text columns on ``users`` so the same
schema works on SQLite (demo) and Postgres with no extra dependency.

Semantics (documented in README):
- empty specialties = generalist, eligible for every maintenance type;
- empty zones = covers every building; otherwise a zone matches when it
  equals the ticket building number or is a free-text area label the
  admin also used as the building value;
- empty work_days or missing hours = no schedule restriction;
- work_start/work_end are local wall-clock "HH:MM" in
  ``settings.SCHEDULE_TIMEZONE`` (default Asia/Riyadh); an end earlier
  than the start means an overnight shift;
- availability: available / busy (eligible, ranked after available) /
  on_leave (never auto-assigned).
"""

import json
import re
from datetime import datetime, time, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.core.config import settings
from app.models.user import TechnicianAvailability, User
from app.services.analysis_service import MAINTENANCE_TYPES
from app.services.errors import ServiceError

_TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")

AVAILABILITY_LABELS = {
    TechnicianAvailability.AVAILABLE: "متاح",
    TechnicianAvailability.BUSY: "مشغول",
    TechnicianAvailability.ON_LEAVE: "إجازة",
}

DAY_LABELS = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس",
              "الجمعة", "السبت", "الأحد"]


def _loads(value) -> list:
    if not value:
        return []
    if isinstance(value, list):
        return value
    try:
        parsed = json.loads(value)
    except (TypeError, ValueError):
        return []
    return parsed if isinstance(parsed, list) else []


def specialties_of(user: User) -> list[str]:
    return [str(item) for item in _loads(user.specialties)]


def zones_of(user: User) -> list[str]:
    return [str(item) for item in _loads(user.zones)]


def work_days_of(user: User) -> list[int]:
    days = []
    for item in _loads(user.work_days):
        try:
            day = int(item)
        except (TypeError, ValueError):
            continue
        if 0 <= day <= 6 and day not in days:
            days.append(day)
    return sorted(days)


def availability_of(user: User) -> TechnicianAvailability:
    value = user.availability
    if isinstance(value, TechnicianAvailability):
        return value
    try:
        return TechnicianAvailability(str(value))
    except ValueError:
        return TechnicianAvailability.AVAILABLE


def profile_dict(user: User) -> dict:
    return {
        "specialties": specialties_of(user),
        "zones": zones_of(user),
        "work_days": work_days_of(user),
        "work_start": user.work_start,
        "work_end": user.work_end,
        "availability": availability_of(user).value,
        "max_open_tickets": user.max_open_tickets,
    }


def validate_profile(
    *,
    specialties: list[str] | None,
    zones: list[str] | None,
    work_days: list[int] | None,
    work_start: str | None,
    work_end: str | None,
    max_open_tickets: int | None,
) -> dict:
    """Validate + normalize an admin-supplied profile; 422 on bad input."""
    clean_specialties: list[str] = []
    for item in specialties or []:
        name = str(item).strip()
        if name not in MAINTENANCE_TYPES:
            raise ServiceError(
                422, f"تخصص غير معتمد: {name}. التخصصات من التصنيفات الثمانية فقط"
            )
        if name not in clean_specialties:
            clean_specialties.append(name)

    clean_zones: list[str] = []
    for item in zones or []:
        zone = str(item).strip()
        if not zone:
            continue
        if len(zone) > 80:
            raise ServiceError(422, "اسم المنطقة/المبنى طويل جدًا (80 حرفًا كحد أقصى)")
        if zone not in clean_zones:
            clean_zones.append(zone)
    if len(clean_zones) > 50:
        raise ServiceError(422, "عدد المناطق كبير جدًا (50 كحد أقصى)")

    clean_days: list[int] = []
    for item in work_days or []:
        try:
            day = int(item)
        except (TypeError, ValueError):
            raise ServiceError(422, "أيام العمل يجب أن تكون أرقامًا من 0 إلى 6")
        if not 0 <= day <= 6:
            raise ServiceError(422, "أيام العمل يجب أن تكون أرقامًا من 0 إلى 6")
        if day not in clean_days:
            clean_days.append(day)

    for label, value in (("بداية الدوام", work_start), ("نهاية الدوام", work_end)):
        if value is not None and not _TIME_RE.match(value.strip()):
            raise ServiceError(422, f"{label} يجب أن تكون بصيغة HH:MM")
    if (work_start is None) != (work_end is None):
        raise ServiceError(422, "حدد بداية الدوام ونهايته معًا أو اتركهما فارغتين")
    if work_start is not None and work_start.strip() == work_end.strip():
        raise ServiceError(422, "بداية الدوام ونهايته لا يمكن أن تتطابقا")

    if max_open_tickets is not None and not 1 <= max_open_tickets <= 200:
        raise ServiceError(422, "الحد الأقصى للبلاغات المفتوحة بين 1 و200")

    return {
        "specialties": json.dumps(clean_specialties, ensure_ascii=False),
        "zones": json.dumps(clean_zones, ensure_ascii=False),
        "work_days": json.dumps(sorted(clean_days)),
        "work_start": work_start.strip() if work_start else None,
        "work_end": work_end.strip() if work_end else None,
        "max_open_tickets": max_open_tickets,
    }


def schedule_timezone() -> ZoneInfo:
    try:
        return ZoneInfo(settings.SCHEDULE_TIMEZONE)
    except (ZoneInfoNotFoundError, ValueError):
        return ZoneInfo("Asia/Riyadh")


def _parse_time(value: str) -> time:
    hour, minute = value.split(":")
    return time(int(hour), int(minute))


def within_schedule(user: User, moment: datetime | None = None) -> bool:
    """True when no schedule restriction, or ``moment`` (UTC) falls in
    the technician's local work days/hours. Overnight shifts supported:
    the shift that started yesterday still counts after midnight."""
    days = work_days_of(user)
    if not days and not (user.work_start and user.work_end):
        return True
    moment = moment or datetime.now(timezone.utc)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    local = moment.astimezone(schedule_timezone())
    weekday = local.weekday()  # Mon=0 .. Sun=6
    if not (user.work_start and user.work_end):
        return weekday in days
    start = _parse_time(user.work_start)
    end = _parse_time(user.work_end)
    now_t = local.time()
    if start < end:
        return (not days or weekday in days) and start <= now_t < end
    # Overnight: evening part belongs to today's shift, after-midnight
    # part belongs to yesterday's shift.
    if now_t >= start:
        return not days or weekday in days
    if now_t < end:
        yesterday = (weekday - 1) % 7
        return not days or yesterday in days
    return False


def specialty_matches(user: User, maintenance_type: str) -> bool:
    specialties = specialties_of(user)
    return not specialties or maintenance_type in specialties


def is_specialist(user: User, maintenance_type: str) -> bool:
    return maintenance_type in specialties_of(user)


def zone_matches(user: User, building_number: str) -> bool:
    zones = zones_of(user)
    if not zones:
        return True
    building = (building_number or "").strip()
    return any(zone.strip() == building for zone in zones)
