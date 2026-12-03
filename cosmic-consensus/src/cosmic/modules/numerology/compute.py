"""Pythagorean numerology. Rules documented in docs/numerology-rules.md.

Imports only cosmic.core; never another astrology module.
"""
from __future__ import annotations

import unicodedata
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from ...core import rules as rulelib
from ...core.context import Context
from ...core.signals import Signal
from ...core.timeutil import datetime_to_jd

SYSTEM = "numerology"
RULES = rulelib.load(rulelib.rules_path(__file__))
MASTER = {11, 22, 33}
LETTERS = {c: (i % 9) + 1 for i, c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ")}
VOWELS = set("AEIOU")  # Y is treated as a consonant (documented choice)


def reduce(n: int, keep_master: bool = True) -> int:
    while n > 9 and not (keep_master and n in MASTER):
        n = sum(int(d) for d in str(n))
    return n


def _clean(name: str) -> str:
    s = unicodedata.normalize("NFKD", name)
    return "".join(c for c in s.upper() if c in LETTERS)


def life_path(d: date) -> int:
    return reduce(reduce(d.month) + reduce(d.day) + reduce(sum(int(x) for x in str(d.year))))


def expression(name: str) -> int | None:
    parts = [_clean(p) for p in name.split()]
    parts = [p for p in parts if p]
    if not parts:
        return None
    return reduce(sum(reduce(sum(LETTERS[c] for c in p)) for p in parts))


def soul_urge(name: str) -> int | None:
    parts = [_clean(p) for p in name.split()]
    vals = [sum(LETTERS[c] for c in p if c in VOWELS) for p in parts if p]
    vals = [reduce(v) for v in vals if v]
    return reduce(sum(vals)) if vals else None


def personal_year(birth: date, year: int) -> int:
    # Master numbers are not kept for the Personal Year cycle (it runs 1..9).
    return reduce(reduce(birth.month) + reduce(birth.day) + reduce(year, keep_master=False), keep_master=False)


def run(ctx: Context) -> dict:
    local_birth = ctx.birth.time.utc.astimezone(ZoneInfo(ctx.birth.time.zone)).date()
    name = ctx.birth.full_name or ""
    years = list(range(ctx.reading_date.year, ctx.horizon_end.year + 1))
    py = {y: personal_year(local_birth, y) for y in years}
    chart = {"method": "Pythagorean", "life_path": life_path(local_birth),
             "expression": expression(name) if name else None,
             "soul_urge": soul_urge(name) if name else None,
             "personal_years": {str(y): v for y, v in py.items()},
             "name_used": bool(name)}
    signals = []
    for rule in RULES.rules:
        w = rule.when
        if w["type"] != "personal_year":
            raise ValueError(w["type"])
        for y, v in py.items():
            if v in w["values"]:
                win = ctx.clip(_jd(date(y, 1, 1)), _jd(date(y, 12, 31)) + 0.99)
                if win:
                    signals.append(Signal(SYSTEM, rule.domain, rule.direction, rule.strength, win[0], win[1],
                                          rule.id, f"Numerology: Personal Year {v} in {y} "
                                          f"(Life Path {chart['life_path']}) → {rule.text}", rule.source,
                                          tags=("year_level",)))
    return {"system": SYSTEM, "rules_version": RULES.version, "domains": list(RULES.domains),
            "chart": chart, "signals": signals}


def _jd(d: date) -> float:
    return datetime_to_jd(datetime(d.year, d.month, d.day, tzinfo=timezone.utc))
