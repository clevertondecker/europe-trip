"""BASE04A: bounded GTFS pilot using DATA37 and DATA56 collection contracts.

Research only: label-matched candidates are not admitted logistics. No Transitous
requests, no cross-feed joins, no automatic retries, no app-data writes.
"""
import argparse
from datetime import date, datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import zipfile

from tools import data56_directed_scan as common
from tools.data37_gtfs_candidates import (
    FEEDS, BATCH_FEEDS, batch_endpoint_allowed, check_archive, collect,
    download_feed, norm, rows, validate_batch_source,
)
from tools.data37_crossfeed_candidates import calendar_metadata, stable_final_url
from tools.base04a_scope import CANDIDATES, ROOT
from destination_identity import canonical_destination_id

SCOPE = ROOT / "docs/audits/base04a_scope_2026_12.json"
SOURCES = {"sncf": FEEDS["sncf"], "fluo_integrated": BATCH_FEEDS["fluo_integrated"]}
DAYS = (date(2026, 12, 19), date(2026, 12, 20), date(2026, 12, 22))
WINDOWS = {"outbound": (6*3600, 12*3600), "inbound": (15*3600, 22*3600)}
PILOT_BASES = {"benfeld", "barr"}
PILOT_DESTINATIONS = {"strasbourg", "colmar", "paris", "freiburg", "haut_koenigsbourg"}
STATION_UIC = {"benfeld": ("87214122",), "barr": ("87214247",),
               "brumath": ("87212134",), "rouffach": ("87182337",),
               "chatenois": ("87640441", "87640458")}
NEW_LABELS = {"benfeld": ["Benfeld"], "barr": ["Barr"], "brumath": ["Brumath"],
              "rouffach": ["Rouffach"],
              "chatenois": ["Châtenois Gare", "Châtenois Val de Villé-Gare"]}


def plan(scope, phase):
    if phase not in {"pilot", "all"}:
        raise ValueError("Unknown phase")
    bases = set(scope["base_ids"])
    destinations = set(scope["destination_ids"])
    if bases != set(CANDIDATES) or "paris" not in destinations:
        raise ValueError("Unexpected scope")
    if phase == "pilot":
        if not PILOT_DESTINATIONS <= destinations:
            raise ValueError("Pilot destinations missing")
        bases, destinations = PILOT_BASES, PILOT_DESTINATIONS
    pairs = {(a, b) for a in bases for b in destinations if a != b}
    return {"outbound": pairs, "inbound": {(b, a) for a, b in pairs}}


def inventory(feed, stops):
    # Reuse established candidate mapping, without changing its module constants.
    mapped = {sid: canonical_destination_id(ident)
              for sid, ident in common.endpoint_inventory(feed, stops).items()}
    # Never inherit a candidate identity from a generic label mapping.
    mapped = {sid: ident for sid, ident in mapped.items() if ident not in CANDIDATES}
    labels = {norm(label): ident for ident, names in NEW_LABELS.items() for label in names}
    for sid, stop in stops.items():
        ident = labels.get(norm(stop["stop_name"]))
        if not ident or not batch_endpoint_allowed(ident, stop):
            continue
        if feed == "sncf":
            allowed = {f"StopPoint:OCETrain TER-{u}" for u in STATION_UIC[ident]
                       if ident != "chatenois"}
        else:
            modes = ("Car",) if ident == "chatenois" else ("Train", "Car")
            allowed = {f"SNCF:OCE{mode}TER{u}" for mode in modes
                       for u in STATION_UIC[ident]}
        if sid not in allowed:
            continue
        if sid in mapped and mapped[sid] != ident:
            raise ValueError("Conflicting candidate stop identity")
        mapped[sid] = ident
    return mapped


def scan(feed, scope, phase):
    source = SOURCES[feed]
    raw, final = download_feed(feed, source=source)
    digest = hashlib.sha256(raw).hexdigest()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z, feed)
        if feed == "fluo_integrated":
            final = validate_batch_source(feed, final, z)
        elif stable_final_url(final) != source[0]:
            raise ValueError("Unexpected SNCF download redirect")
        stops = {r["stop_id"]: r for r in rows(z, "stops.txt")}
        mapped = inventory(feed, stops)
        identities = set(mapped.values())
        days = []
        for day in DAYS:
            calendar = calendar_metadata(z, day)
            roles = {}
            retained = []
            for role, pairs in plan(scope, phase).items():
                eligible = {p for p in pairs if set(p) <= identities}
                covered = calendar["date_covered"] and calendar["active_services"]
                candidates, diagnostics = collect(
                    z, day, eligible, max_transfers=2,
                    rail_only=feed == "sncf", public_only=True, include_metadata=True,
                    station_matches=mapped, endpoint_aliases={},
                    transfer_links={}, departure_window=WINDOWS[role],
                ) if eligible and covered else ([], {})
                for c in candidates:
                    key = (c["base_id"], c["destination_id"])
                    if (key not in eligible or c["valid_for_2027"] or c["return_verified"]
                            or mapped.get(c["legs"][0]["origin_stop_id"]) != key[0]
                            or mapped.get(c["legs"][-1]["destination_stop_id"]) != key[1]):
                        raise ValueError("Candidate scope or direction mismatch")
                found = {(c["base_id"], c["destination_id"]) for c in candidates}
                roles[role] = {"planned": sorted(pairs), "mapped": sorted(eligible),
                               "unmapped": sorted(pairs - eligible),
                               "status": "candidate_only" if covered else "calendar_not_covered",
                               "no_candidate": sorted(eligible - found) if covered else [],
                               "candidates": candidates, "diagnostics": diagnostics}
                retained.extend(candidates)
            days.append({"service_date": day.isoformat(), "calendar": calendar,
                         "roles": roles, "source_rows": common.retain(z, retained, stops, day)})
        endpoint_rows = [{"identity": ident, **stops[sid]} for sid, ident in sorted(mapped.items())
                         if ident in CANDIDATES]
    return {"schema_version": 1, "phase": phase, "feed": feed,
            "source_url": source[1], "download_url": source[0],
            "final_url": stable_final_url(final), "sha256": digest,
            "retrieved_at": datetime.now(timezone.utc).isoformat(), "days": days,
            "candidate_stop_inventory": endpoint_rows,
            "promotion_count": 0, "valid_for_2027": False,
            "limitations": ["Candidate station IDs are constrained to official UIC codes; destination and connection review remains required.",
                            "No cross-feed or unreviewed stop-to-stop transfers.",
                            "Two transfers maximum; bus/rail mode must be reviewed against raw rows.",
                            "No service candidate is not proof of absence.",
                            "Directional samples do not establish a viable same-day return."]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--feed", choices=SOURCES, required=True)
    p.add_argument("--phase", choices=("pilot", "all"), default="pilot")
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    scope = json.loads(SCOPE.read_text(encoding="utf-8"))
    result = scan(args.feed, scope, args.phase)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n",
                           encoding="utf-8")
    print("BASE04A_GTFS", json.dumps({
        "feed": args.feed, "phase": args.phase, "sha256": result["sha256"],
        "days": [{"date": d["service_date"], "roles": {role: {
            "planned": len(r["planned"]), "mapped": len(r["mapped"]),
            "candidate_count": len(r["candidates"]), "status": r["status"]
        } for role, r in d["roles"].items()}} for d in result["days"]]
    }), flush=True)


if __name__ == "__main__":
    main()
