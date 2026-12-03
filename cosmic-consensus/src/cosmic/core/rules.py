"""Loads a module's versioned rule file and dispatches each rule to a predicate."""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Callable, Iterable

import yaml

from .signals import DIRECTIONS, DOMAINS


@dataclass(frozen=True)
class Rule:
    id: str
    domain: str
    direction: str
    strength: int
    when: dict[str, Any]
    text: str
    source: str


@dataclass(frozen=True)
class RuleSet:
    system: str
    version: str
    domains: tuple[str, ...]      # domains this system is applicable to
    rules: tuple[Rule, ...]


def load(path: str) -> RuleSet:
    with open(path, encoding="utf-8") as fh:
        raw = yaml.safe_load(fh)
    rules = []
    seen = set()
    for r in raw["rules"]:
        if r["id"] in seen:
            raise ValueError(f"duplicate rule id {r['id']} in {path}")
        seen.add(r["id"])
        if r["domain"] not in DOMAINS or r["direction"] not in DIRECTIONS:
            raise ValueError(f"rule {r['id']} has bad domain/direction")
        rules.append(Rule(r["id"], r["domain"], r["direction"], int(r["strength"]),
                          r["when"], r["text"], r.get("source", "")))
    domains = tuple(raw.get("domains", DOMAINS))
    for r in rules:
        if r.domain not in domains:
            raise ValueError(f"rule {r.id} domain {r.domain} not declared in domains")
    return RuleSet(raw["system"], str(raw["version"]), domains, tuple(rules))


def rules_path(module_file: str) -> str:
    return os.path.join(os.path.dirname(module_file), "rules.yaml")


Predicate = Callable[[dict[str, Any], Any], Iterable[tuple[Any, Any, str]]]
"""A predicate gets (rule.when, context) and yields (start_date, end_date, facts) matches."""
