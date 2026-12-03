"""Western tropical astrology: Placidus houses, major aspects with stated orbs, and transits of
Jupiter, Saturn and the outer planets to natal points.

Imports only cosmic.core; never another astrology module.
"""
from __future__ import annotations

from typing import Any

from ...core import ephemeris, rules as rulelib, transits
from ...core.context import Context
from ...core.signals import Signal
from ...core.timeutil import jd_to_date
from ...core.zodiac import SIGNS, WESTERN_SIGN_LORDS, deg_in_sign, norm, sign_of

SYSTEM = "western"
RULES = rulelib.load(rulelib.rules_path(__file__))
BODIES = ("Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto")
ASPECTS = {0: ("conjunction", 8.0), 60: ("sextile", 5.0), 90: ("square", 7.0),
           120: ("trine", 7.0), 180: ("opposition", 8.0)}
LUMINARY_BONUS = 2.0
ASPECT_NAMES = {v[0]: k for k, v in ASPECTS.items()}


def _house_of(lon: float, cusps: list[float]) -> int:
    for i in range(12):
        a, b = cusps[i], cusps[(i + 1) % 12]
        if (lon - a) % 360 < (b - a) % 360:
            return i + 1
    return 12


def build_chart(ctx: Context) -> dict[str, Any]:
    b = ctx.birth
    pos = ephemeris.compute(b.time.jd_ut, b.lat, b.lon, sidereal=None,
                            house_system=ctx.settings.western_houses, node=ctx.settings.western_node)
    points = {name: pos.bodies[name].lon for name in BODIES}
    points["North Node"] = pos.bodies["Rahu"].lon
    points["ASC"] = pos.asc
    points["MC"] = pos.mc
    planets = {}
    for name, lon in points.items():
        planets[name] = {"lon": round(lon, 6), "sign": SIGNS[sign_of(lon)],
                         "deg": round(deg_in_sign(lon), 4),
                         "house": _house_of(lon, pos.cusps) if name not in ("ASC", "MC") else None,
                         "retrograde": pos.bodies[name].retrograde if name in pos.bodies else False}
    aspects = []
    names = list(points)
    for i, a in enumerate(names):
        for bname in names[i + 1:]:
            if {a, bname} <= {"ASC", "MC"}:
                continue
            d = abs(norm(points[a] - points[bname]))
            d = min(d, 360 - d)
            for angle, (aname, orb) in ASPECTS.items():
                allowed = orb + (LUMINARY_BONUS if {a, bname} & {"Sun", "Moon"} else 0.0)
                if abs(d - angle) <= allowed:
                    aspects.append({"a": a, "b": bname, "aspect": aname,
                                    "orb": round(abs(d - angle), 3), "allowed_orb": allowed})
    cusps = [{"house": h, "lon": round(c, 6), "sign": SIGNS[sign_of(c)], "deg": round(deg_in_sign(c), 4),
              "ruler": WESTERN_SIGN_LORDS[sign_of(c)]} for h, c in enumerate(pos.cusps, start=1)]
    chart = {"zodiac": "tropical", "houses_system": ctx.settings.western_houses,
             "ephemeris": pos.ephemeris, "points": planets, "cusps": cusps, "aspects": aspects,
             "orbs": {v[0]: v[1] for v in ASPECTS.values()}, "luminary_orb_bonus": LUMINARY_BONUS}
    return {"chart": chart, "_points": points, "_cusps": pos.cusps}


def _resolve_point(name: str, data: dict) -> tuple[str, float]:
    if name.startswith("ruler_of_"):
        h = int(name.split("_")[-1])
        ruler = WESTERN_SIGN_LORDS[sign_of(data["_cusps"][h - 1])]
        return f"{ruler} (ruler of house {h})", data["_points"][ruler]
    return name, data["_points"][name]


def p_transit_aspect(when: dict, ctx: Context, data: dict):
    planet = when["planet"]
    orb = float(when.get("orb", 1.0))
    step = 1.0 if planet in ("Jupiter", "Saturn") else 3.0
    for target in when["to"]:
        label, tlon = _resolve_point(target, data)
        for aname in when["aspects"]:
            angle = ASPECT_NAMES[aname]
            for a, b, exact in transits.aspect_windows(planet, tlon, angle, orb, ctx.reading_jd,
                                                       ctx.horizon_end_jd, step=step):
                win = ctx.clip(a, b)
                if win:
                    yield win[0], win[1], (f"transit {planet} {aname} natal {label}, orb {orb}°, "
                                           f"nearest exact {jd_to_date(exact).isoformat()}")


def p_transit_house(when: dict, ctx: Context, data: dict):
    planet = when["planet"]
    want = set(when["houses"])
    cusps = data["_cusps"]
    jd, step = ctx.reading_jd, 2.0
    cur = _house_of(ephemeris.body_lon(jd, planet)[0], cusps)
    seg = jd
    spans = []
    while jd < ctx.horizon_end_jd:
        nxt = min(jd + step, ctx.horizon_end_jd)
        h = _house_of(ephemeris.body_lon(nxt, planet)[0], cusps)
        if h != cur:
            spans.append((cur, seg, nxt))
            cur, seg = h, nxt
        jd = nxt
    spans.append((cur, seg, ctx.horizon_end_jd))
    for h, a, b in spans:
        if h in want and b - a >= 20:
            win = ctx.clip(a, b)
            if win:
                yield win[0], win[1], f"transit {planet} through natal house {h}"


PREDICATES = {"transit_aspect": p_transit_aspect, "transit_house": p_transit_house}


def run(ctx: Context) -> dict:
    data = build_chart(ctx)
    signals = []
    for rule in RULES.rules:
        for start, end, facts in PREDICATES[rule.when["type"]](rule.when, ctx, data):
            signals.append(Signal(SYSTEM, rule.domain, rule.direction, rule.strength, start, end,
                                  rule.id, f"Western: {facts} → {rule.text}", rule.source))
    return {"system": SYSTEM, "rules_version": RULES.version, "domains": list(RULES.domains),
            "chart": data["chart"], "signals": signals}
