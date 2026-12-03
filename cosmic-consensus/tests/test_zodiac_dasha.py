import pytest

from cosmic.core.dasha import vimshottari
from cosmic.core.zodiac import NAK_SPAN, YEAR_DAYS, kp_lords, nakshatra_of
from cosmic.modules.vedic.compute import dasamsa_sign, navamsa_sign


def test_kp_lords_at_zero_aries():
    assert kp_lords(0.0) == ("Mars", "Ketu", "Ketu", "Ketu")


def test_kp_second_sub_of_ashwini():
    # Ketu sub spans 7/120 of 13°20' = 0.7778°; next sub is Venus.
    assert kp_lords(0.78)[2] == "Venus"


def test_kp_bharani_is_venus_star():
    assert kp_lords(NAK_SPAN + 0.01)[1] == "Venus"


def test_nakshatra_pada():
    assert nakshatra_of(0.0) == (0, 1)
    assert nakshatra_of(NAK_SPAN - 1e-6) == (0, 4)
    assert nakshatra_of(359.99) == (26, 4)


@pytest.mark.parametrize("lon,sign", [(0, 0), (30, 9), (60, 6), (90, 3), (3.4, 1), (359.9, 11)])
def test_navamsa(lon, sign):
    assert navamsa_sign(lon) == sign


def test_dasamsa_odd_and_even():
    assert dasamsa_sign(0.5) == 0          # Aries (odd) starts from Aries
    assert dasamsa_sign(30.5) == 9         # Taurus (even) starts from 9th = Capricorn


def test_vimshottari_cycle_is_120_years():
    ps = vimshottari(0.0, 2451545.0, until_jd=2451545.0 + 121 * YEAR_DAYS)
    md = [p for p in ps if p.level == 1][:9]
    assert md[0].lord == "Ketu" and md[0].start_jd == pytest.approx(2451545.0)
    assert md[-1].end_jd - md[0].start_jd == pytest.approx(120 * YEAR_DAYS)


def test_antardashas_fill_mahadasha():
    ps = vimshottari(100.0, 2451545.0, until_jd=2451545.0 + 50 * YEAR_DAYS)
    md = [p for p in ps if p.level == 1][1]
    ads = [p for p in ps if p.level == 2 and p.parent == md.lord and md.start_jd <= p.start_jd < md.end_jd]
    assert len(ads) == 9 and ads[0].lord == md.lord
    assert ads[-1].end_jd == pytest.approx(md.end_jd)


def test_balance_of_dasha():
    # Moon halfway through Ashwini: half of Ketu's 7 years has elapsed at birth.
    ps = vimshottari(NAK_SPAN / 2, 2451545.0, until_jd=2451545.0 + 10 * YEAR_DAYS)
    assert ps[0].end_jd - 2451545.0 == pytest.approx(3.5 * YEAR_DAYS)
