"""Swiss corridor replay using immutable French and Swiss research artifacts.

Reuse the German replay's exact-terminal pairing, without relying on German
rolling calendars. The outputs are research only, not REC10 admissions.
"""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

from tools.base04e_normal_week import BASES, DAYS
from tools.base04e_international_week import SWISS
from tools.base04e_expanded_service_review import read as read_french
from tools.base04e_german_replay import WINDOWS, covered, pair_record, require
from tools.base04a_corridor_compose import compose_day, effective_rail

ARTIFACT_ID = 17027618575
ZIP_SHA = "d127975af31dcc077e14f7d807276afbbced49f4332ae2ac870579e0e7616564"
SOURCE_SHA = "dfb40cbdda78525aafb423cbcd2a10ea093cc8cfb3f0b3c5922ec0316d0d3736"
DATES = [d.isoformat() for d in DAYS]
SCOPE = {"base_ids": list(BASES), "destination_ids": list(SWISS)}


def read_swiss(path):
    require(hashlib.sha256(path.read_bytes()).hexdigest() == ZIP_SHA)
    with zipfile.ZipFile(path) as archive:
        require(archive.namelist() == ["raw.json"])
        report = json.loads(archive.read("raw.json"))
    require(report["feed"] == "swiss" and report["sha256"] == SOURCE_SHA
            and report["promotion_count"] == 0
            and report["valid_for_2027"] is False
            and report["return_verified"] is False
            and [r["service_date"] for r in report["days"]] == DATES)
    return report


def allowed(candidate):
    buses = [l for l in candidate["legs"] if not effective_rail(l)]
    return (not buses or (candidate["base_id"] == "chatenois" and len(buses) == 1
            and buses[0]["feed"] == "fluo_integrated"
            and buses[0].get("route_short_name") == "P811"
            and {buses[0]["origin_id"], buses[0]["destination_id"]} == {"chatenois", "selestat"}))


def replay(french, swiss):
    require(french["feed"] in ("sncf", "fluo_integrated") and swiss["feed"] == "swiss")
    reports = {french["feed"]: french, "swiss": swiss}
    rows = []
    for day in DATES:
        validity = {f: covered(r, day) for f, r in reports.items()}
        pool, extrema = [], {10800: [], 14400: []}
        if all(validity.values()):
            for role, window in WINDOWS:
                data = compose_day(reports, SCOPE, day, max_legs=4,
                                   windows={role: window}, pair_limits=(10800, 14400))
                choices = [(None, c) for c in data["candidates"]]
                choices.extend((e["limit_seconds"], e["candidate"]) for e in data["paired_extremes"])
                for limit, c in choices:
                    require(c["base_id"] in BASES and c["destination_id"] in SWISS
                            and c["direction"] == role and not c["promoted"] and not c["return_verified"])
                    if c["duration_seconds"] > 21600 or c["legs"][-1]["arrival_seconds"] >= 86400 or not allowed(c):
                        continue
                    c = dict(c, uses_swiss_feed=any(l["feed"] == "swiss" for l in c["legs"]),
                             rail_only=all(effective_rail(l) for l in c["legs"]))
                    (pool if limit is None else extrema[limit]).append(c)
        for base in BASES:
            for dest in SWISS:
                def select(items, role):
                    return [c for c in items if c["base_id"] == base and c["destination_id"] == dest
                            and c["direction"] == role]
                a, b = select(pool, "outbound"), select(pool, "inbound")
                def paired(limit):
                    return pair_record(a + select(extrema[limit], "outbound"),
                                       b + select(extrema[limit], "inbound"), limit)
                rows.append({"base_id": base, "destination_id": dest, "service_date": day,
                             "calendar_by_feed": validity,
                             "status": "calendar_not_covered" if not all(validity.values()) else
                                       "bounded_samples" if a or b else "no_sample",
                             "directions": {"outbound": a, "inbound": b},
                             "paired_180": paired(10800), "paired_240": paired(14400)})
        print("BASE04E_SWISS_DAY", json.dumps({"french": french["feed"], "day": day,
              "calendar": validity, "candidates": len(pool),
              "paired_extrema": {str(k): len(v) for k,v in extrema.items()}}), flush=True)
    require(len(rows) == len(BASES) * len(SWISS) * len(DATES))
    return {"schema_version": 1, "french_feed": french["feed"], "rows": rows,
            "source_hashes": {f: r["sha256"] for f,r in reports.items()},
            "swiss_artifact": {"id": ARTIFACT_ID, "zip_sha256": ZIP_SHA},
            "admitted_count": 0, "return_verified": False, "valid_for_2027": False,
            "independent_corroboration": False,
            "limitations": ["Bounded search, not exhaustive; exact reversed terminals and four-hour stay.",
                            "Station interchange hypotheses, not operational confirmation.",
                            "Rhine Falls station proxy is not attraction access; no pair if last mile unresolved.",
                            "180/240 minute screens are exploratory, not REC10 gates."]}


def summary(result):
    out = {}
    for base in BASES:
        out[base] = {}
        for dest in SWISS:
            rows = [r for r in result["rows"] if r["base_id"] == base and r["destination_id"] == dest]
            out[base][dest] = {
                **{role + "_min": min((c["duration_seconds"] // 60 for r in rows
                    for c in r["directions"][role]), default=None) for role in ("outbound", "inbound")},
                **{f"paired_{n}_days": sum(r[f"paired_{n}"] is not None for r in rows) for n in (180,240)},
                "weekend_180_days": sum(r["paired_180"] is not None and r["service_date"] in DATES[-2:] for r in rows),
                "swiss_segment_days": sum(any(c["uses_swiss_feed"] for cs in r["directions"].values()
                                               for c in cs) for r in rows)}
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--french-feed", choices=("sncf", "fluo_integrated"), required=True)
    for arg in ("french", "swiss", "output"):
        p.add_argument("--" + arg, type=Path, required=True)
    a = p.parse_args()
    data = replay(read_french(a.french, a.french_feed), read_swiss(a.swiss))
    a.output.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print("BASE04E_SWISS_REPLAY", json.dumps(summary(data), ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
