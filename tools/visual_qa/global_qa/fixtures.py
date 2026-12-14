"""Deterministic in-memory fixtures constructed through canonical models.

No financial values, transport evidence, booking or official data are synthesized.
"""
FIXTURES=("filled","empty","partial","grouped","dense","financial","quote-linked","review-agenda")
WISHES=("paris","colmar","basel","strasbourg","obernai","wengen","interlaken")
# A controlled 16-destination European scope resembling the reported screen.
DENSE_WISHES=(*WISHES,"lauterbrunnen","freiburg","nancy","metz","lille","luxembourg","brussels","bruges","riquewihr")

def build_fixture(name):
    from trip_plan_model import new_plan, validate_plan
    from trip01_supplemental_discovery import build_trip_discovery
    from ux502_destination_interests_model import empty_interests, set_interest
    from itinerary_flow_model import ITALY_STAGE, FRANCE_STAGE, destinations, upsert_choice, UNASSIGNED, schedule_italy_day
    from attractions_model import load_attractions
    from destination_identity import outing_destination_id
    if name not in FIXTURES:
        raise ValueError("Unknown QA fixture")
    if name=="quote-linked":
        # Synthetic research fixture only; no actual private account.
        plan={**new_plan(base="selestat"),"departure_date":"2027-09-08","italy_days":15,"total_days":65}
        plan["plan_id"]="trip-qa02-quote-linked"
        plan=upsert_choice(plan,load_attractions(),"basel",["basel_munster"],UNASSIGNED)
        plan["assignments"]={"2027-10-09":"basel"}
        validate_plan(plan)
        return plan,empty_interests()
    plan=new_plan()
    plan["plan_id"]="trip-qa02-"+name
    wishes=empty_interests()
    if name=="empty":
        validate_plan(plan)
        return plan,wishes
    discovery=build_trip_discovery()
    ids={outing_destination_id(d["id"]):d["id"] for d in discovery["destinations"]}
    for dest in DENSE_WISHES if name=="dense" else WISHES:
        mandatory={"paris","wengen","obernai","lauterbrunnen"} if name=="dense" else {"paris","wengen"}
        wishes=set_interest(wishes,ids[outing_destination_id(dest)],
                            "must_visit" if dest in mandatory else "interested",discovery)
    catalog=load_attractions()
    choices=destinations(catalog)
    # Two real catalog destinations per stage; prefer recognisable city IDs
    # but never invent an attraction, visit date or catalog identity.
    for stage,preferred,period in (
        (ITALY_STAGE,("italy_rome","italy_amalfi","rome","amalfi"),"Férias na Itália"),
        (FRANCE_STAGE,("colmar","paris","basel"),"Fim de semana a definir"),
    ):
        eligible=[d for d in choices if d["stage"]==stage and d["attractions"] and outing_destination_id(d["id"]) in ids]
        eligible.sort(key=lambda d:(preferred.index(d["id"]) if d["id"] in preferred else len(preferred),d["id"]))
        if len({outing_destination_id(d["id"]) for d in eligible})<2:
            raise RuntimeError("Fixture needs at least two catalog destinations for stage: "+stage)
        seen=set()
        for d in eligible:
            identity=outing_destination_id(d["id"])
            if identity in seen: continue
            seen.add(identity)
            plan=upsert_choice(plan,catalog,d["id"],[d["attractions"][0]["id"]],
                               period if len(seen)==1 else UNASSIGNED)
            if identity not in {outing_destination_id(w["destination_id"]) for w in wishes["items"]}:
                wishes=set_interest(wishes,ids[identity],"interested",discovery)
            if len(seen)==(10 if name=="review-agenda" and stage==FRANCE_STAGE else 2):
                break
        if name=="review-agenda" and stage==FRANCE_STAGE and len(seen)<=8:
            raise RuntimeError("Review agenda fixture must exercise pagination")
    if name=="review-agenda":
        from datetime import date, timedelta
        from itinerary_flow_model import selected_rows
        # Give the first already selected Italian visit a synthetic, valid
        # exact date. Keep the other visit flexible/undated.
        dated=next(row for row in selected_rows(plan,catalog)
                   if row["stage"]==ITALY_STAGE and row["period"]!=UNASSIGNED)
        day=(date.fromisoformat(plan["departure_date"])+timedelta(days=1)).isoformat()
        plan=schedule_italy_day(plan,catalog,dated["id"],day)
    if name=="financial":
        from italy_honeymoon_model import load_honeymoon, flexible_proposal_snapshot
        plan["italy_proposal"]=flexible_proposal_snapshot(load_honeymoon(),"balanced",
            rome_nights=4,coast_nights=5,naples_nights=0,coast_base="minori",reset_editorial=True)
    validate_plan(plan)
    return plan,wishes


def build_group_fixture(plan):
    """One synthetic overnight study group; no booking or external write."""
    from attractions_model import load_attractions
    from itinerary_flow_model import selected_rows, FRANCE_STAGE
    from ux48_weekend_groups_model import empty_groups, eligible_weekends, create_group, validate_groups
    catalog=load_attractions()
    ids=[row["id"] for row in selected_rows(plan,catalog) if row["stage"]==FRANCE_STAGE]
    if len(ids)!=2:
        raise RuntimeError("Expected two European visits for grouped fixture")
    draft=empty_groups(plan)
    choices=eligible_weekends(draft,plan,catalog,destinations=ids,nights=1)
    first=next((row["start"] for row in choices if row["eligible"]),None)
    if first is None:
        raise RuntimeError("No eligible weekend for grouped fixture")
    draft=create_group(draft,plan,catalog,name="Escapada de fim de semana · QA",
                       destinations=ids,start_date=first,nights=1)
    # Stable identifier for visual evidence across repeated runs.
    draft["groups"][0]["id"]="weekend-qa02-group"
    return validate_groups(draft,plan,catalog)
