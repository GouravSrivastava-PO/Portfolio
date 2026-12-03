import json, sys
from datetime import date, time, datetime, timezone
sys.path.insert(0, "src")
from cosmic.core.timeutil import resolve_local_time
from cosmic.core.context import Birth
from cosmic.reading import generate
rt = resolve_local_time(date(1990, 8, 15), time(6, 30), "Asia/Kolkata")
r = generate(Birth(rt, 28.6139, 77.2090, "New Delhi", "Asha Kumari Verma"), now=datetime(2026, 12, 3, tzinfo=timezone.utc))
print("ms", r["compute_ms"])
v = r["systems"]["vedic"]["chart"]
print(v["lagna"], v["rashi"], v["nakshatra"], v["dasha"]["mahadasha"], v["dasha"]["antardasha"])
print([y["name"] for y in v["yogas"]])
for s, d in r["systems"].items(): print(s, len(d["signals"]))
for d in r["consensus"]["domains"]:
    print("==", d["label"], d["applicable_systems"], len(d["predictions"]))
    for p in d["predictions"]: print("  ", p["direction"], p["window"], p["systems"], p["agreement_score"])
    for w in d.get("why", []): print("   -", w)
