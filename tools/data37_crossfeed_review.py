"""Second-pass integrity review of cross-network research artifacts.

This checks the exported timetable evidence, not actual operations or an
independent second publisher. No candidate is promoted by this program.
"""
import argparse
import datetime as dt
import json
import re
from pathlib import Path

from tools.data37_crossfeed_candidates import (
    HUBS, MAX_WAIT, MIN_WAIT, NETWORKS, RAIL_TARGETS, scope,
    commercial_number, endpoint_signature, quality_flags, join_segments, dated_feed_source,
    stable_final_url, scan_status, final_url_matches_source,
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def signature(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def review(report, scans, pending, day):
    date = day.isoformat()
    require(report["service_date"] == date, "wrong report date")
    require(report["promotion_count"] == 0, "unexpected promotion")
    require(report["scope_size"] == len(pending), "scope mismatch")
    require(report["rail_scope_size"] == sum(d in RAIL_TARGETS for _, d in pending), "rail scope mismatch")
    by_feed = {s["feed"]: s for s in scans}
    require(len(scans) == len(NETWORKS) and set(by_feed) == set(NETWORKS), "missing or duplicate feed")
    require(len({s["utc_offset_seconds"] for s in scans}) == 1, "timezone mismatch")
    meta = {s["feed"]: s for s in report["feeds"]}
    require(len(report["feeds"]) == len(meta) and set(meta) == set(by_feed), "report feed inventory mismatch")
    known = {}
    for name, s in by_feed.items():
        require(s["service_date"] == date, "feed date mismatch")
        require(re.fullmatch(r"[0-9a-f]{64}", s["sha256"]), "invalid feed hash")
        expected_url, expected_source = dated_feed_source(name, day)
        require(s["source_url"] == expected_source and s["download_url"].startswith("https://"), "invalid feed provenance")
        if "requested_download_url" in s:
            require(s["requested_download_url"] == expected_url, "wrong timetable edition")
        elif day >= dt.date(2026, 12, 13) and name == "swiss":
            raise ValueError("missing timetable edition provenance")
        if "calendar" in s:
            require(stable_final_url(s["download_url"]) == s["download_url"], "unsanitized final URL")
            require(final_url_matches_source(name, day, s["download_url"]), "download resource mismatch")
            cal = s["calendar"]
            start, end = cal["calendar_start"], cal["calendar_end"]
            require((start is None) == (end is None), "invalid calendar interval")
            if start is not None:
                require(dt.date.fromisoformat(start) <= dt.date.fromisoformat(end), "invalid calendar interval")
            if cal["date_covered"]:
                require(start is not None and start <= date <= end, "sample outside calendar")
            require(type(cal["active_services"]) is int and cal["active_services"] >= 0,
                    "invalid active service count")
            require(s["scan_status"] == scan_status(s), "scan status mismatch")
            require(not s["segments"] or (cal["date_covered"] and cal["active_services"] > 0
                    and s["active_trips"] > 0), "segments without active calendar")
        stamp = dt.datetime.fromisoformat(s["retrieved_at"])
        require(stamp.utcoffset() is not None, "missing retrieval timezone")
        require(meta[name] == {k: v for k, v in s.items() if k != "segments"}, "feed metadata mismatch")
        known[name] = {signature(l) for l in s["segments"]}
    seen = set()
    findings = []
    def validate_itinerary(r, cross):
        key = r["base_id"], r["destination_id"]
        require(key in pending and key[1] in RAIL_TARGETS, "invalid pair")
        require(r["service_date"] == date and r["status"] == "candidate_only", "invalid candidate status/date")
        require(all(r[k] is False for k in ("promoted", "return_verified", "valid_for_2027")), "unexpected candidate eligibility")
        legs, connections = r["legs"], r["connections"]
        require((2 if cross else 1) <= len(legs) <= 3 and len(connections) == len(legs)-1 == r["transfers"], "invalid leg count")
        require(legs[0]["base_id"] == key[0] and legs[-1]["destination_id"] == key[1], "endpoint mismatch")
        require(21600 <= legs[0]["departure_seconds"] < 72000, "departure outside sample")
        require(sorted({l["feed"] for l in legs}) == r["source_feeds"] and (len(r["source_feeds"]) > 1 if cross else len(r["source_feeds"]) == 1), "unexpected network count")
        require(len({(l["feed"], l["trip_id"]) for l in legs}) == len(legs), "duplicate trip")
        for l in legs:
            require(l["feed"] in known and signature(l) in known[l["feed"]], "leg not in original export")
            require(bool(l["service_id"]) and l["origin_stop_sequence"] < l["destination_stop_sequence"], "missing service/sequence")
            require(l["commercial_number"] == commercial_number(l), "commercial number provenance mismatch")
            require(all(h in HUBS for h in l["reviewed_hub_path"]), "unknown passed hub")
            mode = l["route_type"]
            require(mode == "2" or mode.isdigit() and 100 <= int(mode) <= 117, "nonrail leg")
            require(0 <= l["departure_seconds"] < l["arrival_seconds"] < 172800, "invalid leg times")
        visited = set()
        total = sum(l["arrival_seconds"]-l["departure_seconds"] for l in legs)
        for left, right, conn in zip(legs, legs[1:], connections):
            hub = conn["hub"]
            require(hub in HUBS and hub not in visited, "unknown or repeated hub")
            visited.add(hub)
            require(left["destination_id"] == right["base_id"] == hub, "connection endpoint mismatch")
            a, b = by_feed[left["feed"]], by_feed[right["feed"]]
            require(a["hub_stop_ids"].get(left["destination_stop_id"]) ==
                    b["hub_stop_ids"].get(right["origin_stop_id"]) == hub, "unreviewed station identity")
            require(conn["from_feed"] == left["feed"] and conn["to_feed"] == right["feed"] and
                    conn["from_stop_id"] == left["destination_stop_id"] and
                    conn["to_stop_id"] == right["origin_stop_id"], "connection provenance mismatch")
            require(conn["identity_source"] == HUBS[hub][3] and conn["status"] == "hypothetical_transfer", "connection status mismatch")
            x, y = a["transfer_min_seconds"].get(hub), b["transfer_min_seconds"].get(hub)
            require(x is not None and y is not None, "prohibited or unresolved transfer")
            minimum = max(MIN_WAIT, x, y)
            wait = right["departure_seconds"] - left["arrival_seconds"]
            require(conn["minimum_seconds"] == minimum and conn["wait_seconds"] == wait and
                    minimum <= wait <= MAX_WAIT, "invalid connection wait")
            total += wait
        require(0 < total <= 86400 and total == r["duration_seconds"] ==
                legs[-1]["arrival_seconds"] - legs[0]["departure_seconds"], "incorrect duration")
        return total

    for r in report["candidates"]:
        key = r["base_id"], r["destination_id"]
        require(key not in seen, "duplicate pair")
        seen.add(key)
        total = validate_itinerary(r, True)
        alternative = r["single_network_alternative"]
        if alternative is not None:
            validate_itinerary(alternative, False)
            require((alternative["base_id"], alternative["destination_id"]) == key and
                    endpoint_signature(alternative) == endpoint_signature(r), "non-equivalent alternative")
        flags = quality_flags(r, alternative)
        require(r["quality_flags"] == flags, "quality flags mismatch")
        require(r["selection_status"] == ("prefer_single_network_sample"
                if "better_single_network_sample" in flags else "cross_network_sample_retained"),
                "selection mismatch")
        findings.append({"base_id": key[0], "destination_id": key[1],
                         "duration_seconds": total, "quality_flags": flags,
                         "single_network_duration_seconds": alternative["duration_seconds"] if alternative else None,
                         "status": "export_integrity_passed",
                         "external_review": "pending", "promoted": False})
    # Reproduce selection against the entire export; prevents omission or
    # substitution of a better equivalent single-network sample.
    require(report["candidates"] == join_segments(scans, pending, day), "bounded selection mismatch")
    require(report["candidate_pairs"] == len(seen), "candidate total mismatch")
    collection_status = ("inconclusive_feed_sample" if any(s.get("scan_status", "sample_read") != "sample_read" for s in scans)
                         else "complete_sample_read")
    if "collection_status" in report:
        require(report["collection_status"] == collection_status, "collection status mismatch")
    return {"service_date": date, "reviewed_pairs": len(seen), "promotion_count": 0,
            "collection_status": collection_status,
            "status": "integrity_passed" if seen else "no_candidates_to_review",
            "limitations": ["not a second independent timetable source",
                            "not a validated itinerary or 2027 schedule"],
            "findings": findings}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--day", required=True, type=dt.date.fromisoformat)
    p.add_argument("--inputs", required=True, type=Path)
    p.add_argument("--report", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args()
    scans = [json.loads(f.read_text()) for f in sorted(args.inputs.rglob("data37-segments-*.json"))]
    result = review(json.loads(args.report.read_text()), scans, scope(), args.day)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n")
    print("DATA37 reviewed pairs:", result["reviewed_pairs"], "; promotions: 0")


if __name__ == "__main__":
    main()
