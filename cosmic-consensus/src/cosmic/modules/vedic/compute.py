"""Vedic (Parashari) chart: sidereal, whole-sign houses, graha drishti, Vimshottari, yogas, D9/D10.

Imports only cosmic.core; never another astrology module.
"""
from __future__ import annotations

from typing import Any

from ...core import ephemeris, rules as rulelib, transits
from ...core.context import Context
from ...core.dasha import Period, active, vimshottari
from ...core.signals import Signal
from ...core.timeutil import jd_to_date
from ...core.zodiac import (NATURAL_BENEFICS, NATURAL_MALEFICS, RASHIS, SIGN_LORDS, SIGNS,
                            NAKSHATRAS, deg_in_sign, dignity, nakshatra_lord, nakshatra_of,
                            sign_of)

SYSTEM = "vedic"
RULES = rulelib.load(rulelib.rules_path(__file__))
KENDRAS = (1, 4, 7, 10)
SPECIAL_ASPECTS = {"Mars": (4, 7, 8), "Jupiter": (5, 7, 9), "Saturn": (3, 7, 10)}
MAHAPURUSHA = {"Mars": "Ruchaka", "Mercury": "Bhadra", "Jupiter": "Hamsa", "Venus": "Malavya",
               "Saturn": "Sasa"}


def navamsa_sign(lon: float) -> int:
    return int((lon % 360) * 9 // 30) % 12


def dasamsa_sign(lon: float) -> int:
    s = sign_of(lon)
    part = int(deg_in_sign(lon) // 3)
    start = s if s % 2 == 0 else (s + 8) % 12   # odd signs (Aries=0) from itself, even from 9th
    return (start + part) % 12


def build_chart(ctx: Context) -> dict[str, Any]:
    st = ctx.settings
    b = ctx.birth
    hsys = "whole_sign" if st.vedic_houses == "whole_sign" else "sripati"
    pos = ephemeris.compute(b.time.jd_ut, b.lat, b.lon, sidereal=st.vedic_ayanamsa,
                            house_system=hsys, node=st.vedic_node)
    lagna = sign_of(pos.asc)
    planets = {}
    for g in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"):
        body = pos.bodies[g]
        s = sign_of(body.lon)
        nak, pada = nakshatra_of(body.lon)
        planets[g] = {
            "lon": round(body.lon, 6), "sign": s, "sign_name": SIGNS[s], "rashi": RASHIS[s],
            "deg": round(deg_in_sign(body.lon), 4), "house": (s - lagna) % 12 + 1,
            "nakshatra": NAKSHATRAS[nak], "pada": pada, "retrograde": body.retrograde,
            "dignity": dignity(g, s), "d9": SIGNS[navamsa_sign(body.lon)],
            "d10": SIGNS[dasamsa_sign(body.lon)],
        }
    houses = {h: {"sign": (lagna + h - 1) % 12, "lord": SIGN_LORDS[(lagna + h - 1) % 12]}
              for h in range(1, 13)}
    aspects = []
    for g in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"):
        for n in SPECIAL_ASPECTS.get(g, (7,)):
            target_house = (planets[g]["house"] + n - 2) % 12 + 1
            aspects.append({"from": g, "aspect": n, "house": target_house,
                            "planets": [p for p, v in planets.items() if v["house"] == target_house]})
    moon_nak, moon_pada = nakshatra_of(pos.bodies["Moon"].lon)
    periods = vimshottari(pos.bodies["Moon"].lon, b.time.jd_ut, until_jd=ctx.horizon_end_jd + 1)
    md = active(periods, ctx.reading_jd, 1)
    ad = active(periods, ctx.reading_jd, 2)
    chart = {
        "ayanamsa": {"name": st.vedic_ayanamsa, "value": round(pos.ayanamsa or 0, 6)},
        "ephemeris": pos.ephemeris,
        "lagna": {"sign": SIGNS[lagna], "rashi": RASHIS[lagna], "deg": round(deg_in_sign(pos.asc), 4),
                  "lon": round(pos.asc, 6), "nakshatra": NAKSHATRAS[nakshatra_of(pos.asc)[0]],
                  "d9": SIGNS[navamsa_sign(pos.asc)], "d10": SIGNS[dasamsa_sign(pos.asc)]},
        "rashi": RASHIS[planets["Moon"]["sign"]],
        "nakshatra": {"name": NAKSHATRAS[moon_nak], "pada": moon_pada, "lord": nakshatra_lord(moon_nak)},
        "planets": planets,
        "houses": {h: {"sign": SIGNS[v["sign"]], "lord": v["lord"]} for h, v in houses.items()},
        "drishti": aspects,
        "dasha": {
            "mahadasha": _pdict(md), "antardasha": _pdict(ad),
            "upcoming": [_pdict(p) for p in periods
                         if p.level == 2 and p.end_jd > ctx.reading_jd and p.start_jd < ctx.horizon_end_jd],
        },
    }
    chart["yogas"] = find_yogas(planets, lagna)
    return {"chart": chart, "_periods": periods, "_lagna": lagna, "_houses": houses,
            "_planets": planets}


def _pdict(p: Period | None) -> dict | None:
    if p is None:
        return None
    return {"lord": p.lord, "parent": p.parent, "start": jd_to_date(p.start_jd).isoformat(),
            "end": jd_to_date(p.end_jd).isoformat()}


def find_yogas(planets: dict, lagna: int) -> list[dict]:
    """The documented yoga set (docs/calculation-settings.md)."""
    out = []
    moon_s = planets["Moon"]["sign"]
    jup_from_moon = (planets["Jupiter"]["sign"] - moon_s) % 12 + 1
    if jup_from_moon in KENDRAS:
        out.append({"name": "Gajakesari", "planets": ["Jupiter", "Moon"],
                    "facts": f"Jupiter in house {jup_from_moon} from the Moon"})
    if planets["Sun"]["sign"] == planets["Mercury"]["sign"]:
        out.append({"name": "Budhaditya", "planets": ["Sun", "Mercury"],
                    "facts": f"Sun and Mercury together in {planets['Sun']['sign_name']}"})
    if planets["Moon"]["sign"] == planets["Mars"]["sign"]:
        out.append({"name": "Chandra-Mangala", "planets": ["Moon", "Mars"],
                    "facts": f"Moon and Mars together in {planets['Moon']['sign_name']}"})
    for g, name in MAHAPURUSHA.items():
        p = planets[g]
        if p["house"] in KENDRAS and p["dignity"] in ("own", "exalted"):
            out.append({"name": f"{name} (Pancha Mahapurusha)", "planets": [g],
                        "facts": f"{g} {p['dignity']} in {p['sign_name']}, house {p['house']}"})
    neighbours = {(moon_s + 1) % 12, (moon_s - 1) % 12}
    if not any(planets[g]["sign"] in neighbours for g in ("Mars", "Mercury", "Jupiter", "Venus", "Saturn")):
        out.append({"name": "Kemadruma", "planets": ["Moon"],
                    "facts": "No planet other than Sun and nodes in the 2nd or 12th from the Moon"})
    return out


# ---------------------------------------------------------------- rule predicates

def _lord_links(planet: str, houses: dict, planets: dict) -> set[int]:
    linked = {h for h, v in houses.items() if v["lord"] == planet}
    linked.add(planets[planet]["house"])
    return linked


def _nature_ok(planet: str, nature: str | None, planets: dict) -> bool:
    if not nature or nature == "any":
        return True
    if nature == "benefic":
        return planet in NATURAL_BENEFICS
    if nature == "malefic":
        return planet in NATURAL_MALEFICS
    if nature == "dignified":
        return planets[planet]["dignity"] in ("own", "exalted")
    if nature == "afflicted":
        return planets[planet]["dignity"] == "debilitated" or planet in NATURAL_MALEFICS
    raise ValueError(f"unknown nature {nature}")


def p_dasha_house_link(when: dict, ctx: Context, data: dict):
    level = 2 if when.get("level", "antardasha") == "antardasha" else 1
    want = set(when["houses"])
    for p in data["_periods"]:
        if p.level != level:
            continue
        win = ctx.clip(p.start_jd, p.end_jd)
        if not win:
            continue
        linked = _lord_links(p.lord, data["_houses"], data["_planets"])
        hit = sorted(linked & want)
        if hit and _nature_ok(p.lord, when.get("nature"), data["_planets"]):
            lvl = "Antardasha" if level == 2 else "Mahadasha"
            yield win[0], win[1], (f"{lvl} of {p.lord}" + (f" (in {p.parent} Mahadasha)" if p.parent else "")
                                   + f"; {p.lord} occupies/rules house {', '.join(map(str, hit))}")


def p_transit_from(when: dict, ctx: Context, data: dict):
    planet = when["planet"]
    ref = when.get("from", "moon")
    ref_sign = data["_planets"]["Moon"]["sign"] if ref == "moon" else data["_lagna"]
    want = set(when["houses"])
    for s, a, b in transits.sign_windows(planet, ctx.reading_jd, ctx.horizon_end_jd,
                                         sidereal=ctx.settings.vedic_ayanamsa, step=2.0):
        h = (s - ref_sign) % 12 + 1
        if h in want:
            win = ctx.clip(a, b)
            if win:
                yield win[0], win[1], (f"Transit {planet} in {SIGNS[s]}, house {h} from the "
                                       f"{'Moon' if ref == 'moon' else 'Lagna'}")


def p_sade_sati(when: dict, ctx: Context, data: dict):
    moon = data["_planets"]["Moon"]["sign"]
    phase_signs = {(moon - 1) % 12: "rising", moon: "peak", (moon + 1) % 12: "setting"}
    for s, a, b in transits.sign_windows("Saturn", ctx.reading_jd, ctx.horizon_end_jd,
                                         sidereal=ctx.settings.vedic_ayanamsa, step=2.0):
        if s in phase_signs:
            win = ctx.clip(a, b)
            if win:
                yield win[0], win[1], f"Sade Sati ({phase_signs[s]} phase): Saturn in {SIGNS[s]}"


def p_dasha_yoga(when: dict, ctx: Context, data: dict):
    yogas = [y for y in data["chart"]["yogas"] if y["name"] not in when.get("exclude", [])]
    for p in data["_periods"]:
        if p.level != 2:
            continue
        win = ctx.clip(p.start_jd, p.end_jd)
        if not win:
            continue
        for y in yogas:
            if p.lord in y["planets"] and (p.parent in y["planets"] or not when.get("require_both")):
                yield win[0], win[1], f"Antardasha of {p.lord} activates {y['name']} yoga ({y['facts']})"
                break


def p_dasha_change(when: dict, ctx: Context, data: dict):
    level = 2 if when.get("level") == "antardasha" else 1
    pad = float(when.get("pad_days", 45))
    for p in data["_periods"]:
        if p.level == level and ctx.reading_jd < p.start_jd < ctx.horizon_end_jd:
            win = ctx.clip(p.start_jd - pad, p.start_jd + pad)
            if win:
                yield win[0], win[1], (f"{'Mahadasha' if level == 1 else 'Antardasha'} changes to "
                                       f"{p.lord} on {jd_to_date(p.start_jd).isoformat()}")


PREDICATES = {
    "dasha_house_link": p_dasha_house_link,
    "transit_from": p_transit_from,
    "sade_sati": p_sade_sati,
    "dasha_yoga": p_dasha_yoga,
    "dasha_change": p_dasha_change,
}


def run(ctx: Context) -> dict:
    data = build_chart(ctx)
    signals = []
    for rule in RULES.rules:
        for start, end, facts in PREDICATES[rule.when["type"]](rule.when, ctx, data):
            signals.append(Signal(SYSTEM, rule.domain, rule.direction, rule.strength, start, end,
                                  rule.id, f"Vedic: {facts} → {rule.text}", rule.source))
    return {"system": SYSTEM, "rules_version": RULES.version, "domains": list(RULES.domains),
            "chart": data["chart"], "signals": signals}
