"""Searches over time for sign ingresses and aspect windows (daily step, then refined)."""
from __future__ import annotations

from typing import Callable

from . import ephemeris
from .zodiac import norm, sign_of


def sign_windows(body: str, start_jd: float, end_jd: float, *, sidereal: str | None,
                 step: float = 1.0) -> list[tuple[int, float, float]]:
    """[(sign, from_jd, to_jd)] for each stay of `body` in a sign within [start, end]."""
    out: list[tuple[int, float, float]] = []
    jd = start_jd
    cur = sign_of(ephemeris.body_lon(jd, body, sidereal=sidereal)[0])
    seg_start = start_jd
    while jd < end_jd:
        nxt = min(jd + step, end_jd)
        s = sign_of(ephemeris.body_lon(nxt, body, sidereal=sidereal)[0])
        if s != cur:
            t = _bisect(lambda j: sign_of(ephemeris.body_lon(j, body, sidereal=sidereal)[0]) != cur, jd, nxt)
            out.append((cur, seg_start, t))
            cur, seg_start = s, t
        jd = nxt
    out.append((cur, seg_start, end_jd))
    return out


def aspect_windows(body: str, target_lon: float, angle: float, orb: float, start_jd: float,
                   end_jd: float, *, sidereal: str | None = None, step: float = 1.0,
                   merge_gap_days: float = 60.0) -> list[tuple[float, float, float]]:
    """Windows when |sep(body, target) - angle| <= orb. Returns [(from_jd, to_jd, exact_jd)].

    Retrograde passes closer than merge_gap_days are merged into one window.
    """
    def within(j: float) -> bool:
        lon = ephemeris.body_lon(j, body, sidereal=sidereal)[0]
        return _sep_from_angle(lon, target_lon, angle) <= orb

    raw: list[list[float]] = []
    jd = start_jd
    inside = within(jd)
    seg = start_jd if inside else None
    best = (1e9, start_jd)
    while jd < end_jd:
        nxt = min(jd + step, end_jd)
        now = within(nxt)
        lon = ephemeris.body_lon(nxt, body, sidereal=sidereal)[0]
        d = _sep_from_angle(lon, target_lon, angle)
        if now and d < best[0]:
            best = (d, nxt)
        if now and not inside:
            seg = _bisect(within, jd, nxt)
            best = (d, nxt)
        elif inside and not now:
            end = _bisect(lambda j: not within(j), jd, nxt)
            raw.append([seg, end, best[1]])
            best = (1e9, nxt)
        inside = now
        jd = nxt
    if inside and seg is not None:
        raw.append([seg, end_jd, best[1]])
    merged: list[list[float]] = []
    for w in raw:
        if merged and w[0] - merged[-1][1] <= merge_gap_days:
            merged[-1][1] = w[1]
        else:
            merged.append(list(w))
    return [(a, b, c) for a, b, c in merged]


def _sep_from_angle(a: float, b: float, angle: float) -> float:
    d = abs(norm(a - b))
    d = min(d, 360.0 - d)
    return abs(d - angle)


def _bisect(pred: Callable[[float], bool], lo: float, hi: float, tol: float = 1 / 1440) -> float:
    """First jd in (lo, hi] where pred becomes true (pred(lo) false, pred(hi) true)."""
    while hi - lo > tol:
        mid = (lo + hi) / 2
        if pred(mid):
            hi = mid
        else:
            lo = mid
    return hi
