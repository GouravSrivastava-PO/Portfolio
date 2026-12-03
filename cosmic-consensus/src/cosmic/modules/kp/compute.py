"""Krishnamurti Paddhati: KP ayanamsa, Placidus cusps, star/sub/sub-sub lords,
four-level significators, ruling planets and Vimshottari timing.

Imports only cosmic.core; never another astrology module.
"""
from __future__ import annotations

from typing import Any

from ...core import ephemeris, rules as rulelib
from ...core.context import Context
from ...core.dasha import active, vimshottari
from ...core.signals import Signal
from ...core.timeutil import jd_to_date
from ...core.zodiac import SIGN_LORDS, SIGNS, deg_in_sign, kp_boundary_distance, kp_lords, sign_of

SYSTEM = "kp"
RULES = rulelib.load(rulelib.rules_path(__file__))
GRAHAS = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu")
WEEKDAY_LORDS = ["Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Sun"]  # Mon..Sun
BORDERLINE_DEG = 1 / 60  # 1 arcminute


def house_of(lon: float, cusps: list[float]) -> int:
    for i in range(12):
        a, b = cusps[i], cusps[(i + 1) % 12]
        span = (b - a) % 360
        if (lon - a) % 360 < span:
            return i + 1
    return 12


def significators(planets: dict, cusps: list[float]) -> dict[str, dict[str, list[int]]]:
    occ = {g: planets[g]["house"] for g in GRAHAS}
    owned: dict[str, set[int]] = {g: set() for g in GRAHAS}
    for h, c in enumerate(cusps, start=1):
        owned[SIGN_LORDS[sign_of(c)]].add(h)
    # Nodes act as agents of their sign lord (dispositor); documented simplification.
    for node in ("Rahu", "Ketu"):
        owned[node] = set(owned[SIGN_LORDS[planets[node]["sign"]]])
    out = {}
    for g in GRAHAS:
        star = planets[g]["star_lord"]
        out[g] = {
            "A_star_lord_occupies": [occ[star]],
            "B_occupies": [occ[g]],
            "C_star_lord_owns": sorted(owned[star]),
            "D_owns": sorted(owned[g]),
        }
    return out


def all_houses(sig: dict[str, list[int]]) -> set[int]:
    return {h for v in sig.values() for h in v}


def build_chart(ctx: Context) -> dict[str, Any]:
    b = ctx.birth
    pos = ephemeris.compute(b.time.jd_ut, b.lat, b.lon, sidereal="krishnamurti",
                            house_system="placidus", node=ctx.settings.kp_node)
    cusps = pos.cusps
    planets = {}
    for g in GRAHAS:
        lon = pos.bodies[g].lon
        sl, st, sub, ss = kp_lords(lon)
        planets[g] = {"lon": round(lon, 6), "sign": sign_of(lon), "sign_name": SIGNS[sign_of(lon)],
                      "deg": round(deg_in_sign(lon), 4), "house": house_of(lon, cusps),
                      "sign_lord": sl, "star_lord": st, "sub_lord": sub, "sub_sub_lord": ss,
                      "retrograde": pos.bodies[g].retrograde,
                      "borderline": kp_boundary_distance(lon) < BORDERLINE_DEG}
    cusp_rows = []
    for h, c in enumerate(cusps, start=1):
        sl, st, sub, ss = kp_lords(c)
        cusp_rows.append({"house": h, "lon": round(c, 6), "sign": SIGNS[sign_of(c)],
                          "deg": round(deg_in_sign(c), 4), "sign_lord": sl, "star_lord": st,
                          "sub_lord": sub, "sub_sub_lord": ss,
                          "borderline": kp_boundary_distance(c) < BORDERLINE_DEG})
    sigs = significators(planets, cusps)
    periods = vimshottari(pos.bodies["Moon"].lon, b.time.jd_ut, until_jd=ctx.horizon_end_jd + 1)
    chart = {
        "ayanamsa": {"name": "krishnamurti", "value": round(pos.ayanamsa or 0, 6)},
        "ephemeris": pos.ephemeris,
        "planets": planets, "cusps": cusp_rows, "significators": sigs,
        "ruling_planets": ruling_planets(ctx),
        "dasha": {"mahadasha": _p(active(periods, ctx.reading_jd, 1)),
                  "bhukti": _p(active(periods, ctx.reading_jd, 2))},
    }
    return {"chart": chart, "_periods": periods, "_sigs": sigs, "_cusps": cusp_rows}


def _p(p):
    return None if p is None else {"lord": p.lord, "parent": p.parent,
                                   "start": jd_to_date(p.start_jd).isoformat(),
                                   "end": jd_to_date(p.end_jd).isoformat()}


def ruling_planets(ctx: Context) -> dict[str, str]:
    """Ruling planets at the moment the reading is generated, for the birth place."""
    b = ctx.birth
    pos = ephemeris.compute(ctx.reading_jd, b.lat, b.lon, sidereal="krishnamurti",
                            house_system="placidus", node=ctx.settings.kp_node)
    m = kp_lords(pos.bodies["Moon"].lon)
    a = kp_lords(pos.asc)
    return {"day_lord": WEEKDAY_LORDS[ephemeris.day_of_week(ctx.reading_jd)],
            "moon_sign_lord": m[0], "moon_star_lord": m[1], "moon_sub_lord": m[2],
            "lagna_sign_lord": a[0], "lagna_star_lord": a[1], "lagna_sub_lord": a[2]}


# ---------------------------------------------------------------- rule predicates

def p_dasha_signifies(when: dict, ctx: Context, data: dict):
    favour = set(when["houses"])
    against = set(when.get("against", []))
    mode = when.get("mode", "favourable")
    min_hits = int(when.get("min_hits", 2))
    cusp = int(when["cusp"])
    csl = data["_cusps"][cusp - 1]["sub_lord"]
    csl_houses = all_houses(data["_sigs"][csl])
    promise = bool(csl_houses & favour)
    if mode == "favourable" and not promise:
        return
    for p in data["_periods"]:
        if p.level != 2:
            continue
        win = ctx.clip(p.start_jd, p.end_jd)
        if not win:
            continue
        h = all_houses(data["_sigs"][p.lord])
        good, bad = h & favour, h & against
        if mode == "favourable" and len(good) >= min_hits and len(good) > len(bad):
            yield win[0], win[1], (f"cusp {cusp} sub-lord {csl} signifies {_fmt(csl_houses & favour)}; "
                                   f"{p.parent}-{p.lord} bhukti, {p.lord} signifies {_fmt(good)}")
        elif mode == "adverse" and len(bad) >= min_hits and len(bad) > len(good):
            yield win[0], win[1], (f"{p.parent}-{p.lord} bhukti, {p.lord} signifies {_fmt(bad)} "
                                   f"(cusp {cusp} sub-lord {csl})")


def p_dasha_change(when: dict, ctx: Context, data: dict):
    level = 2 if when.get("level") == "bhukti" else 1
    pad = float(when.get("pad_days", 45))
    for p in data["_periods"]:
        if p.level == level and ctx.reading_jd < p.start_jd < ctx.horizon_end_jd:
            win = ctx.clip(p.start_jd - pad, p.start_jd + pad)
            if win:
                yield win[0], win[1], (f"{'Dasha' if level == 1 else 'Bhukti'} of {p.lord} begins "
                                       f"{jd_to_date(p.start_jd).isoformat()}")


def _fmt(hs: set[int]) -> str:
    return "-".join(str(h) for h in sorted(hs))


PREDICATES = {"dasha_signifies": p_dasha_signifies, "dasha_change": p_dasha_change}


def run(ctx: Context) -> dict:
    data = build_chart(ctx)
    signals = []
    for rule in RULES.rules:
        for start, end, facts in PREDICATES[rule.when["type"]](rule.when, ctx, data):
            signals.append(Signal(SYSTEM, rule.domain, rule.direction, rule.strength, start, end,
                                  rule.id, f"KP: {facts} → {rule.text}", rule.source))
    return {"system": SYSTEM, "rules_version": RULES.version, "domains": list(RULES.domains),
            "chart": data["chart"], "signals": signals}
