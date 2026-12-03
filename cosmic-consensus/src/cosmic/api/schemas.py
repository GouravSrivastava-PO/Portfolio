"""Input validation for every API body."""
from __future__ import annotations

import re
from datetime import date, time
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from ..core.timeutil import known_zones

NAME_RE = re.compile(r"^[^\W\d_]+(?:[ '\-.][^\W\d_]+)*$", re.UNICODE)


def _check_zone(v: str) -> str:
    if v not in known_zones():
        raise ValueError("unknown IANA time zone")
    return v


class ProfileIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    birth_date: date
    birth_time: time
    time_accuracy: Literal["exact", "approx_15m", "approx_1h", "unknown"] = "exact"
    place: str = Field(min_length=1, max_length=120)
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    zone: str = Field(min_length=1, max_length=64)
    full_name: str | None = Field(default=None, max_length=100)
    confirmed_offset_minutes: int = Field(ge=-14 * 60, le=14 * 60)

    @field_validator("birth_date")
    @classmethod
    def _range(cls, v: date) -> date:
        if not date(1800, 1, 1) <= v <= date(2399, 12, 31):
            raise ValueError("birth date must be between 1800 and 2399")
        if v > date.today():
            raise ValueError("birth date is in the future")
        return v

    @field_validator("zone")
    @classmethod
    def _zone(cls, v: str) -> str:
        return _check_zone(v)

    @field_validator("full_name")
    @classmethod
    def _name(cls, v: str | None) -> str | None:
        if v in (None, ""):
            return None
        if not NAME_RE.match(v):
            raise ValueError("name may contain letters, spaces, hyphens, apostrophes and dots only")
        return v

    @field_validator("place")
    @classmethod
    def _place(cls, v: str) -> str:
        if any(ord(c) < 32 for c in v):
            raise ValueError("place contains control characters")
        return v


class ResolveIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    birth_date: date
    birth_time: time
    zone: str

    @field_validator("zone")
    @classmethod
    def _zone(cls, v: str) -> str:
        return _check_zone(v)


class ReadingIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    consensus_mode: Literal["strict", "majority"] = "strict"
    horizon_months: int = Field(default=24, ge=3, le=36)
