"""Timer actions: compute when each one must fire next.

The scheduler (`app/core/scheduler.py`) does the waiting. Like every action,
the timer gives two functions to `ACTIONS` (`app/modules/connectors/registry.py`):

- `check_timer`: the hook is only run when it is due, so it always triggers.
- `next_every` / `next_once`: when the hook must run next (UTC).

The JSON of each action is in `schemas.py`. Recurring actions always have a
next run. One-off actions return `None` once they are over: the caller must
then stop scheduling the hook.
"""

import calendar
import datetime as dt
from typing import Any
from zoneinfo import ZoneInfo

from .schemas import (
    EveryDayAt,
    EveryJson,
    EveryMonthAt,
    EveryNMinutes,
    EveryWeekAt,
    OnceAt,
    OnceIn,
    OnceJson,
)

WEEKDAYS = (
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
)


def _local_to_utc(day: dt.date, time: dt.time, tz: ZoneInfo) -> dt.datetime:
    """A wall-clock time, in UTC.

    A time skipped by a clock change (spring forward) gives the shifted time.
    One that happens twice (fall back) gives the first one, so it runs once.
    """
    return dt.datetime.combine(day, time, tzinfo=tz).astimezone(dt.UTC)


def next_every_n_minutes(params: EveryNMinutes, after: dt.datetime) -> dt.datetime:
    return after + dt.timedelta(minutes=params.minutes)


def next_every_day_at(params: EveryDayAt, after: dt.datetime) -> dt.datetime:
    """First occurrence of `params.time` strictly after `after`."""
    tz = ZoneInfo(params.timezone)
    day = after.astimezone(tz).date()
    for _ in range(4):
        candidate = _local_to_utc(day, params.time, tz)
        if candidate > after:
            return candidate
        day += dt.timedelta(days=1)
    raise RuntimeError("no next run found")  # pragma: no cover


def next_every_week_at(params: EveryWeekAt, after: dt.datetime) -> dt.datetime:
    tz = ZoneInfo(params.timezone)
    weekday = WEEKDAYS.index(params.weekday)
    day = after.astimezone(tz).date()
    for _ in range(9):
        if day.weekday() == weekday:
            candidate = _local_to_utc(day, params.time, tz)
            if candidate > after:
                return candidate
        day += dt.timedelta(days=1)
    raise RuntimeError("no next run found")  # pragma: no cover


def next_every_month_at(params: EveryMonthAt, after: dt.datetime) -> dt.datetime:
    tz = ZoneInfo(params.timezone)
    local = after.astimezone(tz).date()
    year, month = local.year, local.month
    for _ in range(14):
        last_day = calendar.monthrange(year, month)[1]
        day = dt.date(year, month, min(params.day, last_day))
        candidate = _local_to_utc(day, params.time, tz)
        if candidate > after:
            return candidate
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    raise RuntimeError("no next run found")  # pragma: no cover


async def check_timer(
    params: EveryJson | OnceJson, user_id: int, state: dict[str, Any]
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Check of `timer.every` and `timer.once`: always one event, state unchanged.

    `fired_at` is in UTC. `date`, `hour`, `minute` and `weekday` are in the
    action's `timezone` when it has one (day, week, month), otherwise in UTC.
    """
    now = dt.datetime.now(dt.UTC)
    timezone = getattr(params.root, "timezone", None)
    local = now.astimezone(ZoneInfo(timezone)) if timezone else now
    event = {
        "fired_at": now.isoformat(),
        "date": local.date().isoformat(),
        "hour": local.hour,
        "minute": local.minute,
        "weekday": WEEKDAYS[local.weekday()],
    }
    return [event], state


def next_every(
    params: EveryJson, after: dt.datetime, created_at: dt.datetime | None
) -> dt.datetime:
    """`timer.every`: always has a next run."""
    match params.root:
        case EveryNMinutes() as every:
            return next_every_n_minutes(every, after)
        case EveryDayAt() as every:
            return next_every_day_at(every, after)
        case EveryWeekAt() as every:
            return next_every_week_at(every, after)
        case EveryMonthAt() as every:
            return next_every_month_at(every, after)


def next_once(
    params: OnceJson, after: dt.datetime, created_at: dt.datetime | None
) -> dt.datetime | None:
    """`timer.once`: the run, or `None` once it is over."""
    match params.root:
        case OnceAt(at=at):
            run = at.astimezone(dt.UTC)
        case OnceIn(minutes=minutes):
            if created_at is None or created_at.tzinfo is None:
                raise ValueError("`created_at` (timezone-aware) is required")
            run = created_at.astimezone(dt.UTC) + dt.timedelta(minutes=minutes)
    return run if run > after else None
