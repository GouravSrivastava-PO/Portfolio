from datetime import date

from cosmic.consensus import engine
from cosmic.core.context import Settings
from cosmic.core.signals import Signal


def sig(system, direction, start, end, domain="career", strength=2, rid=None):
    return Signal(system, domain, direction, strength, date.fromisoformat(start), date.fromisoformat(end),
                  rid or f"{system}-1", f"{system} fact")


def res(system, signals, domains=("career", "finance", "relationships", "health", "growth", "periods")):
    return {"system": system, "domains": list(domains), "signals": signals}


ALL = ("vedic", "kp", "western")


def career(out):
    return next(d for d in out["domains"] if d["domain"] == "career")


def test_all_agree_gives_prediction_with_intersection():
    out = engine.run([res("vedic", [sig("vedic", "supportive", "2027-01-01", "2027-06-30")]),
                      res("kp", [sig("kp", "supportive", "2027-02-01", "2027-07-31")]),
                      res("western", [sig("western", "supportive", "2027-03-01", "2027-05-31")]),
                      res("numerology", [], domains=("career",))])
    c = career(out)
    assert len(c["predictions"]) == 1
    p = c["predictions"][0]
    assert p["window"] == {"start": "2027-03-01", "end": "2027-05-31"}
    assert p["systems"] == ["kp", "vedic", "western"]
    assert p["agreement_score"] == 1.0
    assert "numerology" in p["excluded_systems"]  # window < 1 year


def test_one_missing_system_blocks_strict():
    out = engine.run([res("vedic", [sig("vedic", "supportive", "2027-01-01", "2027-06-30")]),
                      res("kp", [sig("kp", "supportive", "2027-01-01", "2027-06-30")]),
                      res("western", [])])
    c = career(out)
    assert c["predictions"] == [] and c["no_consensus"] == "No common prediction found"


def test_majority_mode_allows_one_missing_of_four():
    sigs = [res(s, [sig(s, "supportive", "2027-01-01", "2027-06-30")]) for s in ALL]
    sigs.append(res("extra", []))
    out = engine.run(sigs, Settings(consensus_mode="majority"))
    assert len(career(out)["predictions"]) == 1
    assert career(out)["predictions"][0]["agreement_score"] == 0.75


def test_insufficient_overlap_is_similar_not_agreeing():
    out = engine.run([res("vedic", [sig("vedic", "supportive", "2027-01-01", "2027-03-31")]),
                      res("kp", [sig("kp", "supportive", "2027-03-15", "2027-09-30")]),
                      res("western", [sig("western", "supportive", "2027-01-01", "2027-12-31")])])
    c = career(out)
    assert c["predictions"] == []
    assert any("do not overlap enough" in w for w in c["why"])


def test_contradiction_blocks_prediction():
    out = engine.run([res("vedic", [sig("vedic", "supportive", "2027-01-01", "2027-06-30"),
                                    sig("vedic", "challenging", "2027-01-01", "2027-06-30", rid="v-bad")]),
                      res("kp", [sig("kp", "supportive", "2027-01-01", "2027-06-30")]),
                      res("western", [sig("western", "supportive", "2027-01-01", "2027-06-30")])])
    c = career(out)
    assert all(p["direction"] != "supportive" for p in c["predictions"])
    assert any("Contradiction" in w for w in c["why"])


def test_numerology_counted_for_year_long_windows():
    long = ("2027-01-01", "2027-12-31")
    base = [res(s, [sig(s, "supportive", *long)]) for s in ALL]
    agree = engine.run(base + [res("numerology", [sig("numerology", "supportive", *long)], ("career",))])
    assert career(agree)["predictions"][0]["systems"] == ["kp", "numerology", "vedic", "western"]
    disagree = engine.run(base + [res("numerology", [], ("career",))])
    assert career(disagree)["predictions"] == []


def test_fewer_than_three_applicable():
    out = engine.run([res("vedic", [sig("vedic", "supportive", "2027-01-01", "2027-06-30")]),
                      res("kp", [sig("kp", "supportive", "2027-01-01", "2027-06-30")])])
    assert career(out)["predictions"] == []


def test_health_not_applicable_to_numerology(reading):
    h = next(d for d in reading["consensus"]["domains"] if d["domain"] == "health")
    assert "numerology" in h["not_applicable"]
