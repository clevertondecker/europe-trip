"""Historical DATA51–55 test inputs; isolate later append-only admissions."""
from copy import deepcopy
from rec08_economic_comparison_model import load_economic_sources
from data52_research_manifest import is_data52_admission

# Exact append-only DATA54 admissions; retain historical expectations.
DATA54_PAIRS = {("annecy", "wengen"), ("belfort", "lauterbrunnen"),
                ("wengen", "mulhouse"), ("wengen", "strasbourg"),
                ("wengen", "selestat"), ("wengen", "saint_louis"),
                ("trier", "interlaken"), ("baden_baden", "amsterdam"),
                ("baden_baden", "lauterbrunnen"), ("nancy", "lauterbrunnen"),
                ("lauterbrunnen", "colmar"), ("lauterbrunnen", "selestat"),
                ("lauterbrunnen", "saint_louis"), ("karlsruhe", "wengen"),
                ("dijon", "wengen"), ("offenburg", "lauterbrunnen"),
                ("baden_baden", "wengen"), ("selestat", "lauterbrunnen"),
                ("selestat", "wengen"), ("saint_louis", "wengen"), ("belfort", "wengen"), ("wengen", "metz"),
                ("wengen", "thionville"), ("lauterbrunnen", "thionville"),
                ("oeschinen", "thionville"),
                ("haguenau", "lauterbrunnen"),
                ("haguenau", "wengen"),
                ("saverne", "lauterbrunnen"),
                ("saverne", "wengen"),
                ("dijon", "lauterbrunnen"),
                ("lauterbrunnen", "haguenau"),
                ("wengen", "haguenau"),
                ("lauterbrunnen", "saverne"),
                ("wengen", "saverne"), ("thionville", "lauterbrunnen"),
                ("thionville", "wengen"), ("obernai", "selestat"), ("kehl", "lauterbrunnen"), ("kehl", "wengen"),
                ("offenburg", "wengen"), ("karlsruhe", "lauterbrunnen"),
                ("lauterbrunnen", "offenburg"), ("wengen", "offenburg")}


def without_data54(rows):
    return {key: row for key, row in rows.items() if key not in DATA54_PAIRS}


DATA55_PAIRS = {("saverne", "amsterdam"), ("haut_koenigsbourg", "selestat"),
                ("basel", "saverne"), ("belfort", "saverne"),
                ("amsterdam", "saverne"), ("saverne", "bruges_be"),
                ("amsterdam", "selestat"), ("bruges_be", "selestat"), ("bruges_be", "saverne"),
                ("oeschinen", "selestat"), ("oeschinen", "saverne"),
                ("selestat", "oeschinen"), ("saverne", "oeschinen"), ("riquewihr", "selestat"), ("riquewihr", "saverne"), ("vianden", "selestat"), ("vianden", "saverne"), ("haut_koenigsbourg", "saverne"), ("selestat", "vianden"), ("saverne", "vianden")}


def without_data55(rows):
    return {key: row for key, row in rows.items() if key not in DATA55_PAIRS}


def without_data56(rows):
    """Exclude only DATA56 registered compositions from historical checkpoints."""
    from rec06_data56_gtfs import CHAINS, composition_id
    from directed_outing_evidence_model import pair
    def admitted(key, row):
        original = (row["base_id"], row["destination_id"])
        return (original in CHAINS and pair(*key) == pair(*original)
                and row.get("composition_id") == composition_id(*original))
    return {key: row for key, row in rows.items() if not admitted(key, row)}


def without_data57(rows):
    """Exclude only registered DATA57 additions from frozen historical views."""
    from rec06_data57_gtfs import CHAINS, composition_id
    from directed_outing_evidence_model import pair
    def admitted(key, row):
        original = row["base_id"], row["destination_id"]
        return (original in CHAINS and pair(*key) == pair(*original)
                and row.get("composition_id") == composition_id(*original))
    return {key: row for key, row in rows.items() if not admitted(key, row)}


def without_data58(rows):
    """Exclude only registered DATA58 additions from frozen historical views."""
    from rec06_data58_gtfs import CHAINS, composition_id
    from rec06_data58_multimodal import CHAINS as MULTI, composition_id as multi_id
    from directed_outing_evidence_model import pair
    def admitted(key, row):
        original = row["base_id"], row["destination_id"]
        cid = row.get("composition_id")
        return (pair(*key) == pair(*original)
                and ((original in CHAINS and cid == composition_id(*original))
                     or (original in MULTI and cid == multi_id(*original))))
    return {key: row for key, row in rows.items() if not admitted(key, row)}


def without_data59(rows):
    """Exclude only registered DATA59 additions from frozen historical views."""
    from rec06_data59_gtfs import CHAINS, composition_id
    from rec06_data59_multimodal import CHAINS as MULTI, composition_id as multi_id
    from directed_outing_evidence_model import pair
    def admitted(key, row):
        original = row["base_id"], row["destination_id"]
        cid = row.get("composition_id")
        return (pair(*key) == pair(*original)
                and ((original in CHAINS and cid == composition_id(*original))
                     or (original in MULTI and cid == multi_id(*original))))
    return {key: row for key, row in rows.items() if not admitted(key, row)}


def without_data60(rows):
    """Exclude only registered DATA60 additions from frozen historical views."""
    from rec06_data60_gtfs import CHAINS, composition_id
    from directed_outing_evidence_model import pair
    def admitted(key, row):
        original = row["base_id"], row["destination_id"]
        return (original in CHAINS and pair(*key) == pair(*original)
                and row.get("composition_id") == composition_id(*original))
    return {key: row for key, row in rows.items() if not admitted(key, row)}


def without_data61(rows):
    """Exclude only registered DATA61 additions from frozen historical views."""
    from rec06_data61_gtfs import CHAINS, composition_id
    from directed_outing_evidence_model import pair
    def admitted(key, row):
        original = row["base_id"], row["destination_id"]
        return (original in CHAINS and pair(*key) == pair(*original)
                and row.get("composition_id") == composition_id(*original))
    return {key: row for key, row in rows.items() if not admitted(key, row)}


def without_data63(rows):
    """Only exact DATA63 admissions are outside the historical cohort."""
    from rec06_data63_gtfs import CHAINS, build_row
    from rec06_data63_nominal import CHAINS as NOMINAL, build_row as build_nominal
    from rec06_data62_direct import exact_equal
    from rec06_data63_multimodal import KEY, build_row as build_multimodal
    from directed_outing_evidence_model import pair
    def admitted(key,row):
        if key in CHAINS:
            return exact_equal(row,build_row(key))
        if key in NOMINAL:
            return exact_equal(row,build_nominal(key))
        return pair(*key)==pair(*KEY) and exact_equal(row,build_multimodal())
    return {key:row for key,row in rows.items() if not admitted(key,row)}


def without_data62(rows):
    """Isolate only registered DATA62 direct and composed admissions in historical checkpoints."""
    from rec06_data62_direct import is_admission
    from rec06_data62_gtfs import CHAINS, composition_id
    from directed_outing_evidence_model import pair
    def admitted(key, row):
        original = row["base_id"], row["destination_id"]
        return (pair(*key) == pair(*original)
                and (is_admission(row) or (original in CHAINS
                     and row.get("composition_id") == composition_id(*original))))
    return {key: row for key, row in rows.items() if not admitted(key, row)}


def data53_sources(research):
    sources = deepcopy(load_economic_sources(research))
    sources["rec06"]["by_pair"] = without_data54(without_data55(without_data56(without_data57(without_data58(without_data59(without_data60(without_data61(without_data62(without_data63(sources["rec06"]["by_pair"]))))))))))
    return sources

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
    sources = data53_sources(research)
    rows = sources["rec06"]["by_pair"]
    sources["rec06"]["by_pair"] = {k: v for k, v in rows.items() if k not in DATA53_PAIRS}
    return sources


def data51c1_sources(research):
    sources = data52_sources(research)
    sources["rec06"]["by_pair"] = without_data52(sources["rec06"]["by_pair"])
    return sources
