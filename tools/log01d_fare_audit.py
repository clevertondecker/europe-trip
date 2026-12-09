"""Reproduce inventory and actual REC08 fare coverage using validated producers."""
from collections import defaultdict, Counter
from pathlib import Path
import sys

if __name__=="__main__":
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from attractions_model import load_attractions, load_base_routes
from rail_evidence_unified_model import load_rail_evidence
from data26b1_fare_reference_model import load_fare_references
from data26b_rail_fare_evidence_model import load_rail_fares
from destination_identity import outing_destination_id
from log01d_fare_planning_model import _direction, regional_price_options, project_fare_planning


def measure():
    def key(a,b):
        return outing_destination_id(a),outing_destination_id(b)
    primary={key(r["base_id"],r["destination_id"]) for r in load_base_routes()["routes"]
             if (r.get("fare_eur_person_oneway") or 0)>0}
    fares=load_fare_references()
    calendar=[r for r in fares["references"] if _direction([r],[])["references"]]
    returns=[r for r in fares.get("return_references",[]) if _direction([r],[])["references"]]
    additional=[r for r in fares.get("additional_directional_references",[]) if _direction([r],[])["references"]]
    grouped=defaultdict(list)
    for row in load_rail_evidence(include_fare_provenance=True)["observations"]:
        if row.get("mode")=="rail" and row.get("fare_from_eur_person_oneway") is not None:
            grouped[key(row["origin_id"],row["destination_id"])].append(row)
    qualified={p:_direction([],rows) for p,rows in grouped.items()}
    calendar_pairs={key(r["origin_id"],r["destination_id"]) for r in calendar+returns+additional}
    legacy_pairs={p for p,r in qualified.items() if r["range_eur"] is not None}
    union=calendar_pairs|legacy_pairs
    quotes=load_rail_fares()
    return {"primary_pairs":len(primary),"calendar_rows":len(calendar),"return_rows":len(returns),
            "additional_directional_rows":len(additional),"calendar_pairs":len(calendar_pairs),"legacy_raw_rows":sum(map(len,grouped.values())),
            "legacy_qualified_references":sum(len(r["references"]) for r in qualified.values()),
            "legacy_rejected_rows":sum(len(r["rejected"]) for r in qualified.values()),
            "legacy_pairs":len(legacy_pairs),
            "union_pairs":len(union),"overlap_primary":len(union&primary),
            "additional_pairs":len(union-primary),
            "bidirectional_relationships":sum((b,a) in union for a,b in union if a!=b)//2,
            "products":len(fares["regional_products"]),"priced_couple_products":len(regional_price_options(fares["regional_products"])),
            "quotes":len(quotes["records"]),"complete_roundtrip":quotes["complete_roundtrip"],
            "schedule_samples":len(quotes["schedule_samples"])}


def measure_core():
    """One hypothetical visit per core destination, using production REC08."""
    from trip_plan_model import BASES
    from base_research_expanded_model import load_research
    from rec08_economic_comparison_model import project_economics, load_economic_sources
    bases=sorted(BASES)
    destinations=sorted({outing_destination_id(d["id"]) for d in load_attractions()["destinations"]})
    research=load_research(include_candidates=True)
    sources=load_economic_sources(research)
    counts=Counter()
    for offset in range(0,len(bases),5):
        p=project_economics(bases[offset:offset+5],destinations,research=research,sources=sources)
        result=project_fare_planning(p)
        for city in result["cities"].values():
            for v in city["visits"].values():
                counts["pairs"]+=1
                counts[v["status"]]+=1
                for direction in ("outbound","inbound"):
                    value=v[direction]
                    if value is not None:
                        counts[direction+"_priced"]+=int(value["range_eur"] is not None)
                        counts[direction+"_rejected_references"]+=len(value["rejected"])
    return {"bases":len(bases),"destinations":len(destinations),**dict(counts)}


def measure_rec12():
    """Actual REC08/LOG01D before/after on the unchanged anonymous REC12 basket."""
    from copy import deepcopy
    from rec08_economic_comparison_model import _rail, comparison_basket, _itinerary_rail_sources
    from log01d_fare_planning_model import common_fare_scope
    from tools.audit_rec12_recommendations import MUST, INTERESTED
    bases=("metz","mulhouse","strasbourg","colmar")
    basket=comparison_basket(list(MUST+INTERESTED))
    sources=_itinerary_rail_sources()
    def run(src):
        result=project_fare_planning({"base_ids":bases,"cities":{
            b:{"intercity":_rail(b,basket,{b},src)} for b in bases}})
        return {"counts":{b:dict(Counter(v["status"] for v in c["visits"].values()))
                          for b,c in result["cities"].items()},
                "common":common_fare_scope(result["cities"])}
    before=deepcopy(sources)
    before["fares"].pop("additional_directional_references",None)
    return {"bases":bases,"destination_ids":basket["destination_ids"],
            "before":run(before),"after":run(sources),
            "complete_2027_quotes":None,"official_plan_modified":False}


if __name__=="__main__":
    import json
    print(json.dumps({"inventory":measure(),"core":measure_core(),"rec12":measure_rec12()},indent=2,sort_keys=True))
