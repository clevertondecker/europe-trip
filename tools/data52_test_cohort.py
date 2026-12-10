"""Historical DATA51 test input; isolate only the exact DATA52 admissions."""
from copy import deepcopy
from rec08_economic_comparison_model import load_economic_sources
from data52_research_manifest import is_data52_admission

def without_data52(rows):
    return {key: row for key, row in rows.items() if not is_data52_admission(row)}

def data51c1_sources(research):
    sources = deepcopy(load_economic_sources(research))
    # Keep the DATA51 historical fixture frozen, excluding only the six
    # exact new directional DATA53 rows, not all rows for these destinations.
    rows = without_data52(sources["rec06"]["by_pair"])
    data53_pairs = {("colmar", "wengen"), ("metz", "lauterbrunnen"),
                    ("colmar", "bruges_be"), ("metz", "bruges_be"),
                    ("mulhouse", "oeschinen"), ("strasbourg", "oeschinen")}
    sources["rec06"]["by_pair"] = {k: v for k, v in rows.items() if k not in data53_pairs}
    return sources
