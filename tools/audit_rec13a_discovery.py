"""REC13A before/after discovery audit using the same real recommendation."""
import argparse
import json
from base_recommendation_model import recommend_bases
from base_research_expanded_model import load_research
from rec06_base_research_model import current_projection_options
from rec13a_discovery_model import project_discovery, research_summary, VISIBLE_GROUPS
from comparison_destinations_model import ComparisonDestinations, PLANNED
from recommendation_scope_model import confirm_scope
from pathlib import Path
from tools.audit_data51a_decision_readiness import public_scope
from trip01_supplemental_discovery import build_exploration_discovery

def explicit_scope(items, discovery):
    """List of exact European IDs and effective priorities; no stored plan."""
    valid = {d["id"] for d in discovery["destinations"]}
    if not isinstance(items, list) or not items or len(items) > len(valid):
        raise ValueError("Expected nonempty JSON list of destination_id / priority")
    seen = set()
    entries = []
    for item in items:
        if not isinstance(item, dict) or set(item) != {"destination_id", "priority"}:
            raise ValueError("Invalid scope item")
        d, p = item["destination_id"], item["priority"]
        if (not isinstance(d, str) or d not in valid or d in seen
                or p not in ("must_visit", "interested", "maybe", PLANNED)):
            raise ValueError("Invalid or repeated destination/priority")
        seen.add(d)
        entries.append((d, p, None if p == PLANNED else p, p == PLANNED))
    interests = ComparisonDestinations("rec13a-local", 0, tuple(sorted(entries)), ())
    return interests, confirm_scope(interests, sorted(seen), discovery)


def run(*, paris_mandatory=False, items=None):
    discovery = build_exploration_discovery()
    if items is not None and paris_mandatory:
        raise ValueError("Use explicit priorities with --scope-json")
    interests, scope = (explicit_scope(items, discovery) if items is not None
                        else public_scope(discovery, paris_mandatory))
    result = recommend_bases(interests, scope, discovery=discovery,
                             research=load_research(include_candidates=True),
                             projection_options=current_projection_options())
    projection = project_discovery(result)
    return {"scope": "explicit_local" if items is not None else "anonymous_public_REC12",
            "priorities": dict(scope["snapshot"]["items"]),
            "paris_mandatory": paris_mandatory, **projection,
            "outbound_research_summary": research_summary(projection),
            "research_by_group": {g: research_summary(projection, (g,)) for g in VISIBLE_GROUPS}}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    scope_args = parser.add_mutually_exclusive_group()
    scope_args.add_argument("--paris-mandatory", action="store_true")
    scope_args.add_argument("--scope-json", type=Path)
    args = parser.parse_args()
    items = json.loads(args.scope_json.read_text(encoding="utf-8")) if args.scope_json else None
    print(json.dumps(run(paris_mandatory=args.paris_mandatory, items=items), ensure_ascii=False, sort_keys=True))

if __name__ == "__main__":
    main()
