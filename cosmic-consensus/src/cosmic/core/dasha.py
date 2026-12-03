"""Vimshottari dasha periods from the Moon's sidereal longitude."""
from __future__ import annotations

from dataclasses import dataclass

from .zodiac import DASHA_ORDER, DASHA_TOTAL, DASHA_YEARS, NAK_SPAN, YEAR_DAYS, norm


@dataclass(frozen=True)
class Period:
    lord: str
    start_jd: float
    end_jd: float
    level: int            # 1 = mahadasha, 2 = antardasha
    parent: str | None = None


def vimshottari(moon_lon: float, birth_jd: float, *, until_jd: float) -> list[Period]:
    """Mahadashas and antardashas from birth until `until_jd` (both levels in one list)."""
    x = norm(moon_lon)
    nak = int(x // NAK_SPAN) % 27
    first = DASHA_ORDER[nak % 9]
    elapsed_frac = (x - nak * NAK_SPAN) / NAK_SPAN
    first_years = DASHA_YEARS[first]
    md_start = birth_jd - elapsed_frac * first_years * YEAR_DAYS

    periods: list[Period] = []
    i = DASHA_ORDER.index(first)
    start = md_start
    while start < until_jd:
        lord = DASHA_ORDER[i % 9]
        length = DASHA_YEARS[lord] * YEAR_DAYS
        end = start + length
        periods.append(Period(lord, start, end, 1))
        j = DASHA_ORDER.index(lord)
        ad_start = start
        for k in range(9):
            sub = DASHA_ORDER[(j + k) % 9]
            ad_len = length * DASHA_YEARS[sub] / DASHA_TOTAL
            periods.append(Period(sub, ad_start, ad_start + ad_len, 2, parent=lord))
            ad_start += ad_len
        start = end
        i += 1
    return periods


def active(periods: list[Period], jd: float, level: int) -> Period | None:
    for p in periods:
        if p.level == level and p.start_jd <= jd < p.end_jd:
            return p
    return None
