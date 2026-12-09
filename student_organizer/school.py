"""Graduation dates and which year of high school a student is in.

A graduation date is stored as text in one of three precisions:
    'YYYY'        (just the class year)
    'YYYY-MM'     (month and year)
    'YYYY-MM-DD'  (exact date)

School years are treated as running July 1 - June 30, so in November 2026 the
current school year ends in 2027 and the Class of 2027 are seniors.
"""

from __future__ import annotations

import calendar
from datetime import date, datetime

YEAR_NAMES = {9: "Freshman", 10: "Sophomore", 11: "Junior", 12: "Senior"}

_FULL_FORMATS = ("%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y", "%B %d, %Y", "%b %d, %Y",
                 "%B %d %Y", "%b %d %Y")
_MONTH_FORMATS = ("%Y-%m", "%m/%Y", "%B %Y", "%b %Y", "%m-%Y")


def parse_grad_date(text: str) -> str:
    """Normalize user input. Returns '' for blank; raises ValueError if unreadable."""
    text = " ".join((text or "").replace("Class of", "").split()).strip()
    if not text:
        return ""
    if text.isdigit() and len(text) == 4:
        return text
    if text.startswith("'") and text[1:].isdigit() and len(text) == 3:  # '28
        return f"20{text[1:]}"
    for fmt in _FULL_FORMATS:
        try:
            return datetime.strptime(text, fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass
    for fmt in _MONTH_FORMATS:
        try:
            return datetime.strptime(text, fmt).strftime("%Y-%m")
        except ValueError:
            pass
    raise ValueError(f"Couldn't read the graduation date '{text}'.\n"
                     "Try 2028, June 2028, 6/2028 or 6/10/2028.")


def _grad_year(grad: str) -> int:
    return int(grad[:4])


def _grad_end(grad: str) -> date:
    """Last day the student counts as not-yet-graduated."""
    y = _grad_year(grad)
    if len(grad) == 4:
        return date(y, 6, 30)
    m = int(grad[5:7])
    if len(grad) == 7:
        return date(y, m, calendar.monthrange(y, m)[1])
    return date(y, m, int(grad[8:10]))


def school_year_end(today: date | None = None) -> int:
    today = today or date.today()
    return today.year if today.month < 7 else today.year + 1


def grade_level(grad: str, today: date | None = None) -> int | None:
    """12 = senior, 11 = junior ...; 13 means already graduated. None if unknown."""
    if not grad:
        return None
    today = today or date.today()
    if today > _grad_end(grad):
        return 13
    level = 12 - (_grad_year(grad) - school_year_end(today))
    return min(level, 12)


def _ordinal(n: int) -> str:
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def year_label(grad: str, today: date | None = None, short: bool = False) -> str:
    """'Junior (11th grade)', 'Graduated', '8th grade' ... ('' when no date)."""
    level = grade_level(grad, today)
    if level is None:
        return ""
    if level >= 13:
        return "Graduated"
    if level in YEAR_NAMES:
        return YEAR_NAMES[level] if short else f"{YEAR_NAMES[level]} ({_ordinal(level)} grade)"
    if level >= 1:
        return f"{_ordinal(level)} grade"
    return "Pre-K" if short else "Not yet in school"


def format_grad(grad: str) -> str:
    """Human-readable graduation date, e.g. 'June 2028' or 'Jun 10, 2028'."""
    if not grad:
        return ""
    if len(grad) == 4:
        return f"Class of {grad}"
    if len(grad) == 7:
        return datetime.strptime(grad, "%Y-%m").strftime("%B %Y")
    return datetime.strptime(grad, "%Y-%m-%d").strftime("%b %d, %Y").replace(" 0", " ")


def describe(grad: str, today: date | None = None) -> str:
    """Live hint for the form, e.g. 'Junior (11th grade) · graduates June 2028'."""
    try:
        norm = parse_grad_date(grad)
    except ValueError:
        return "Not a date I can read yet"
    if not norm:
        return ""
    when = format_grad(norm)
    when = when if when.startswith("Class") else f"graduates {when}"
    return f"{year_label(norm, today)} · {when}"


def grad_from_grade(grade_text: str, today: date | None = None):
    """Convert an old 'grade' value ('11') to a graduation year string, else None."""
    try:
        g = int(str(grade_text).strip())
    except ValueError:
        return None
    if not 1 <= g <= 12:
        return None
    return str(school_year_end(today) + (12 - g))
