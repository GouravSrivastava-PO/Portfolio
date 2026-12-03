"""Thin wrapper over Swiss Ephemeris (pyswisseph). All astronomy goes through here."""
from __future__ import annotations

import functools
import os
import threading
from dataclasses import dataclass

import swisseph as swe

EPHE_PATH = os.environ.get(
    "COSMIC_EPHE_PATH", os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "ephe")
)

PLANETS = {
    "Sun": swe.SUN, "Moon": swe.MOON, "Mercury": swe.MERCURY, "Venus": swe.VENUS,
    "Mars": swe.MARS, "Jupiter": swe.JUPITER, "Saturn": swe.SATURN,
    "Uranus": swe.URANUS, "Neptune": swe.NEPTUNE, "Pluto": swe.PLUTO,
}
VEDIC_GRAHAS = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]

AYANAMSAS = {
    "lahiri": swe.SIDM_LAHIRI,
    "krishnamurti": swe.SIDM_KRISHNAMURTI,
    "raman": swe.SIDM_RAMAN,
}
HOUSE_SYSTEMS = {"placidus": b"P", "sripati": b"S", "whole_sign": b"W", "koch": b"K", "equal": b"E"}

_lock = threading.Lock()  # sidereal mode is global state inside the C library
_init = False


def _ensure_init() -> None:
    global _init
    if not _init:
        swe.set_ephe_path(EPHE_PATH)
        _init = True


@dataclass(frozen=True)
class Body:
    name: str
    lon: float
    lat: float
    speed: float

    @property
    def retrograde(self) -> bool:
        return self.speed < 0


@dataclass
class ChartPositions:
    jd_ut: float
    bodies: dict[str, Body]
    cusps: list[float]           # 12 house cusps, index 0 = house 1
    asc: float
    mc: float
    ayanamsa: float | None
    ephemeris: str               # "Swiss Ephemeris files" or "Moshier (fallback)"


def ephemeris_label(retflag: int) -> str:
    if retflag & swe.FLG_SWIEPH:
        return "Swiss Ephemeris files"
    if retflag & swe.FLG_MOSEPH:
        return "Moshier (fallback)"
    return "JPL"


def compute(jd_ut: float, lat: float, lon: float, *, sidereal: str | None,
            house_system: str = "placidus", node: str = "mean") -> ChartPositions:
    """Positions of the ten planets plus nodes, and house cusps, at jd_ut.

    sidereal: None for tropical, otherwise a key of AYANAMSAS.
    node: 'mean' or 'true'. Rahu is the north node; Ketu is Rahu + 180.
    """
    _ensure_init()
    flags = swe.FLG_SWIEPH | swe.FLG_SPEED
    with _lock:
        if sidereal:
            swe.set_sid_mode(AYANAMSAS[sidereal], 0, 0)
            flags |= swe.FLG_SIDEREAL
        bodies: dict[str, Body] = {}
        used = 0
        for name, pid in PLANETS.items():
            xx, ret = swe.calc_ut(jd_ut, pid, flags)
            used |= ret
            bodies[name] = Body(name, xx[0], xx[1], xx[3])
        nid = swe.MEAN_NODE if node == "mean" else swe.TRUE_NODE
        xx, ret = swe.calc_ut(jd_ut, nid, flags)
        bodies["Rahu"] = Body("Rahu", xx[0], 0.0, xx[3])
        bodies["Ketu"] = Body("Ketu", (xx[0] + 180.0) % 360.0, 0.0, xx[3])
        hflags = swe.FLG_SIDEREAL if sidereal else 0
        cusps, ascmc = swe.houses_ex(jd_ut, lat, lon, HOUSE_SYSTEMS[house_system], hflags)
        ayan = swe.get_ayanamsa_ut(jd_ut) if sidereal else None
    return ChartPositions(jd_ut, bodies, list(cusps[:12]), ascmc[0], ascmc[1], ayan,
                          ephemeris_label(used))


def body_lon(jd_ut: float, name: str, *, sidereal: str | None = None, node: str = "mean") -> tuple[float, float]:
    """(longitude, speed) of one body. Used by the transit searches; cached per container."""
    return _body_lon(round(jd_ut, 7), name, sidereal, node)


@functools.lru_cache(maxsize=100_000)
def _body_lon(jd_ut: float, name: str, sidereal: str | None, node: str) -> tuple[float, float]:
    _ensure_init()
    flags = swe.FLG_SWIEPH | swe.FLG_SPEED
    with _lock:
        if sidereal:
            swe.set_sid_mode(AYANAMSAS[sidereal], 0, 0)
            flags |= swe.FLG_SIDEREAL
        if name in ("Rahu", "Ketu"):
            xx, _ = swe.calc_ut(jd_ut, swe.MEAN_NODE if node == "mean" else swe.TRUE_NODE, flags)
            lon = xx[0] if name == "Rahu" else (xx[0] + 180.0) % 360.0
            return lon, xx[3]
        xx, _ = swe.calc_ut(jd_ut, PLANETS[name], flags)
        return xx[0], xx[3]


def day_of_week(jd_ut: float) -> int:
    """0 = Monday ... 6 = Sunday (Swiss Ephemeris convention)."""
    return swe.day_of_week(jd_ut)
