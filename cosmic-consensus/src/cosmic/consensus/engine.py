"""Consensus engine: a prediction is shown only when every applicable system independently
emits a signal with the same domain, the same direction and overlapping time windows.

The engine compares only mapped outputs (domain, direction, window). It never treats two
systems' concepts as identical.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass
from datetime import date, timedelta
from statistics import mean

from ..core.context import Settings
from ..core.signals import DOMAIN_LABELS, DOMAINS, Signal

ENGINE_VERSION = "1.0.0"
OPPOSITE = {"supportive": "challenging", "challenging": "supportive"}
YEAR_LEVEL_SYSTEMS = {"numerology"}
YEAR_LEVEL_MIN_DAYS = 365


@dataclass
class Prediction:
    domain: str
    direction: str
    start: date
    end: date
    supporting: list[Signal]
    applicable: list[str]
    excluded: dict[str, str]

    def to_dict(self) -> dict:
        systems = sorted({s.system for s in self.supporting})
        return {
            "domain": self.domain, "domain_label": DOMAIN_LABELS[self.domain],
            "direction": self.direction,
            "window": {"start": self.start.isoformat(), "end": self.end.isoformat()},
            "systems": systems,
            "applicable_systems": self.applicable,
            "excluded_systems": self.excluded,
            "agreement_score": round(len(systems) / len(self.applicable), 3),
            "mean_strength": round(mean(s.strength for s in self.supporting), 2),
            "evidence": [s.to_dict() for s in self.supporting],
        }


def overlap_days(a0: date, a1: date, b0: date, b1: date) -> int:
    return max(0, (min(a1, b1) - max(a0, b0)).days + 1)


def agrees(a: Signal, b: Signal, ratio: float) -> bool:
    shorter = min(a.days, b.days)
    return overlap_days(a.start, a.end, b.start, b.end) >= ratio * shorter


def run(results: list[dict], settings: Settings | None = None) -> dict:
    st = settings or Settings()
    out = {"engine_version": ENGINE_VERSION, "mode": st.consensus_mode,
           "min_applicable": st.min_applicable, "overlap_ratio": st.overlap_ratio, "domains": []}
    for domain in DOMAINS:
        out["domains"].append(_domain(domain, results, st))
    return out


def _domain(domain: str, results: list[dict], st: Settings) -> dict:
    applicable = sorted(r["system"] for r in results if domain in r["domains"])
    not_applicable = {r["system"]: "this system has no rules for this domain"
                      for r in results if domain not in r["domains"]}
    by_sys = {s: [x for r in results if r["system"] == s for x in r["signals"] if x.domain == domain]
              for s in applicable}
    preds: list[Prediction] = []
    contradictions: list[str] = []
    for direction in ("supportive", "challenging", "mixed"):
        found, contra = _search(domain, direction, by_sys, applicable, st)
        preds.extend(found)
        contradictions.extend(contra)
    preds = _merge(preds)
    preds.sort(key=lambda p: (p.start, p.direction))
    res = {"domain": domain, "label": DOMAIN_LABELS[domain], "applicable_systems": applicable,
           "not_applicable": not_applicable,
           "predictions": [p.to_dict() for p in preds]}
    if not preds:
        res["no_consensus"] = "No common prediction found"
        res["why"] = _why(by_sys, applicable, st) + contradictions
    return res


def _search(domain, direction, by_sys, applicable, st) -> tuple[list[Prediction], list[str]]:
    core = [s for s in applicable if s not in YEAR_LEVEL_SYSTEMS]
    year_level = [s for s in applicable if s in YEAR_LEVEL_SYSTEMS]
    subsets: list[tuple[str, ...]]
    if st.consensus_mode == "majority" and len(core) > 3:
        subsets = [c for k in range(len(core) - 1, len(core) + 1) for c in itertools.combinations(core, k)]
    else:
        subsets = [tuple(core)]
    found: list[Prediction] = []
    contradictions: list[str] = []
    for subset in subsets:
        pools = [[x for x in by_sys[s] if x.direction == direction] for s in subset]
        if not subset or any(not p for p in pools):
            continue
        for combo in itertools.product(*pools):
            if not all(agrees(a, b, st.overlap_ratio) for a, b in itertools.combinations(combo, 2)):
                continue
            start = max(x.start for x in combo)
            end = min(x.end for x in combo)
            if end < start:
                continue
            support = list(combo)
            excluded: dict[str, str] = {}
            used_applicable = list(core)
            ok = True
            for ys in year_level:
                if (end - start).days + 1 < YEAR_LEVEL_MIN_DAYS:
                    excluded[ys] = "window shorter than a year; numerology gives year-level themes only"
                    continue
                used_applicable.append(ys)
                match = [x for x in by_sys[ys] if x.direction == direction and
                         all(agrees(x, c, st.overlap_ratio) for c in combo)]
                if match:
                    best = max(match, key=lambda x: overlap_days(x.start, x.end, start, end))
                    support.append(best)
                    start, end = max(start, best.start), min(end, best.end)
                elif st.consensus_mode == "strict":
                    ok = False
            if not ok or end < start or len(used_applicable) < st.min_applicable:
                continue
            agreeing = {x.system for x in support}
            if st.consensus_mode == "strict" and agreeing != set(used_applicable):
                continue
            if st.consensus_mode == "majority" and (len(agreeing) < 3 or len(agreeing) < len(used_applicable) - 1):
                continue
            opp = OPPOSITE.get(direction)
            clash = None
            if opp:
                span = (end - start).days + 1
                for s in used_applicable:
                    for x in by_sys[s]:
                        if x.direction == opp and overlap_days(x.start, x.end, start, end) >= st.overlap_ratio * span:
                            clash = x
                            break
                    if clash:
                        break
            if clash:
                contradictions.append(
                    f"Contradiction: {', '.join(sorted(agreeing))} agree on {direction} "
                    f"{start.isoformat()} to {end.isoformat()}, but {clash.system} rule {clash.rule_id} "
                    f"is {clash.direction} in the same window.")
                continue
            found.append(Prediction(domain, direction, start, end, support, sorted(used_applicable), excluded))
    return found, contradictions


def _merge(preds: list[Prediction]) -> list[Prediction]:
    """Merge predictions of the same direction whose windows overlap or touch."""
    preds = sorted(preds, key=lambda p: (p.direction, p.start))
    out: list[Prediction] = []
    for p in preds:
        last = out[-1] if out else None
        if last and last.direction == p.direction and p.start <= last.end + timedelta(days=1):
            last.end = max(last.end, p.end)
            seen = {(s.system, s.rule_id, s.start) for s in last.supporting}
            last.supporting.extend(s for s in p.supporting if (s.system, s.rule_id, s.start) not in seen)
            last.applicable = sorted(set(last.applicable) | set(p.applicable))
            last.excluded = {k: v for k, v in {**last.excluded, **p.excluded}.items() if k not in last.applicable}
        else:
            out.append(Prediction(p.domain, p.direction, p.start, p.end, list(p.supporting),
                                  list(p.applicable), dict(p.excluded)))
    return out


def _why(by_sys, applicable, st) -> list[str]:
    lines = []
    if len(applicable) < st.min_applicable:
        lines.append(f"Only {len(applicable)} system(s) apply to this domain; at least {st.min_applicable} are required.")
    for s in applicable:
        sig = by_sys[s]
        if not sig:
            lines.append(f"{s}: no signal in the reading window.")
            continue
        counts = {d: sum(1 for x in sig if x.direction == d) for d in ("supportive", "challenging", "mixed")}
        parts = [f"{n} {d}" for d, n in counts.items() if n]
        lines.append(f"{s}: " + ", ".join(parts) + " signal(s).")
    core = [a for a in applicable if a not in YEAR_LEVEL_SYSTEMS]
    dirs = {d for s in applicable for d in {x.direction for x in by_sys[s]}}
    for d in sorted(dirs):
        have = [s for s in applicable if any(x.direction == d for x in by_sys[s])]
        if len(have) >= 2 and not set(core) <= set(have):
            lines.append(f"Similar but not agreeing: only {', '.join(have)} show a {d} signal.")
        elif len(have) >= 2:
            lines.append(f"Similar but not agreeing: {', '.join(have)} all show {d} signals, "
                         "but their time windows do not overlap enough.")
    return lines
