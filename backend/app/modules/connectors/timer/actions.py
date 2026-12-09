"""Timer actions: compute when each one must fire next.

The scheduler (`app/scheduler.py`) does the waiting. This module only answers
"given these parameters, when is the next run?". Everything is in UTC.

Recurring actions always have a next run. One-off actions return `None` once
they are over: the caller must then stop scheduling the hook.
"""

import calendar
import datetime as dt
from typing import Any, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import AwareDatetime, BaseModel, Field, field_validator

WEEKDAYS = (
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
)


class EveryNMinutes(BaseModel):
    """`timer.every_n_minutes`: every `minutes` minutes."""

    minutes: int = Field(ge=1)


class TimeOfDay(BaseModel):
    """`time` is "HH:MM" in `timezone` (an IANA name such as "Europe/Paris")."""

    time: dt.time
    timezone: str

    @field_validator("timezone")
    @classmethod
    def check_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError, ValueError:
            raise ValueError(f"unknown timezone: {value}") from None
        return value


class EveryDayAt(TimeOfDay):
    """`timer.every_day_at`: every day at `time`."""


class EveryWeekAt(TimeOfDay):
    """`timer.every_week_at`: every week, on `weekday`, at `time`."""

    weekday: Literal[
        "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"
    ]


class EveryMonthAt(TimeOfDay):
    """`timer.every_month_at`: every month, on day `day`, at `time`.

    In a month that is too short (day 31 in April), it runs on the last day.
    """

    day: int = Field(ge=1, le=31)


class OnceAt(BaseModel):
    """`timer.once_at`: one time, at the exact moment `at` (with its UTC offset)."""

    at: AwareDatetime


class OnceIn(BaseModel):
    """`timer.once_in`: one time, `minutes` minutes after the hook was created."""

    minutes: int = Field(ge=1)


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


def next_run_at(
    action: str,
    params: dict[str, Any],
    after: dt.datetime,
    created_at: dt.datetime | None = None,
) -> dt.datetime | None:
    """Next run (UTC) of a timer action, or `None` if it will never run again.

    - `action`: the catalogue id, for example `timer.every_day_at`.
    - `after`: the moment from which to look (usually now, or the last run).
    - `created_at`: when the hook was created. Only `timer.once_in` needs it.

    Raises `ValueError` if the action is unknown, if `params` are invalid
    (`pydantic.ValidationError` is a `ValueError`) or if a datetime is naive.
    """
    if after.tzinfo is None:
        raise ValueError("`after` must be timezone-aware")
    after = after.astimezone(dt.UTC)

    match action:
        case "timer.every_n_minutes":
            return next_every_n_minutes(EveryNMinutes.model_validate(params), after)
        case "timer.every_day_at":
            return next_every_day_at(EveryDayAt.model_validate(params), after)
        case "timer.every_week_at":
            return next_every_week_at(EveryWeekAt.model_validate(params), after)
        case "timer.every_month_at":
            return next_every_month_at(EveryMonthAt.model_validate(params), after)
        case "timer.once_at":
            at = OnceAt.model_validate(params).at.astimezone(dt.UTC)
            return at if at > after else None
        case "timer.once_in":
            once_in = OnceIn.model_validate(params)
            if created_at is None or created_at.tzinfo is None:
                raise ValueError("`created_at` (timezone-aware) is required")
            run = created_at.astimezone(dt.UTC) + dt.timedelta(minutes=once_in.minutes)
            return run if run > after else None
        case _:
            raise ValueError(f"unknown timer action: {action}")
