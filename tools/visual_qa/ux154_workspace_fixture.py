"""Synthetic workspace evidence; only real catalogue identifiers, no private data."""
def build_workspace_fixture():
    from tools.visual_qa.review_agenda_fixture import build_review_fixture, build_review_groups
    from attractions_model import load_attractions
    from itinerary_flow_model import destinations, selected_rows, upsert_choice, FRANCE_STAGE, UNASSIGNED
    from trip_plan_model import validate_plan
    plan,wishes=build_review_fixture()
    plan={**plan,"plan_id":"trip-ux154-dense-workspace"}
    catalog=load_attractions()
    existing={r["id"] for r in selected_rows(plan,catalog)}
    for dest in sorted(destinations(catalog),key=lambda row:row["id"]):
        if len(existing)>=18:
            break
        if dest["stage"]==FRANCE_STAGE and dest["id"] not in existing and dest["id"]!=plan["base_city"] and dest["attractions"]:
            plan=upsert_choice(plan,catalog,dest["id"],[dest["attractions"][0]["id"]],UNASSIGNED)
            existing.add(dest["id"])
    validate_plan(plan)
    assert len(selected_rows(plan,catalog))==18
    return plan,wishes,build_review_groups(plan)
