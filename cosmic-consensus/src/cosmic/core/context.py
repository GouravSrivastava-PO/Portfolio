"""Everything a module needs to compute one reading."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from .timeutil import ResolvedTime, jd_to_date


@dataclass(frozen=True)
class Settings:
    vedic_ayanamsa: str = "lahiri"
    vedic_houses: str = "whole_sign"     # or "sripati"
    vedic_node: str = "mean"
    kp_node: str = "mean"
    western_houses: str = "placidus"
    western_node: str = "true"
    horizon_months: int = 24
    consensus_mode: str = "strict"       # "strict" or "majority"
    min_applicable: int = 3
    overlap_ratio: float = 0.5


@dataclass(frozen=True)
class Birth:
    time: ResolvedTime
    lat: float
    lon: float
    place: str
    full_name: str | None = None
    time_accuracy: str = "exact"          # exact | approx_15m | approx_1h | unknown


@dataclass(frozen=True)
class Context:
    birth: Birth
    reading_jd: float
    horizon_end_jd: float
    settings: Settings = field(default_factory=Settings)

    @property
    def reading_date(self) -> date:
        return jd_to_date(self.reading_jd)

    @property
    def horizon_end(self) -> date:
        return jd_to_date(self.horizon_end_jd)

    def clip(self, start_jd: float, end_jd: float) -> tuple[date, date] | None:
        a, b = max(start_jd, self.reading_jd), min(end_jd, self.horizon_end_jd)
        if b <= a:
            return None
        return jd_to_date(a), jd_to_date(b)
