from datetime import date, time

import pytest

from cosmic.core.timeutil import BirthTimeError, resolve_local_time


def test_ist():
    r = resolve_local_time(date(1990, 8, 15), time(6, 30), "Asia/Kolkata")
    assert r.utc_offset_minutes == 330
    assert r.utc.hour == 1 and r.utc.minute == 0


def test_india_war_time_offset():
    # Asia/Kolkata used UTC+06:30 during 1942-1945.
    r = resolve_local_time(date(1943, 6, 1), time(12, 0), "Asia/Kolkata")
    assert r.utc_offset_minutes == 390


def test_dst_gap_refused():
    with pytest.raises(BirthTimeError, match="did not exist"):
        resolve_local_time(date(2021, 3, 14), time(2, 30), "America/New_York")


def test_dst_overlap_refused():
    with pytest.raises(BirthTimeError, match="happened twice"):
        resolve_local_time(date(2021, 11, 7), time(1, 30), "America/New_York")


def test_unknown_zone():
    with pytest.raises(BirthTimeError):
        resolve_local_time(date(2000, 1, 1), time(0, 0), "Mars/Olympus")


def test_summer_time_applied():
    r = resolve_local_time(date(2000, 7, 1), time(12, 0), "Europe/London")
    assert r.utc_offset_minutes == 60
