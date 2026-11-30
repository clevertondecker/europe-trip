"""REC11D: replay the three DATA39B castle pilots; no production promotion.

Run with the original data39b-candidates.json from artifact 15428224083.
Optionally supply the byte-identical raw GTFS ZIP to replay the original collector.
"""
import argparse
import hashlib
import json
from datetime import date
from pathlib import Path
from zipfile import ZipFile

from tools.data37_gtfs_candidates import batch_result, check_archive, validate_batch_source

MANIFEST = Path(__file__).resolve().parents[1] / "docs/audits/data39b_fifth_scan_2026_11.json"
FEED = "fluo_integrated"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pair(row):
    return row["base_id"], row["destination_id"]


def pilot_candidates(manifest, report):
    """Verify the exported candidate identity and published shuttle evidence."""
    feed = report["feeds"][FEED]
    shuttle = manifest["shuttle_evidence"]
    day = report["service_date"]
    require(day == shuttle["service_date"] and shuttle["calendar_day_active"] is True
            and shuttle["valid_from"] <= day <= shuttle["valid_to"], "shuttle date not documented")
    require(feed["collection_status"] == "sample_read" and feed["calendar"]["date_covered"] is True
            and feed["calendar"]["active_services"] > 0, "calendar not covered")
    pilots = {pair(r): r for r in manifest["castle_reviews"]}
    candidates = {pair(r): r for r in feed["research_candidates"]}
    require(len(candidates) == len(feed["research_candidates"]), "duplicate exported pairs")
    stations = {r["stop_id"]: r for r in feed["station_inventory"]}
    links = {(r["from_stop_id"], r["to_stop_id"]): r["minimum_seconds"]
             for r in feed["reviewed_directed_transfer_links"]}
    result = []
    for key, historical in sorted(pilots.items()):
        row = candidates[key]
        legs = row["legs"]
        require(row["service_date"] == historical["service_date"] == day, "candidate date mismatch")
        require(row["status"] == "candidate_only" and not row["valid_for_2027"]
                and not row["return_verified"], "unexpected claim")
        require(len(legs) == len(historical["legs"]) and row["transfers"] == len(legs)-1
                and len(legs) in (2, 3), "unexpected leg count")
        for leg, old in zip(legs, historical["legs"]):
            require(all(leg.get(k) == v for k, v in old.items()), "manifest leg mismatch")
            require(leg["origin_stop_sequence"] < leg["destination_stop_sequence"]
                    and leg["departure_seconds"] < leg["arrival_seconds"], "invalid leg")
        require(len({l["trip_id"] for l in legs}) == len(legs), "repeated trip")
        require(all(l["route_type"] == "2" for l in legs[:-1])
                and legs[-1]["route_type"] == "3", "unexpected transport mode")
        require(key[0] in stations[legs[0]["origin_stop_id"]]["routing_labels"]
                and key[1] in stations[legs[-1]["destination_stop_id"]]["routing_labels"],
                "endpoint not mapped")
        require(legs[-1]["route_id"] == "CG67:500"
                and legs[-1]["origin_stop_id"] == "CG67:2089A"
                and legs[-1]["destination_stop_id"] == "CG67:2187A", "shuttle identity mismatch")
        def seconds(clock):
            h, m = map(int, clock.split(":"))
            return h * 3600 + m * 60
        require(legs[-1]["departure_seconds"] == seconds(shuttle["departure_local"])
                and legs[-1]["arrival_seconds"] == seconds(shuttle["arrival_local"])
                and legs[-1]["arrival_seconds"] - legs[-1]["departure_seconds"]
                == shuttle["duration_min"] * 60, "shuttle timetable mismatch")
        require(row["duration_seconds"] == historical["duration_min"] * 60
                == legs[-1]["arrival_seconds"] - legs[0]["departure_seconds"], "duration mismatch")
        require(len(row["connections"]) == len(legs)-1, "connection count mismatch")
        for index, (left, right, connection) in enumerate(zip(legs, legs[1:], row["connections"])):
            a, b = left["destination_stop_id"], right["origin_stop_id"]
            wait = right["departure_seconds"] - left["arrival_seconds"]
            minimum = connection["minimum_seconds"]
            require((a, b) == (connection["from_stop_id"], connection["to_stop_id"])
                    and wait == connection["wait_seconds"] == historical["transfer_wait_seconds"][index]
                    and type(minimum) is int and wait >= minimum >= 1200, "transfer mismatch")
            if a == b:
                require(connection["status"] == "same_stop_hypothesis", "unexpected same-stop rule")
            else:
                require(connection["status"] == "published_directed_transfer_hypothesis"
                        and links.get((a, b)) == minimum, "unreviewed directed transfer")
        result.append(row)
    return result


def read_report(path, manifest):
    raw = path.read_bytes()
    report = json.loads(raw)
    matches = [dict(zip(manifest["artifact_columns"], r)) for r in manifest["artifacts"]
               if r[0] in {p["artifact_id"] for p in manifest["castle_reviews"]}]
    require(len(matches) == 1, "unexpected artifact selection")
    record = matches[0]
    # The manifest pins the report bytes, not the source GTFS archive.
    require(hashlib.sha256(raw).hexdigest() == record["report_sha256_recomputed_and_ci_verified"], "report hash mismatch")
    require(report["batch"] == "DATA39B" and report["promotion_count"] == 0
            and report["service_date"] == record["date"] and record["feed"] == FEED
            and report["provenance"]["run_id"] == str(manifest["run_id"])
            and report["provenance"]["collector_sha256"] == manifest["collector_sha256"],
            "report provenance mismatch")
    return report


def replay_raw(raw_path, report, pilots):
    """Replay only the pinned original source, never substitute a newer feed."""
    feed = report["feeds"][FEED]
    with raw_path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    require(digest == feed["sha256"], "raw GTFS hash mismatch")
    with ZipFile(raw_path) as archive:
        check_archive(archive, FEED)
        validate_batch_source(FEED, feed["final_url"], archive)
        replay = batch_result(archive, FEED, date.fromisoformat(report["service_date"]),
                              {tuple(p) for p in feed["research_scope"]}, report["max_transfers"])
    actual = {pair(r): r for r in replay["research_candidates"]}
    for row in pilots:
        require(actual.get(pair(row)) == row, "raw replay differs from exported candidate")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--raw-gtfs", type=Path)
    args = parser.parse_args()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    report = read_report(args.report, manifest)
    pilots = pilot_candidates(manifest, report)
    if args.raw_gtfs:
        replay_raw(args.raw_gtfs, report, pilots)
    print(json.dumps({
        "artifact_reproduced": True,
        "raw_gtfs_replayed": bool(args.raw_gtfs),
        "pilots": [{"pair": pair(r), "minutes": r["duration_seconds"] // 60,
                    "transfers": r["transfers"]} for r in pilots],
        "promotion_count": 0,
        "pending": ["review_material_conflicts_and_public_access",
                    "define_indicative_admission"] + ([] if args.raw_gtfs else ["original_raw_gtfs"]),
    }, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
