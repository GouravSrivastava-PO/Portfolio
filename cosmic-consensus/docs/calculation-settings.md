# Calculation settings

Every reading stores these settings, the rule-file versions, the engine version and the ephemeris used.

| Setting | Vedic | KP | Western |
|---|---|---|---|
| Zodiac | Sidereal | Sidereal | Tropical |
| Ayanamsa | Lahiri (Chitrapaksha), configurable | Krishnamurti (SE_SIDM_KRISHNAMURTI) | none |
| Houses | Whole sign from Lagna (configurable to Sripati) | Placidus | Placidus (configurable) |
| Node | Mean Rahu/Ketu | Mean | True node |
| Aspects | Graha drishti: all 7th; Mars 4/8, Jupiter 5/9, Saturn 3/10 | via significators | 0° 8°, 60° 5°, 90° 7°, 120° 7°, 180° 8°; +2° when Sun or Moon is involved |
| Transit orb | sign-based | – | 1° (rules may widen: Jupiter 2°, Saturn 1.5°) |

**Ephemeris.** Swiss Ephemeris 2.10.03 via pyswisseph, files `sepl_18.se1` and `semo_18.se1` (1800–2399). Outside that range it falls back to the built-in Moshier model, and the reading records which was used.

**Time.** Local birth time → UT via the IANA database (`zoneinfo`), which handles India's historical offsets (for example UTC+06:30 in 1942–45) and daylight saving. Ambiguous or non-existent local times are refused. The user confirms the resolved offset before saving.

**Vimshottari.** Starts from the Moon's nakshatra lord. The balance is proportional to the arc remaining in the nakshatra. Year = 365.25 days. Antardashas are proportional (years × years / 120).

**Vedic yogas (documented set).** Gajakesari (Jupiter in a kendra from the Moon), Budhaditya (Sun + Mercury in one sign), Chandra-Mangala (Moon + Mars in one sign), the five Pancha Mahapurusha (Mars/Mercury/Jupiter/Venus/Saturn own or exalted in a kendra from Lagna), and Kemadruma (no planet other than the Sun and nodes in the 2nd/12th from the Moon).

**Divisional charts.** D9: sign = floor(longitude × 9 / 30) mod 12. D10: odd signs count from the sign itself, even signs from the 9th, 3° parts.

**KP.**
- Star, sub and sub-sub lords use Vimshottari proportions of 13°20′.
- A planet occupies house *n* when it lies between cusp *n* and cusp *n*+1.
- Significators: A = houses occupied by the star lord, B = occupied by the planet, C = owned by the star lord, D = owned by the planet. Ownership = cusp sign lords. Rahu and Ketu take their sign lord's houses as owned (simplification).
- Ruling planets use the reading moment at the birth place.
- Any cusp or planet within 1′ of a sub boundary is flagged ⚠, not silently assigned.

**Reading window.** From the reading date to 24 months ahead (configurable 3–36).

## Consensus rules

1. Each system emits signals: domain, direction (supportive / challenging / mixed), strength 1–3, window, rule id, chart facts.
2. A system is *applicable* to a domain only if its rule file declares that domain (numerology does not declare health).
3. Numerology gives year-level themes, so it is **excluded, not counted against**, when the agreed window is shorter than 365 days.
4. Agreement: same domain and direction, and every pair of windows overlaps by at least 50% of the shorter one. The shown window is the intersection.
5. Contradiction: any applicable system with the opposite direction covering at least 50% of that window cancels the prediction.
6. Strict (default): all applicable systems agree and at least 3 apply. Majority: all but one agree, and at least 3 agree.
7. Score = agreeing systems ÷ applicable systems, shown with mean strength.
