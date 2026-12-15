"""BASE04A research-only scope and directional coverage ledger.

No imports by the application, no network, no official route admission.
Run from the repository root: python -m tools.base04a_scope
"""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from destination_identity import canonical_destination_id

CANDIDATES = {
    "benfeld": {"name": "Benfeld", "access": "rail"},
    "barr": {"name": "Barr", "access": "rail"},
    "brumath": {"name": "Brumath", "access": "rail"},
    "rouffach": {"name": "Rouffach", "access": "rail"},
    "chatenois": {"name": "Châtenois", "access": "bus",
                  "routing_note": "Distinguish Châtenois Gare and Val de Villé-Gare; verify Sélestat transfer."},
}
DIRECTIONS = ("outbound", "inbound")
ROOT = Path(__file__).resolve().parents[1]
INITIAL_SOURCES = ROOT / "docs/audits/base04a_initial_sources_2026_12.json"


def canonical_ids(rows):
    ids = [canonical_destination_id(row["id"]) for row in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate canonical identity; review catalog")
    return sorted(ids)


def build_scope(destinations, existing_bases, *, catalog_revision):
    if not isinstance(catalog_revision, str) or not catalog_revision.strip():
        raise ValueError("Catalog revision required")
    ids = canonical_ids(destinations)
    bases = canonical_ids(existing_bases)
    if "paris" not in ids:
        raise ValueError("Paris missing from canonical discovery; reconcile before research")
    if set(bases) & CANDIDATES.keys():
        raise ValueError("Candidate already in base registry; review isolation")
    manifest = {"schema_version": 1, "catalog_revision": catalog_revision,
                "base_ids": list(CANDIDATES), "destination_ids": ids,
                "existing_base_ids": bases, "directions": list(DIRECTIONS)}
    manifest["scope_sha256"] = hashlib.sha256(json.dumps(
        manifest, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return manifest


def matrix(scope, observations=()):
    """Each source lead is documentary only; no inferred return or duration."""
    rows = {}
    for base in scope["base_ids"]:
        for dest in scope["destination_ids"]:
            for direction in DIRECTIONS:
                key = base, dest, direction
                rows[key] = {"base_id": base, "destination_id": dest,
                             "direction": direction,
                             "status": "local" if base == dest else "not_researched",
                             "observations": [], "valid_for_2027": False,
                             "return_verified": False}
    for obs in observations:
        key = obs["base_id"], obs["destination_id"], obs["direction"]
        if key not in rows or rows[key]["status"] == "local":
            raise ValueError("Source outside nonlocal scope: " + repr(key))
        if obs.get("kind") != "documentary_source_lead" or not obs.get("source_url", "").startswith("https://"):
            raise ValueError("Only documentary HTTPS leads accepted in initial ledger")
        if obs in rows[key]["observations"]:
            raise ValueError("Duplicate observation")
        rows[key]["observations"].append(obs)
        rows[key]["status"] = "preliminary"
    return list(rows.values())


def report(scope, observations=()):
    rows = matrix(scope, observations)
    counts = Counter(row["status"] for row in rows)
    return {"scope": scope, "relation_count": len(rows),
            "status_counts": dict(counts), "qualified_count": 0,
            "by_base": {base: dict(Counter(row["status"] for row in rows
                        if row["base_id"] == base)) for base in scope["base_ids"]},
            "rows": rows}


def main():
    from base_research_expanded_model import load_research
    from trip01_supplemental_discovery import build_exploration_discovery

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog-revision", required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    scope = build_scope(build_exploration_discovery()["destinations"],
                        load_research(include_candidates=True)["cities"],
                        catalog_revision=args.catalog_revision)
    sources = json.loads(INITIAL_SOURCES.read_text(encoding="utf-8"))
    # Source leads for gateway towns outside discovery remain in source file,
    # not counted as catalog coverage.
    observations = [o for o in sources["observations"]
                    if o["destination_id"] in scope["destination_ids"]]
    result = report(scope, observations)
    result["gateway_leads_outside_scope"] = [o for o in sources["observations"]
                                           if o["destination_id"] not in scope["destination_ids"]]
    payload = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(payload, encoding="utf-8")
    else:
        print(payload, end="")


if __name__ == "__main__":
    main()
