import asyncio
import datetime as dt

import pytest

from app.modules.connectors.registry import check_action, next_run_at
from app.modules.connectors.timer import actions

UTC = dt.UTC


def utc(*args: int) -> dt.datetime:
    return dt.datetime(*args, tzinfo=UTC)


def daily(time: str, timezone: str = "UTC") -> dict[str, str]:
    return {"type": "day", "time": time, "timezone": timezone}


def test_every_n_minutes_adds_the_delay() -> None:
    after = utc(2026, 12, 9, 10, 0)
    assert next_run_at("timer.every", {"type": "minutes", "minutes": 15}, after) == utc(
        2026, 12, 9, 10, 15
    )


@pytest.mark.parametrize("minutes", [0, -3])
def test_every_n_minutes_rejects_non_positive_values(minutes: int) -> None:
    with pytest.raises(ValueError):
        next_run_at(
            "timer.every", {"type": "minutes", "minutes": minutes}, utc(2026, 12, 9)
        )


def test_every_day_at_later_today() -> None:
    after = utc(2026, 12, 9, 7, 0)
    assert next_run_at("timer.every", daily("08:00"), after) == utc(2026, 12, 9, 8, 0)


def test_every_day_at_tomorrow_when_the_time_has_passed() -> None:
    after = utc(2026, 12, 9, 9, 0)
    assert next_run_at("timer.every", daily("08:00"), after) == utc(2026, 12, 10, 8, 0)


def test_every_day_at_is_strictly_after_so_it_never_fires_twice() -> None:
    after = utc(2026, 12, 9, 8, 0)
    assert next_run_at("timer.every", daily("08:00"), after) == utc(2026, 12, 10, 8, 0)


def test_every_day_at_uses_the_timezone() -> None:
    # 08:00 in Paris is 07:00 UTC in winter.
    after = utc(2026, 12, 9, 0, 0)
    assert next_run_at("timer.every", daily("08:00", "Europe/Paris"), after) == utc(
        2026, 12, 9, 7, 0
    )


def test_every_day_at_follows_the_clock_change() -> None:
    # 08:00 in Paris is 06:00 UTC in summer.
    after = utc(2026, 7, 1, 0, 0)
    assert next_run_at("timer.every", daily("08:00", "Europe/Paris"), after) == utc(
        2026, 7, 1, 6, 0
    )


def test_every_day_at_skipped_time_fires_at_the_shifted_time() -> None:
    # 2026-03-29: Paris goes from 02:00 to 03:00, so 02:30 does not exist.
    after = utc(2026, 3, 28, 12, 0)
    result = next_run_at("timer.every", daily("02:30", "Europe/Paris"), after)
    assert result == utc(2026, 3, 29, 1, 30)


def test_every_day_at_repeated_time_fires_once() -> None:
    # 2026-10-25: Paris goes from 03:00 to 02:00, so 02:30 happens twice.
    after = utc(2026, 10, 24, 12, 0)
    first = next_run_at("timer.every", daily("02:30", "Europe/Paris"), after)
    assert first == utc(2026, 10, 25, 0, 30)
    second = next_run_at("timer.every", daily("02:30", "Europe/Paris"), first)
    assert second == utc(2026, 10, 26, 1, 30)


def test_every_day_at_rejects_an_unknown_timezone() -> None:
    with pytest.raises(ValueError):
        next_run_at("timer.every", daily("08:00", "Mars/Olympus"), utc(2026, 1, 1))


def test_every_day_at_rejects_a_bad_time() -> None:
    with pytest.raises(ValueError):
        next_run_at("timer.every", daily("25:99"), utc(2026, 1, 1))


def test_unknown_action_is_rejected() -> None:
    with pytest.raises(ValueError):
        next_run_at("timer.every_year", {}, utc(2026, 1, 1))


@pytest.mark.parametrize(
    ("key", "params"),
    [
        ("timer.every", {"minutes": 5}),
        ("timer.every", {"type": "year"}),
        ("timer.once", {"type": "minutes", "minutes": 5}),
    ],
)
def test_missing_or_wrong_type_is_rejected(key: str, params: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        next_run_at(key, params, utc(2026, 1, 1))


def test_naive_datetime_is_rejected() -> None:
    with pytest.raises(ValueError):
        next_run_at(
            "timer.every", {"type": "minutes", "minutes": 1}, dt.datetime(2026, 1, 1)
        )


def weekly(weekday: str, time: str = "09:00", timezone: str = "UTC") -> dict[str, str]:
    return {"type": "week", "weekday": weekday, "time": time, "timezone": timezone}


def test_every_week_at_next_matching_day() -> None:
    # 2026-12-09 is a Wednesday.
    after = utc(2026, 12, 9, 10, 0)
    assert next_run_at("timer.every", weekly("friday"), after) == utc(
        2026, 12, 11, 9, 0
    )


def test_every_week_at_same_day_later() -> None:
    after = utc(2026, 12, 9, 8, 0)
    assert next_run_at("timer.every", weekly("wednesday"), after) == utc(
        2026, 12, 9, 9, 0
    )


def test_every_week_at_same_day_already_passed_waits_a_week() -> None:
    after = utc(2026, 12, 9, 9, 0)
    assert next_run_at("timer.every", weekly("wednesday"), after) == utc(
        2026, 12, 16, 9, 0
    )


def test_every_week_at_rejects_an_unknown_weekday() -> None:
    with pytest.raises(ValueError):
        next_run_at("timer.every", weekly("someday"), utc(2026, 1, 1))


def monthly(day: int, time: str = "09:00", timezone: str = "UTC") -> dict[str, object]:
    return {"type": "month", "day": day, "time": time, "timezone": timezone}


def test_every_month_at_this_month() -> None:
    after = utc(2026, 12, 9, 10, 0)
    assert next_run_at("timer.every", monthly(15), after) == utc(2026, 12, 15, 9, 0)


def test_every_month_at_next_month_when_the_day_has_passed() -> None:
    after = utc(2026, 12, 9, 10, 0)
    assert next_run_at("timer.every", monthly(5), after) == utc(2027, 1, 5, 9, 0)


def test_every_month_at_short_month_uses_the_last_day() -> None:
    after = utc(2026, 2, 1, 0, 0)
    assert next_run_at("timer.every", monthly(31), after) == utc(2026, 2, 28, 9, 0)
    after = utc(2028, 2, 1, 0, 0)  # leap year
    assert next_run_at("timer.every", monthly(31), after) == utc(2028, 2, 29, 9, 0)


@pytest.mark.parametrize("day", [0, 32])
def test_every_month_at_rejects_a_bad_day(day: int) -> None:
    with pytest.raises(ValueError):
        next_run_at("timer.every", monthly(day), utc(2026, 1, 1))


def test_once_at_returns_the_moment_then_none() -> None:
    params = {"type": "at", "at": "2026-12-24T18:00:00+01:00"}
    assert next_run_at("timer.once", params, utc(2026, 12, 9)) == utc(
        2026, 12, 24, 17, 0
    )
    assert next_run_at("timer.once", params, utc(2026, 12, 24, 17, 0)) is None
    assert next_run_at("timer.once", params, utc(2026, 12, 25)) is None


def test_once_at_rejects_a_date_without_offset() -> None:
    with pytest.raises(ValueError):
        next_run_at(
            "timer.once", {"type": "at", "at": "2026-12-24T18:00:00"}, utc(2026, 1, 1)
        )


def test_once_in_runs_once_after_the_creation() -> None:
    created = utc(2026, 12, 9, 10, 0)
    params = {"type": "in", "minutes": 10}
    run = next_run_at("timer.once", params, created, created_at=created)
    assert run == utc(2026, 12, 9, 10, 10)
    assert next_run_at("timer.once", params, run, created_at=created) is None


def test_once_in_needs_the_creation_date() -> None:
    with pytest.raises(ValueError):
        next_run_at("timer.once", {"type": "in", "minutes": 10}, utc(2026, 12, 9))


class _FixedNow(dt.datetime):
    """`now()` is always 2026-12-14 (a Monday) 23:37 UTC."""

    @classmethod
    def now(cls, tz: dt.tzinfo | None = None) -> _FixedNow:
        return cls(2026, 12, 14, 23, 37, tzinfo=dt.UTC)


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        (
            {"type": "minutes", "minutes": 5},
            {"date": "2026-12-14", "hour": 23, "minute": 37, "weekday": "monday"},
        ),
        (
            {"type": "day", "time": "08:00", "timezone": "Europe/Paris"},
            {"date": "2026-12-15", "hour": 0, "minute": 37, "weekday": "tuesday"},
        ),
    ],
)
def test_timer_event_gives_the_time_in_the_action_timezone(
    monkeypatch: pytest.MonkeyPatch,
    params: dict[str, object],
    expected: dict[str, object],
) -> None:
    monkeypatch.setattr(actions.dt, "datetime", _FixedNow)

    events, _ = asyncio.run(check_action("timer.every", params, user_id=1, state={}))

    assert events == [{"fired_at": "2026-12-14T23:37:00+00:00", **expected}]
