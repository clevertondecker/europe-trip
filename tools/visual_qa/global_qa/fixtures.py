"""Deterministic in-memory fixtures constructed through canonical models.

No financial values, transport evidence, booking or official data are synthesized.
"""
FIXTURES=("filled","empty","partial","grouped","dense","review")
WISHES=("paris","colmar","basel","strasbourg","obernai","wengen","interlaken")
# A controlled 16-destination European scope resembling the reported screen.
DENSE_WISHES=(*WISHES,"lauterbrunnen","freiburg","nancy","metz","lille","luxembourg","brussels","bruges","riquewihr")

def build_fixture(name):
    from trip_plan_model import new_plan, validate_plan
    from trip01_supplemental_discovery import build_trip_discovery
    from ux502_destination_interests_model import empty_interests, set_interest
    from itinerary_flow_model import ITALY_STAGE, FRANCE_STAGE, destinations, upsert_choice, UNASSIGNED
    from attractions_model import load_attractions
    from destination_identity import outing_destination_id
    if name not in FIXTURES:
        raise ValueError("Unknown QA fixture")
    if name=="review":
        return build_review_fixture()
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
            if len(seen)==2: break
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


def build_review_fixture():
    """Synthetic 15+50 Colmar review, using only real catalog experiences."""
    from trip_plan_model import new_plan, validate_plan
    from itinerary_flow_model import destinations, upsert_choice, schedule_italy_day, ITALY_STAGE, FRANCE_STAGE, UNASSIGNED
    from attractions_model import load_attractions
    from ux502_destination_interests_model import empty_interests
    plan=new_plan(base="colmar")
    plan.update(plan_id="trip-ux139-review",total_days=65,italy_days=15)
    validate_plan(plan)
    catalog=load_attractions()
    choices={d["id"]:d for d in destinations(catalog)}
    for key,period,day in (
        ("italy_rome","Durante Roma","2027-09-11"),
        ("italy_amalfi","Durante a Costa Amalfitana","2027-09-17"),
        ("italy_minori","Durante a Costa Amalfitana","2027-09-18"),
        ("italy_maiori","Durante a Costa Amalfitana",None),
        ("italy_naples",UNASSIGNED,None),
    ):
        plan=upsert_choice(plan,catalog,key,[a["id"] for a in choices[key]["attractions"][:2]],period)
        if day:
            plan=schedule_italy_day(plan,catalog,key,day)
    preferred=("paris","strasbourg","basel","obernai","freiburg","nancy","metz","lille","luxembourg")
    european=[d for d in choices.values() if d["stage"]==FRANCE_STAGE and d["attractions"] and d["id"]!="colmar"]
    european.sort(key=lambda d:(preferred.index(d["id"]) if d["id"] in preferred else len(preferred),d["id"]))
    for d in european[:9]:
        plan=upsert_choice(plan,catalog,d["id"],[d["attractions"][0]["id"]],UNASSIGNED)
    validate_plan(plan)
    return plan,empty_interests()


def build_review_groups(plan):
    from attractions_model import load_attractions
    from ux48_weekend_groups_model import empty_groups, eligible_weekends, create_group, validate_groups
    catalog=load_attractions()
    draft=empty_groups(plan)
    ids=["paris","strasbourg"]
    first=next(r["start"] for r in eligible_weekends(draft,plan,catalog,destinations=ids,nights=1) if r["eligible"])
    draft=create_group(draft,plan,catalog,name="Viagem em grupo · QA",destinations=ids,start_date=first,nights=1)
    draft["groups"][0]["id"]="weekend-ux139-review"
    return validate_groups(draft,plan,catalog)
