"""BASE04E normal-week pilot, offline after one official download per feed.

Seven explicit dates; fixed common scope; separate feeds and time windows.
Outputs dated discovery samples, not exhaustive frequencies or REC06 admission.
"""
import argparse
from datetime import date, datetime, timedelta, timezone
import hashlib
import io
import json
from pathlib import Path
import zipfile

from tools import data56_directed_scan as common
from tools.base04a_corridor_scan import station_inventory
from tools.base04a_corridor_compose import compose_day, effective_rail
from tools.base04a_gtfs_pilot import SOURCES
from tools.data37_gtfs_candidates import (
    check_archive, collect, download_feed, rows, validate_batch_source,
)
from tools.data37_crossfeed_candidates import calendar_metadata, stable_final_url, offset_seconds

START = date(2027, 1, 11)
DAYS = tuple(START + timedelta(days=i) for i in range(7))
BASES = ("barr", "benfeld", "brumath", "chatenois", "rouffach")
TARGETS = ("paris", "strasbourg", "selestat", "colmar", "mulhouse", "obernai",
           "saverne", "haguenau", "basel", "offenburg")
HUBS = {"strasbourg", "selestat", "colmar", "mulhouse", "saverne", "basel"}
SCOPE = {"base_ids": list(BASES), "destination_ids": list(TARGETS)}
WINDOWS = (
    ("morning_early", "outbound", (6*3600, 9*3600)),
    ("morning_late", "outbound", (9*3600, 12*3600)),
    ("return_early", "inbound", (15*3600, 18*3600)),
    ("return_late", "inbound", (18*3600, 23*3600)),
)


def edge_plan(targets=TARGETS, hubs=HUBS):
    from tools.base04a_corridor_scan import DESTINATION_PROXIES
    targets = set(targets)
    # The original pilot deliberately used only Paris Est. Other terminal
    # proxies are retained as separate physical identities, never joined.
    terminals = (targets - {"paris", "interlaken", "rhine_falls"}) | {
        t for t, d in DESTINATION_PROXIES.items() if d in targets and d != "paris"}
    if "paris" in targets:
        terminals.add("paris_est")
    if "interlaken" in targets:
        terminals.add("interlaken")
    edges = {(b, d) for b in BASES for d in terminals | hubs if b != d}
    edges |= {(h, d) for h in hubs for d in terminals | hubs if h != d}
    return edges | {(d, b) for b, d in edges}


def scan(feed, *, targets=TARGETS, hubs=HUBS):
    url, source = SOURCES[feed]
    raw, final = download_feed(feed, source=(url, source))
    digest = hashlib.sha256(raw).hexdigest()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z, feed)
        if feed == "fluo_integrated":
            final = validate_batch_source(feed, final, z)
        elif stable_final_url(final) != url:
            raise ValueError("Unexpected SNCF redirect")
        stops = {s["stop_id"]: s for s in rows(z, "stops.txt")}
        edges = edge_plan(targets, hubs)
        wanted = {v for e in edges for v in e}
        mapping = {s:i for s,i in station_inventory(feed, stops).items() if i in wanted}
        eligible = {p for p in edges if set(p) <= set(mapping.values())}
        samples = []
        for day in DAYS:
            cal = calendar_metadata(z, day)
            legs = {}
            def observe(a, b, l):
                k = (a,b,l["trip_id"],l["origin_stop_id"],l["destination_stop_id"],
                     l["origin_stop_sequence"],l["destination_stop_sequence"])
                if len(legs) >= 100000 and k not in legs:
                    raise ValueError("Bounded segment limit exceeded")
                if not (0 <= l["departure_seconds"] < l["arrival_seconds"] < 86400):
                    return
                if (a,b) not in eligible or mapping[l["origin_stop_id"]] != a or mapping[l["destination_stop_id"]] != b:
                    raise ValueError("Endpoint mismatch")
                legs[k] = {"base_id":a,"destination_id":b,"legs":[l]}
            covered = bool(cal["date_covered"] and cal["active_services"])
            if covered and eligible:
                _, diagnostics = collect(z, day, eligible, max_transfers=0,
                    rail_only=feed=="sncf", public_only=True, direct_observer=observe,
                    include_metadata=True, station_matches=mapping, endpoint_aliases={},
                    transfer_links={}, departure_window=(5*3600,23*3600))
            else:
                diagnostics = {}
            selected = [legs[k] for k in sorted(legs)]
            samples.append({"service_date":day.isoformat(),"calendar":cal,
                "segments":selected,"diagnostics":diagnostics,
                "utc_offset_seconds":offset_seconds(z,day) if selected else None,
                "source_rows":common.retain(z,selected,stops,day)})
    return {"schema_version":1,"feed":feed,"source_url":source,"download_url":url,
            "final_url":stable_final_url(final),"sha256":digest,
            "retrieved_at":datetime.now(timezone.utc).isoformat(),
            "planned_edges":sorted(edges),"mapped_edges":sorted(eligible),
            "endpoint_inventory":[{"identity":i,**stops[s]} for s,i in sorted(mapping.items())],
            "days":samples,"promotion_count":0,"valid_for_2027":False,"return_verified":False}


def usable(row, limit):
    return (row["duration_seconds"] <= limit
            and row["legs"][-1]["arrival_seconds"] < 86400
            and not row.get("last_mile_unresolved"))


def pair_samples(outbound, inbound, limit):
    pairs = []
    for a in outbound:
        for b in inbound:
            x, y = a["legs"], b["legs"]
            if (a["service_date"] != b["service_date"]
                or not usable(a,limit) or not usable(b,limit)
                or (x[-1]["feed"],x[-1]["destination_stop_id"]) != (y[0]["feed"],y[0]["origin_stop_id"])
                or (x[0]["feed"],x[0]["origin_stop_id"]) != (y[-1]["feed"],y[-1]["destination_stop_id"])):
                continue
            stay = y[0]["departure_seconds"] - x[-1]["arrival_seconds"]
            if stay >= 4*3600:
                pairs.append((stay,a,b))
    return max(pairs, key=lambda p:p[0], default=None)


def summarize(report):
    feed = report["feed"]
    records = []
    for sample in report["days"]:
        day = sample["service_date"]
        covered = bool(sample["calendar"]["date_covered"] and sample["calendar"]["active_services"])
        candidates, diagnostics = [], {}
        windows = WINDOWS + ((("friday_evening", "outbound", (18*3600,23*3600)),)
                              if date.fromisoformat(day).weekday()==4 else ())
        if covered and sample["segments"]:
            for slot,role,window in windows:
                result = compose_day({feed:report}, SCOPE, day, max_legs=3,
                                     windows={role:window})
                diagnostics[slot] = result["diagnostics"]
                candidates.extend(dict(c,slot=slot,rail_only=all(effective_rail(l) for l in c["legs"]))
                                  for c in result["candidates"])
        for base in BASES:
            for dest in TARGETS:
                pool = [c for c in candidates if c["base_id"]==base and c["destination_id"]==dest]
                a = [c for c in pool if c["direction"]=="outbound" and c["slot"]!="friday_evening"]
                b = [c for c in pool if c["direction"]=="inbound"]
                limit = 180*60 if dest=="paris" else 90*60
                pair = pair_samples(a,b,limit)
                records.append({"base_id":base,"destination_id":dest,"service_date":day,
                    "calendar_covered":covered,"segment_count":len(sample["segments"]),
                    "status":"bounded_samples" if pool else "calendar_not_covered" if not covered else "no_sample",
                    "best_outbound_seconds":min((c["duration_seconds"] for c in a if usable(c,86400)),default=None),
                    "best_inbound_seconds":min((c["duration_seconds"] for c in b if usable(c,86400)),default=None),
                    "paired_sample":None if pair is None else {"stay_seconds":pair[0],
                        "outbound_slot":pair[1]["slot"],"inbound_slot":pair[2]["slot"]},
                    "candidates":pool})
        print("BASE04E_WEEK_DAY", json.dumps({"feed":feed,"date":day,
            "calendar_covered":covered,"segments":len(sample["segments"]),
            "samples":len(candidates),"diagnostics":diagnostics}),flush=True)
    return {"schema_version":1,"feed":feed,"source_sha256":report["sha256"],
            "scope":SCOPE,"service_dates":[d.isoformat() for d in DAYS],
            "rows":records,"admitted_count":0,"valid_for_2027":False,"return_verified":False,
            "limitations":["Bounded best sample per time window; not exhaustive.",
              "Stop-to-stop elapsed time, not lodging-to-terminal time. Friday evening is local time only.",
              "Same feed and identical endpoints for paired samples; transfers remain hypotheses.",
              "January 2027 sample, not confirmation for autumn 2027. No independent corroboration."]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--feed",choices=SOURCES,required=True)
    p.add_argument("--output-dir",type=Path,required=True)
    a=p.parse_args()
    a.output_dir.mkdir(parents=True,exist_ok=True)
    report=scan(a.feed)
    (a.output_dir/"raw.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    result=summarize(report)
    (a.output_dir/"summary.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    paris=[r for r in result["rows"] if r["destination_id"]=="paris"]
    print("BASE04E_WEEK",json.dumps({"feed":a.feed,"sha256":report["sha256"],
          "covered_dates":[d["service_date"] for d in report["days"] if d["calendar"]["date_covered"] and d["calendar"]["active_services"]],
          "paris":[{k:r[k] for k in ("base_id","service_date","best_outbound_seconds","best_inbound_seconds","paired_sample")} for r in paris],
          "regional_pairs":sum(r["paired_sample"] is not None for r in result["rows"] if r["destination_id"]!="paris")}),flush=True)


if __name__=="__main__":
    main()
