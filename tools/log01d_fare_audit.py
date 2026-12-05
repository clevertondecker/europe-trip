"""Reproduce the inventory using existing validated producers."""
from collections import Counter
from attractions_model import load_base_routes
from rail_evidence_unified_model import load_rail_evidence
from data26b1_fare_reference_model import load_fare_references
from data26b_rail_fare_evidence_model import load_rail_fares
from destination_identity import outing_destination_id
from log01d_fare_planning_model import _direction, regional_price_options


def measure():
    def key(a,b):
        return outing_destination_id(a),outing_destination_id(b)
    primary={key(r["base_id"],r["destination_id"]) for r in load_base_routes()["routes"]
             if (r.get("fare_eur_person_oneway") or 0)>0}
    fares=load_fare_references()
    calendar=[r for r in fares["references"] if _direction([r],[])["references"]]
    returns=[r for r in fares.get("return_references",[]) if _direction([r],[])["references"]]
    legacy=[r for r in load_rail_evidence()["observations"] if _direction([],[r])["references"]]
    calendar_pairs={key(r["origin_id"],r["destination_id"]) for r in calendar+returns}
    legacy_pairs={key(r["origin_id"],r["destination_id"]) for r in legacy}
    union=calendar_pairs|legacy_pairs
    quotes=load_rail_fares()
    return {"primary_pairs":len(primary),"calendar_rows":len(calendar),"return_rows":len(returns),
            "calendar_pairs":len(calendar_pairs),"legacy_rows":len(legacy),"legacy_pairs":len(legacy_pairs),
            "union_pairs":len(union),"overlap_primary":len(union&primary),
            "additional_pairs":len(union-primary),
            "bidirectional_relationships":sum((b,a) in union for a,b in union if a!=b)//2,
            "products":len(fares["regional_products"]),"priced_couple_products":len(regional_price_options(fares["regional_products"])),
            "quotes":len(quotes["records"]),"complete_roundtrip":quotes["complete_roundtrip"],
            "schedule_samples":len(quotes["schedule_samples"])}


if __name__=="__main__":
    import json
    print(json.dumps(measure(),indent=2,sort_keys=True))
