"""Local birth time -> UT conversion using the IANA time zone database.

Ambiguous (clock set back) and non-existent (clock set forward) local times are
refused rather than guessed, so a reading is never silently built on a wrong UT.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError, available_timezones

import swisseph as swe


class BirthTimeError(ValueError):
    """Raised for an unknown zone or a local time that does not map to one instant."""


@dataclass(frozen=True)
class ResolvedTime:
    utc: datetime
    utc_offset_minutes: int
    zone: str
    zone_abbrev: str

    @property
    def jd_ut(self) -> float:
        return datetime_to_jd(self.utc)


_ZONES: frozenset[str] | None = None


def known_zones() -> frozenset[str]:
    global _ZONES
    if _ZONES is None:
        _ZONES = frozenset(available_timezones())
    return _ZONES


def resolve_local_time(d: date, t: time, zone: str) -> ResolvedTime:
    if zone not in known_zones():
        raise BirthTimeError(f"Unknown time zone '{zone}'.")
    try:
        tz = ZoneInfo(zone)
    except ZoneInfoNotFoundError as exc:  # pragma: no cover - guarded above
        raise BirthTimeError(f"Unknown time zone '{zone}'.") from exc

    naive = datetime.combine(d, t)
    a = naive.replace(tzinfo=tz, fold=0)
    b = naive.replace(tzinfo=tz, fold=1)
    if a.utcoffset() != b.utcoffset():
        # Either the wall time happened twice (fall back) or never (spring forward).
        round_trip = a.astimezone(timezone.utc).astimezone(tz).replace(tzinfo=None)
        if round_trip != naive:
            raise BirthTimeError(
                f"{naive:%Y-%m-%d %H:%M} did not exist in {zone}: clocks were moved forward "
                "at that moment. Please check the birth time."
            )
        raise BirthTimeError(
            f"{naive:%Y-%m-%d %H:%M} happened twice in {zone} because clocks were moved back. "
            "Please give the time in UTC or pick the zone offset explicitly."
        )
    utc = a.astimezone(timezone.utc)
    off = a.utcoffset() or timedelta(0)
    return ResolvedTime(utc=utc, utc_offset_minutes=int(off.total_seconds() // 60),
                        zone=zone, zone_abbrev=a.tzname() or "")


def datetime_to_jd(dt: datetime) -> float:
    dt = dt.astimezone(timezone.utc)
    hours = dt.hour + dt.minute / 60 + (dt.second + dt.microsecond / 1e6) / 3600
    return swe.julday(dt.year, dt.month, dt.day, hours, swe.GREG_CAL)


def jd_to_datetime(jd: float) -> datetime:
    y, m, d, h = swe.revjul(jd, swe.GREG_CAL)
    base = datetime(y, m, d, tzinfo=timezone.utc)
    return base + timedelta(hours=h)


def jd_to_date(jd: float) -> date:
    return jd_to_datetime(jd).date()
