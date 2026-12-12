"""JSON of the timer actions. The `type` field says which variant it is:

- `timer.every` (repeats): `minutes`, `day`, `week` or `month`.
- `timer.once` (one-off): `at` (a date) or `in` (minutes after the creation).

    {"type": "day", "time": "08:00", "timezone": "Europe/Paris"}
"""

import datetime as dt
from typing import Annotated, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import AwareDatetime, BaseModel, Field, RootModel, field_validator


class EveryNMinutes(BaseModel):
    """`{"type": "minutes"}`: every `minutes` minutes."""

    type: Literal["minutes"]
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
    """`{"type": "day"}`: every day at `time`."""

    type: Literal["day"]


class EveryWeekAt(TimeOfDay):
    """`{"type": "week"}`: every week, on `weekday`, at `time`."""

    type: Literal["week"]
    weekday: Literal[
        "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"
    ]


class EveryMonthAt(TimeOfDay):
    """`{"type": "month"}`: every month, on day `day`, at `time`.

    In a month that is too short (day 31 in April), it runs on the last day.
    """

    type: Literal["month"]
    day: int = Field(ge=1, le=31)


class OnceAt(BaseModel):
    """`{"type": "at"}`: one time, at the exact moment `at` (with its UTC offset)."""

    type: Literal["at"]
    at: AwareDatetime


class OnceIn(BaseModel):
    """`{"type": "in"}`: one time, `minutes` minutes after the hook was created."""

    type: Literal["in"]
    minutes: int = Field(ge=1)


class EveryJson(
    RootModel[
        Annotated[
            EveryNMinutes | EveryDayAt | EveryWeekAt | EveryMonthAt,
            Field(discriminator="type"),
        ]
    ]
):
    """Parameters of `timer.every`."""


class OnceJson(RootModel[Annotated[OnceAt | OnceIn, Field(discriminator="type")]]):
    """Parameters of `timer.once`."""
