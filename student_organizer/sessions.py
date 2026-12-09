"""What a logged session's state is: upcoming, waiting for its AI summary, or done.
No window code; the Sessions tab and the Write update window show these words."""

from __future__ import annotations

from datetime import datetime, timedelta

from .times import DATETIME_FMT

# AI summaries arrive about two hours after a session ends (the owner, 2026-12-09).
SUMMARY_DELAY = timedelta(hours=2)
# A session logged without a length is taken to be this long when working out its end.
DEFAULT_LENGTH_MIN = 60

UPCOMING = "Upcoming"
NO_SUMMARY = "Needs AI summary"


def _when(meeting_at: str | None) -> datetime | None:
    try:
        return datetime.strptime(meeting_at or "", DATETIME_FMT)
    except ValueError:
        return None


def ends_at(session) -> datetime | None:
    start = _when(session["meeting_at"])
    if start is None:
        return None
    minutes = session["duration_min"] or DEFAULT_LENGTH_MIN
    return start + timedelta(minutes=minutes)


def status(session, now: datetime | None = None) -> str:
    """UPCOMING if it hasn't started; NO_SUMMARY if it ended over SUMMARY_DELAY ago and
    has no AI summary; otherwise ''. ``session`` needs meeting_at (in the computer's
    current zone, as the database gives it), duration_min and ai_summary."""
    now = now or datetime.now()
    start, end = _when(session["meeting_at"]), ends_at(session)
    if start is None:
        return ""
    if start > now:
        return UPCOMING
    if not (session["ai_summary"] or "").strip() and now >= end + SUMMARY_DELAY:
        return NO_SUMMARY
    return ""


def since(sessions, last_update_at: str | None, now: datetime | None = None) -> set[int]:
    """Ids of sessions that took place after the last update was written (all past
    sessions if there was none). Upcoming sessions are never included."""
    now = now or datetime.now()
    after = _when(last_update_at)
    return {s["id"] for s in sessions
            if (start := _when(s["meeting_at"])) is not None and start <= now
            and (after is None or start > after)}
