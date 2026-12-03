import ast
import pathlib

import pytest

from cosmic.core import rules
from cosmic.modules.kp import compute as kp
from cosmic.modules.numerology import compute as numerology
from cosmic.modules.vedic import compute as vedic
from cosmic.modules.western import compute as western

MODULES = {"vedic": vedic, "kp": kp, "western": western, "numerology": numerology}
ROOT = pathlib.Path(__file__).parent.parent / "src" / "cosmic" / "modules"


@pytest.mark.parametrize("name", MODULES)
def test_no_module_imports_another(name):
    for py in (ROOT / name).glob("*.py"):
        tree = ast.parse(py.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                for other in MODULES:
                    if other != name:
                        assert f"modules.{other}" not in node.module and node.module != other, py


@pytest.mark.parametrize("name,mod", MODULES.items())
def test_rule_files_load_and_predicates_exist(name, mod):
    rs = rules.load(rules.rules_path(mod.__file__))
    assert rs.system == name
    preds = getattr(mod, "PREDICATES", {"personal_year": None})
    for r in rs.rules:
        assert r.when["type"] in preds, r.id
        assert r.source, f"{r.id} has no source"


def test_reading_shape_and_speed(reading):
    assert set(reading["systems"]) == {"vedic", "kp", "western", "numerology"}
    assert reading["compute_ms"] < 3000
    assert reading["disclaimer"]
    assert reading["systems"]["vedic"]["chart"]["ephemeris"] == "Swiss Ephemeris files"


def test_vedic_known_chart(reading):
    v = reading["systems"]["vedic"]["chart"]
    # 15 Aug 1990 06:30 IST, New Delhi: Moon in Taurus (Rohini), Leo lagna (Lahiri).
    assert v["rashi"] == "Vrishabha"
    assert v["nakshatra"]["name"] == "Rohini"
    assert v["lagna"]["sign"] == "Leo"
    assert v["ayanamsa"]["value"] == pytest.approx(23.72, abs=0.02)


def test_western_sun_in_leo(reading):
    w = reading["systems"]["western"]["chart"]["points"]
    assert w["Sun"]["sign"] == "Leo"


def test_kp_has_twelve_cusps_with_lords(reading):
    k = reading["systems"]["kp"]["chart"]
    assert len(k["cusps"]) == 12
    assert all(c["sub_lord"] and c["sub_sub_lord"] for c in k["cusps"])
    assert set(k["ruling_planets"]) >= {"day_lord", "moon_star_lord", "lagna_sub_lord"}


def test_signals_within_window(reading):
    lo, hi = reading["window"]["start"], reading["window"]["end"]
    for s in reading["systems"].values():
        for x in s["signals"]:
            assert lo <= x["start"] <= x["end"] <= hi


def test_no_guaranteed_outcome_language():
    banned = ("guarantee", "will definitely", "certain to", "buy ", "sell ", "invest in", "diagnos")
    for mod in MODULES.values():
        text = pathlib.Path(rules.rules_path(mod.__file__)).read_text().lower()
        for b in banned:
            assert b not in text, (mod.SYSTEM, b)
