"""BASE04D: evaluation scope, separate from plan and financial capabilities.

Reuse the reviewed BASE04B profiles and REC06 registry. Never admit raw
candidate samples, change the global research/plan catalogs or infer adoption.
"""
from copy import deepcopy

from base04b_research_comparison_model import (
    CANDIDATES, research_catalog, _qualified_candidate_overlay,
)
from rec06_base_research_model import load_rec06


def evaluation_catalog(research=None):
    """Extend the existing research catalog, without mutating its source."""
    return research_catalog(research)


def evaluation_projection_options(options=None):
    """Merge only reviewed directed records into the explicit evaluation overlay.

    Preserve other projection options and caller-owned data. Identical records
    are idempotent; conflicting records are errors rather than silent overwrites.
    This helper is intentionally not used by global REC06 loaders.
    """
    result = dict(options or {})
    overlay = result.get("rec06_overlay")
    overlay = deepcopy(overlay) if overlay is not None else load_rec06()
    from rec06_base04e_weekly import candidate_research
    additions = dict(_qualified_candidate_overlay()["by_pair"])
    weekly = candidate_research()["by_pair"]
    if set(additions) & set(weekly):
        raise ValueError("BASE04E cannot overwrite existing candidate evidence")
    additions.update(weekly)
    for key, row in additions.items():
        if key in overlay["by_pair"] and overlay["by_pair"][key] != row:
            raise ValueError("Conflicting BASE04D reviewed evidence")
        overlay["by_pair"][key] = deepcopy(row)
    result["rec06_overlay"] = overlay
    return result


def evaluation_capabilities(*, options=None, research=None):
    """Eligibility to evaluate, not a favorable REC10 recommendation.

    The normal REC04 capability contract remains unchanged for scenario,
    profile handoffs and adoption. Evaluation callers opt into this projection.
    """
    from rec04_candidate_capabilities import candidate_capabilities
    caps = candidate_capabilities(options=options, research=research,
                                  include_base04b_research=True)
    for base in CANDIDATES:
        caps[base]["recommendable"] = True
    return caps
