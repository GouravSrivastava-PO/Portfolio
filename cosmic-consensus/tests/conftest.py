from datetime import date, datetime, time, timezone

import pytest

from cosmic.core.context import Birth
from cosmic.core.timeutil import resolve_local_time

NOW = datetime(2026, 12, 3, tzinfo=timezone.utc)


@pytest.fixture(scope="session")
def birth():
    rt = resolve_local_time(date(1990, 8, 15), time(6, 30), "Asia/Kolkata")
    return Birth(rt, 28.6139, 77.2090, "New Delhi, India", "Asha Kumari Verma")


@pytest.fixture(scope="session")
def reading(birth):
    from cosmic.reading import generate
    return generate(birth, now=NOW)
