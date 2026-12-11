"""Replay proposed DATA62 direct samples against exact retained DATA61 extracts."""
import argparse
from pathlib import Path
from hashlib import sha256
import zipfile
import json
from rec06_data62_direct import RAW, FEEDS, ARTIFACT_SHA256, RETRIEVED, _STOP_ROWS
from tools.data61a_replay_artifacts import read_artifact, verify_capture, require


def replay(directory):
    archives = {}
    for feed, (source, digest, _, artifact) in FEEDS.items():
        if feed in ("sncf_data62", "fluo_integrated", "swiss_data62"):
            path = directory / f"github-actions-artifact-{artifact}.zip"
            require(sha256(path.read_bytes()).hexdigest() == ARTIFACT_SHA256[artifact], "DATA62 extract SHA")
            with zipfile.ZipFile(path) as z:
                names = [n for n in z.namelist() if n.endswith(".json")]
                require(len(names) == 1, "DATA62 extract layout")
                payload = json.loads(z.read(names[0]))
            require(payload["valid_for_2027"] is False and payload["promotion_count"] == 0, "DATA62 candidate provenance")
            sample = next(x for x in payload["samples"] if x["service_date"] == "2026-12-20")
            data = {**payload, "source_rows": sample["source_rows"]}
        else:
            data = read_artifact(directory, artifact, ARTIFACT_SHA256[artifact])
        require(data["source_url"] == source and data["sha256"] == digest
                and data["retrieved_at"] == RETRIEVED[feed], "DATA62 archive metadata")
        archives[feed] = data
    for cid, (feed, service, trip, route, agency, kind, cal, a, b) in RAW.items():
        data = archives[feed]
        cal, a, b = json.loads(json.dumps([cal, a, b]))
        verify_capture(data, trip, route, agency, kind, cal, a, b)
        source = data["source_rows"]
        t = next(x for x in source["trips"] if x["trip_id"] == trip)
        r = next(x for x in source["routes"] if x["route_id"] == route)
        op = next(x for x in source["agencies"] if x["agency_id"] == agency)
        if feed in ("sncf", "sncf_data62"):
            identity = t["trip_headsign"] == service and op["agency_name"] == "SNCF VOYAGEURS"
        elif feed == "fluo_integrated":
            identity = (t["trip_headsign"] == service and agency == "SNCF"
                        and op["agency_name"] == "Trains Express Régionaux")
        else:
            identity = (t["trip_short_name"] == service and op["agency_name"] == "Société Nationale des Chemins de fer Français"
                        and r["route_desc"] == ("TGV" if kind == "101" else "TER"))
        require(identity, f"{cid}: train identity")
        for point in (a,b):
            raw = next(x for x in source["stops"] if x["stop_id"] == point[0])
            name,parent,_,lat,lon = _STOP_ROWS[feed, point[0]]
            require((raw["stop_name"],raw["parent_station"],float(raw["stop_lat"]),float(raw["stop_lon"]))
                    == (name,parent,lat,lon), f"{cid}: exact station row")
    print(f"DATA62_REPLAY {len(RAW)} captures, {len(archives)} retained extracts")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    replay(p.parse_args().directory)
