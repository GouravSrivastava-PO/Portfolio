"""The one shape every module emits and the consensus engine consumes."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date

DOMAINS = ["career", "finance", "relationships", "health", "growth", "periods"]
DOMAIN_LABELS = {
    "career": "Career", "finance": "Finance", "relationships": "Relationships",
    "health": "Health (general wellbeing)", "growth": "Personal Growth",
    "periods": "Important Periods",
}
DIRECTIONS = ("supportive", "challenging", "mixed")


@dataclass(frozen=True)
class Signal:
    system: str
    domain: str
    direction: str
    strength: int
    start: date
    end: date
    rule_id: str
    facts: str
    source: str = ""
    tags: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if self.domain not in DOMAINS:
            raise ValueError(f"bad domain {self.domain}")
        if self.direction not in DIRECTIONS:
            raise ValueError(f"bad direction {self.direction}")
        if not 1 <= self.strength <= 3:
            raise ValueError("strength must be 1..3")
        if self.end < self.start:
            raise ValueError("window ends before it starts")

    @property
    def days(self) -> int:
        return (self.end - self.start).days + 1

    def to_dict(self) -> dict:
        d = asdict(self)
        d["start"] = self.start.isoformat()
        d["end"] = self.end.isoformat()
        d["tags"] = list(self.tags)
        return d
