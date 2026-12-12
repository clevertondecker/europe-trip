"""Isolated synthetic UX139 fixture, never used for production travel."""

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
    preferred=("strasbourg","basel","obernai","freiburg","nancy","metz","luxembourg")
    european=[d for d in choices.values() if d["stage"]==FRANCE_STAGE and d["attractions"] and d["id"]!="colmar"]
    european.sort(key=lambda d:(preferred.index(d["id"]) if d["id"] in preferred else len(preferred),d["id"]))
    for d in european[:9]:
        plan=upsert_choice(plan,catalog,d["id"],[d["attractions"][0]["id"]],UNASSIGNED)
    from itinerary_flow_model import adopt_italy_starter
    plan=adopt_italy_starter(plan,catalog,"balanced",confirmed=True,
        configuration={"rome_nights":6,"coast_nights":7,"naples_nights":1,
                       "coast_base":"maiori","reset_editorial":True,
                       "itinerary_place_ids":["italy_rome","italy_amalfi","italy_minori","italy_maiori","italy_naples"]},
        new_visit_destinations=[])
    validate_plan(plan)
    return plan,empty_interests()


def build_review_groups(plan):
    from attractions_model import load_attractions
    from ux48_weekend_groups_model import empty_groups, eligible_weekends, create_group, validate_groups
    catalog=load_attractions()
    draft=empty_groups(plan)
    ids=["strasbourg","basel"]
    from itinerary_flow_model import selected_rows, FRANCE_STAGE
    selected={r["id"] for r in selected_rows(plan,catalog) if r["stage"]==FRANCE_STAGE}
    if not set(ids)<=selected:
        raise RuntimeError("Review group destinations must be selected: "+str(selected))
    options=eligible_weekends(draft,plan,catalog,destinations=ids,nights=1)
    first=next((r["start"] for r in options if r["eligible"]),None)
    if first is None:
        raise RuntimeError("No valid review group weekend: "+str(options))
    draft=create_group(draft,plan,catalog,name="Viagem em grupo · QA",destinations=ids,start_date=first,nights=1)
    draft["groups"][0]["id"]="weekend-ux139-review"
    return validate_groups(draft,plan,catalog)
