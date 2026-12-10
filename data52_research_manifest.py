"""Retained DATA52 research identity and retrospective ledger (read-only)."""
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
import json

PATH = Path(__file__).resolve().parent / "data" / "data52_research_manifest_2026_12.json"

def validate_manifest(data):
    if data["schema_version"] != 1 or data["scope"] != "retrospective_DATA52":
        raise ValueError("Invalid DATA52 manifest")
    admissions = [(r["origin_id"], r["destination_id"]) for r in data["admissions"]]
    attempts = data["logistics_attempts"]
    ids = [r["id"] for r in attempts]
    keys = [(r["origin_id"], r["destination_id"], r["strategy"]) for r in attempts]
    admitted = {(r["origin_id"], r["destination_id"]) for r in attempts if r["outcome"] == "admitted"}
    if (len(set(admissions)) != len(admissions) or len(ids) != len(set(ids))
            or len(keys) != len(set(keys)) or admitted != set(admissions)
            or any(r["outcome"] not in ("candidate", "rejected", "admitted") or not r["source"]
                   or not r["reason"] for r in attempts)):
        raise ValueError("Invalid DATA52 ledger identities")
    if data["counts"]["logistics_distinct_pairs"]["observed"] != len({k[:2] for k in keys}):
        raise ValueError("Invalid DATA52 pair count")
    for count in data["counts"].values():
        if (type(count["limit"]) is not int or count["limit"] <= 0
                or (count["observed"] is not None and
                    (type(count["observed"]) is not int or count["observed"] < 0))
                or (count["complete"] and count["observed"] is None)):
            raise ValueError("Invalid DATA52 research count")
    captures = data["direct_captures"]
    if len(captures) != 4 or len({r["capture"]["artifact_id"] for r in captures}) != 4:
        raise ValueError("Invalid DATA52 retained direct captures")
    return data

@lru_cache(maxsize=1)
def _manifest():
    return validate_manifest(json.loads(PATH.read_text(encoding="utf-8")))

def load_manifest():
    return deepcopy(_manifest())

def admitted_pairs():
    return {(r["origin_id"], r["destination_id"]) for r in _manifest()["admissions"]}

def is_data52_admission(row):
    if not row:
        return False
    return any((row.get("base_id"), row.get("destination_id")) == (r["origin_id"], r["destination_id"])
               and all(row.get(k) == r[k] for k in ("kind", "source_url", "service_date",
                                                    "duration_min", "composition_id"))
               for r in _manifest()["admissions"])

def validate_retained_direct(capture):
    # The original four ZIP exports retain the selected candidate, not raw
    # calendar/permission cells. The collector filtered those before export.
    # Never pretend the missing raw values are known or permit arbitrary IDs.
    if not any(capture == r["capture"] for r in _manifest()["direct_captures"]):
        raise ValueError("Unreviewed DATA52 direct capture")

def validate_retained_riquewihr(evidence):
    retained = _manifest()["riquewihr_capture"]
    if (any(evidence.get(k) != v for k, v in retained["header"].items())
            or [r["trip_id"] for r in evidence["legs"]] != retained["trip_ids"]):
        raise ValueError("Unreviewed DATA52 Riquewihr capture")

def count_status():
    return {k: {**v, "limit_exceeded": v["observed"] is not None and v["observed"] > v["limit"],
                "limit_reached": v["observed"] is not None and v["observed"] >= v["limit"]}
            for k, v in load_manifest()["counts"].items()}
