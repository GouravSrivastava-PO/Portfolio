# Numerology rules (Pythagorean)

**Letter values.** A J S = 1, B K T = 2, C L U = 3, D M V = 4, E N W = 5, F O X = 6, G P Y = 7, H Q Z = 8, I R = 9. Accents are removed (é → E). Characters other than A–Z are ignored.

**Reduction.** Add digits until one digit remains, except master numbers 11, 22 and 33, which are kept.

| Number | Method | Worked example |
|---|---|---|
| Life Path | Reduce month, day and year separately, add, reduce | 15 Aug 1990: 8 + (1+5=6) + (1+9+9+0=19 → 10 → 1) = 15 → **6** |
| Life Path (masters) | | 29 Nov 1985: 11 + 11 + (23 → 5) = 27 → **9** |
| Expression / Destiny | Reduce each name separately, add, reduce | JOHN 1+6+8+5 = 20 → 2; SMITH 1+4+9+2+8 = 24 → 6; total **8** |
| Soul Urge | Vowels A E I O U only; **Y counts as a consonant** | JOHN: O = 6; SMITH: I = 9; 15 → **6** |
| Personal Year | Reduced birth month + birth day + calendar year, reduced to 1–9 (no masters) | 15 Aug, year 2027: 8 + 6 + (2027 → 11 → 2) = 16 → **7** |

**Personal Year window.** 1 January to 31 December. Some traditions run the year from birthday to birthday; this app uses the calendar year, and the choice is recorded with every reading.

The interpretations are in `src/cosmic/modules/numerology/rules.yaml`. The hand-worked examples above are tested in `tests/test_numerology.py`.
