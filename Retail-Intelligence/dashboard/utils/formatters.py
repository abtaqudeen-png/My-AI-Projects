from datetime import date, datetime
from typing import Any


def format_number(value: Any, decimals: int = 0) -> str:
    """Format a numeric value with thousands separators."""
    if value is None:
        return "—"

    try:
        number = float(value)
        return f"{number:,.{decimals}f}"
    except (TypeError, ValueError):
        return "—"


def format_currency(
    value: Any,
    currency: str = "USD",
    decimals: int = 0,
) -> str:
    """Format a monetary value without assuming a specific data source."""
    if value is None:
        return "—"

    formatted = format_number(value, decimals)
    if formatted == "—":
        return formatted

    return f"{formatted} {currency}"


def format_percentage(value: Any, decimals: int = 1) -> str:
    """Format a percentage value."""
    if value is None:
        return "—"

    try:
        return f"{float(value):.{decimals}f}%"
    except (TypeError, ValueError):
        return "—"


def format_date(value: Any, language: str = "en") -> str:
    """Format a date using a consistent language-aware representation."""
    if value is None:
        return "—"

    try:
        if isinstance(value, str):
            parsed = datetime.fromisoformat(value).date()
        elif isinstance(value, datetime):
            parsed = value.date()
        elif isinstance(value, date):
            parsed = value
        else:
            return "—"

        if language == "ar":
            return parsed.strftime("%Y/%m/%d")

        return parsed.strftime("%d %b %Y")
    except (TypeError, ValueError):
        return "—"
