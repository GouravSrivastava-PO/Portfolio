"""Sign, nakshatra and Vimshottari helpers shared by the Vedic and KP modules."""
from __future__ import annotations

SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio",
         "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
RASHIS = ["Mesha", "Vrishabha", "Mithuna", "Karka", "Simha", "Kanya", "Tula", "Vrishchika",
          "Dhanu", "Makara", "Kumbha", "Meena"]

# Traditional (seven-planet) sign rulership, used by Vedic and KP.
SIGN_LORDS = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus", "Mars",
              "Jupiter", "Saturn", "Saturn", "Jupiter"]
# Modern rulership, used by the Western module.
WESTERN_SIGN_LORDS = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus", "Pluto",
                      "Jupiter", "Saturn", "Uranus", "Neptune"]

NAKSHATRAS = ["Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra", "Punarvasu",
              "Pushya", "Ashlesha", "Magha", "Purva Phalguni", "Uttara Phalguni", "Hasta",
              "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha", "Mula", "Purva Ashadha",
              "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha", "Purva Bhadrapada",
              "Uttara Bhadrapada", "Revati"]
NAK_SPAN = 360.0 / 27.0

DASHA_ORDER = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"]
DASHA_YEARS = {"Ketu": 7, "Venus": 20, "Sun": 6, "Moon": 10, "Mars": 7, "Rahu": 18,
               "Jupiter": 16, "Saturn": 19, "Mercury": 17}
DASHA_TOTAL = 120
YEAR_DAYS = 365.25  # Julian year; documented in docs/calculation-settings.md

EXALTATION = {"Sun": 0, "Moon": 1, "Mars": 9, "Mercury": 5, "Jupiter": 3, "Venus": 11, "Saturn": 6}
DEBILITATION = {k: (v + 6) % 12 for k, v in EXALTATION.items()}
OWN_SIGNS = {"Sun": [4], "Moon": [3], "Mars": [0, 7], "Mercury": [2, 5], "Jupiter": [8, 11],
             "Venus": [1, 6], "Saturn": [9, 10]}
NATURAL_BENEFICS = {"Jupiter", "Venus", "Mercury", "Moon"}
NATURAL_MALEFICS = {"Sun", "Mars", "Saturn", "Rahu", "Ketu"}


def norm(x: float) -> float:
    return x % 360.0


def sign_of(lon: float) -> int:
    return int(norm(lon) // 30) % 12


def deg_in_sign(lon: float) -> float:
    return norm(lon) % 30.0


def nakshatra_of(lon: float) -> tuple[int, int]:
    """(nakshatra index 0..26, pada 1..4)."""
    x = norm(lon)
    idx = int(x // NAK_SPAN) % 27
    pada = int((x % NAK_SPAN) // (NAK_SPAN / 4)) + 1
    return idx, min(pada, 4)


def nakshatra_lord(idx: int) -> str:
    return DASHA_ORDER[idx % 9]


def dignity(planet: str, sign: int) -> str:
    if planet in EXALTATION and EXALTATION[planet] == sign:
        return "exalted"
    if planet in DEBILITATION and DEBILITATION[planet] == sign:
        return "debilitated"
    if sign in OWN_SIGNS.get(planet, []):
        return "own"
    return "neutral"


def kp_lords(lon: float) -> tuple[str, str, str, str]:
    """(sign lord, star lord, sub lord, sub-sub lord) using Vimshottari proportions."""
    x = norm(lon)
    sign_lord = SIGN_LORDS[sign_of(x)]
    nak = int(x // NAK_SPAN) % 27
    star = nakshatra_lord(nak)
    pos = x - nak * NAK_SPAN
    sub, pos_in_sub, sub_len = _subdivide(star, pos, NAK_SPAN)
    subsub, _, _ = _subdivide(sub, pos_in_sub, sub_len)
    return sign_lord, star, sub, subsub


def _subdivide(start_lord: str, pos: float, span: float) -> tuple[str, float, float]:
    i = DASHA_ORDER.index(start_lord)
    acc = 0.0
    for k in range(9):
        lord = DASHA_ORDER[(i + k) % 9]
        length = span * DASHA_YEARS[lord] / DASHA_TOTAL
        if pos < acc + length or k == 8:
            return lord, pos - acc, length
        acc += length
    raise AssertionError("unreachable")


def kp_boundary_distance(lon: float) -> float:
    """Arc (degrees) from lon to the nearest KP sub-lord boundary; used to flag borderline cases."""
    x = norm(lon)
    nak = int(x // NAK_SPAN) % 27
    start = nak * NAK_SPAN
    i = DASHA_ORDER.index(nakshatra_lord(nak))
    edges = [start]
    acc = start
    for k in range(9):
        acc += NAK_SPAN * DASHA_YEARS[DASHA_ORDER[(i + k) % 9]] / DASHA_TOTAL
        edges.append(acc)
    return min(abs(x - e) for e in edges)
