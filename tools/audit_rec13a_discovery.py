"""REC13A before/after discovery audit using the same real recommendation."""
import argparse
import json
from base_recommendation_model import recommend_bases
from base_research_expanded_model import load_research
from rec06_base_research_model import current_projection_options
from rec13a_discovery_model import project_discovery
from tools.audit_data51a_decision_readiness import public_scope
from trip01_supplemental_discovery import build_exploration_discovery

def run(*, paris_mandatory=False):
    discovery = build_exploration_discovery()
    interests, scope = public_scope(discovery, paris_mandatory)
    result = recommend_bases(interests, scope, discovery=discovery,
                             research=load_research(include_candidates=True),
                             projection_options=current_projection_options())
    return {"scope": "anonymous_public_REC12", "priorities": dict(scope["snapshot"]["items"]),
            "paris_mandatory": paris_mandatory, **project_discovery(result)}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paris-mandatory", action="store_true")
    args = parser.parse_args()
    print(json.dumps(run(paris_mandatory=args.paris_mandatory), ensure_ascii=False, sort_keys=True))

if __name__ == "__main__":
    main()
