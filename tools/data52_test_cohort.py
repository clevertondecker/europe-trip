"""Historical DATA51 test input; isolate only the exact DATA52 admissions."""
from copy import deepcopy
from rec08_economic_comparison_model import load_economic_sources
from data52_research_manifest import is_data52_admission

def without_data52(rows):
    return {key: row for key, row in rows.items() if not is_data52_admission(row)}

DATA53_PAIRS = {("colmar", "wengen"), ("metz", "lauterbrunnen"),
                ("colmar", "bruges_be"), ("metz", "bruges_be"),
                ("mulhouse", "oeschinen"), ("strasbourg", "oeschinen"),
                ("colmar", "oeschinen"), ("metz", "oeschinen"),
                ("oeschinen", "mulhouse"), ("oeschinen", "colmar"),
                ("oeschinen", "strasbourg"), ("oeschinen", "metz"),
                ("wengen", "colmar"), ("lauterbrunnen", "metz"),
                ("bruges_be", "colmar"), ("bruges_be", "metz")}


def data52_sources(research):
    sources = deepcopy(load_economic_sources(research))
    rows = sources["rec06"]["by_pair"]
    sources["rec06"]["by_pair"] = {k: v for k, v in rows.items() if k not in DATA53_PAIRS}
    return sources


def data51c1_sources(research):
    sources = data52_sources(research)
    sources["rec06"]["by_pair"] = without_data52(sources["rec06"]["by_pair"])
    return sources
