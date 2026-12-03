"""Runs the four modules independently and the consensus engine. No LLM anywhere."""
from __future__ import annotations

import time as _time
from datetime import datetime, timezone

from .consensus import engine
from .core.context import Birth, Context, Settings
from .core.timeutil import datetime_to_jd
from .modules.kp import compute as kp
from .modules.numerology import compute as numerology
from .modules.vedic import compute as vedic
from .modules.western import compute as western

MODULES = (vedic, kp, western, numerology)
DISCLAIMER = ("This reading applies traditional astrological and numerological rules. It is an "
              "interpretation, not a verified forecast, and not factual, medical, legal or financial advice.")


def generate(birth: Birth, settings: Settings | None = None, now: datetime | None = None) -> dict:
    st = settings or Settings()
    now = now or datetime.now(timezone.utc)
    jd = datetime_to_jd(now)
    ctx = Context(birth, jd, jd + st.horizon_months * 30.4375, st)
    t0 = _time.perf_counter()
    results = [m.run(ctx) for m in MODULES]
    consensus = engine.run(results, st)
    return {
        "calculated_at": now.isoformat(timespec="seconds"),
        "window": {"start": ctx.reading_date.isoformat(), "end": ctx.horizon_end.isoformat()},
        "settings": st.__dict__,
        "engine_version": engine.ENGINE_VERSION,
        "rules_versions": {r["system"]: r["rules_version"] for r in results},
        "birth": {"utc": birth.time.utc.isoformat(), "zone": birth.time.zone,
                  "utc_offset_minutes": birth.time.utc_offset_minutes, "time_accuracy": birth.time_accuracy},
        "systems": {r["system"]: {"chart": r["chart"], "signals": [s.to_dict() for s in r["signals"]]}
                    for r in results},
        "consensus": consensus,
        "disclaimer": DISCLAIMER,
        "compute_ms": round((_time.perf_counter() - t0) * 1000),
    }
