"""Replay proposed DATA62 direct samples against exact retained DATA61 extracts."""
import argparse
from pathlib import Path
from hashlib import sha256
import zipfile
import json
from rec06_data62_direct import RAW, FEEDS, ARTIFACT_SHA256, RETRIEVED, _STOP_ROWS
from tools.data61a_replay_artifacts import read_artifact, verify_capture, require


def load_extract(directory, feed, artifact, checksum):
    path = directory / f"github-actions-artifact-{artifact}.zip"
    if feed in ("sncf_data62", "fluo_integrated", "swiss_data62", "germany_regional"):
        require(sha256(path.read_bytes()).hexdigest() == checksum, "DATA62 extract SHA")
        with zipfile.ZipFile(path) as z:
            names = [n for n in z.namelist() if n.endswith(".json")]
            require(len(names) == 1, "DATA62 extract layout")
            payload = json.loads(z.read(names[0]))
        require(payload["valid_for_2027"] is False and payload["promotion_count"] == 0, "DATA62 candidate provenance")
        sample = next(x for x in payload["samples"] if x["service_date"] == "2026-12-20")
        return {**payload, "source_rows": sample["source_rows"]}
    return read_artifact(directory, artifact, checksum)


def replay(directory):
    archives = {}
    for feed, (source, digest, _, artifact) in FEEDS.items():
        data = load_extract(directory, feed, artifact, ARTIFACT_SHA256[artifact])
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
    replay_compositions(directory)
    verify_collection_manifest(directory)


def replay_compositions(directory):
    from rec06_data62_gtfs import RAW, FEEDS, ARTIFACT_SHA256, _STOP_ROWS, CHAINS
    from tools.data56_verify_artifacts import applicable
    archives = {}
    for feed, (source,digest,_,artifact) in FEEDS.items():
        data = load_extract(directory, feed, artifact, ARTIFACT_SHA256[artifact])
        require(data["source_url"] == source and data["sha256"] == digest, "Composition source provenance")
        archives[feed] = data
    for cid,(feed,service,trip,route,agency,kind,cal,a,b) in RAW.items():
        data = archives[feed]
        cal,a,b = json.loads(json.dumps([cal,a,b]))
        verify_capture(data,trip,route,agency,kind,cal,a,b)
        matches = [r for r in data["source_rows"]["routes"] if r["route_id"] == route]
        require(len(matches) == 1 and service == f"{matches[0]['route_short_name']} (GTFS {trip})",
                f"{cid}: line label does not match retained GTFS")
        for point in (a,b):
            raw = next(x for x in data["source_rows"]["stops"] if x["stop_id"] == point[0])
            name,parent,_,lat,lon = _STOP_ROWS[feed,point[0]]
            require((raw["stop_name"],raw["parent_station"],float(raw["stop_lat"]),float(raw["stop_lon"]))
                    == (name,parent,lat,lon), f"{cid}: exact station row")
    for ids in CHAINS.values():
        left,right = (RAW[c] for c in ids)
        feed,stop = left[0],left[8][0]
        require((feed,stop)==(right[0],right[7][0]),"Composition connection")
        parent = _STOP_ROWS[feed,stop][1]
        rules = [x for x in archives[feed]["source_rows"]["transfers"] if applicable(x,left,right,stop,parent)]
        require(not rules, "Unexpected applicable transfer rule; review before admission")
    print(f"DATA62_COMPOSITION_REPLAY {len(RAW)} captures, {len(archives)} retained extracts")



def verify_collection_manifest(directory):
    path = Path(__file__).resolve().parents[1] / "docs/audits/data62_collection_manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    found = set()
    direct, composed = 0, 0
    for entry in manifest["new_extracts"]:
        artifact = entry["artifact_id"]
        p = directory / f"github-actions-artifact-{artifact}.zip"
        require(sha256(p.read_bytes()).hexdigest() == entry["zip_sha256"], "DATA62 collection ZIP")
        with zipfile.ZipFile(p) as z:
            names = [n for n in z.namelist() if n.endswith(".json")]
            require(len(names) == 1, "DATA62 collection layout")
            data = json.loads(z.read(names[0]))
        require(data["feed"] == entry["feed"] and data["sha256"] == entry["feed_sha256"]
                and data["source_url"] == entry["source_url"] and data["retrieved_at"] == entry["retrieved_at"]
                and data["promotion_count"] == 0 and data["valid_for_2027"] is False, "DATA62 collection provenance")
        for sample in data["samples"]:
            direct += len(sample["direct_samples"])
            composed += len(sample["composed_candidates"])
            found.update((r["base_id"],r["destination_id"]) for r in sample["direct_samples"] + sample["composed_candidates"])
    require((direct, composed, len(found)) == (1013, 8, 22), "DATA62 collection counts")
    print(f"DATA62_COLLECTION {direct} direct, {composed} composed candidates, {len(found)} physical pairs, 7 extracts")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    replay(p.parse_args().directory)
