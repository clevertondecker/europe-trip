"""Single source of planning configuration and safe what-if comparisons.

All functions are pure. No Streamlit, Drive, authentication or persistence is
performed here; only a confirmed action may enter the canonical session API.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import date,timedelta
from trip_plan_model import BASES, PROFILES, MIN_TOTAL_DAYS, MAX_TOTAL_DAYS, validate_plan
from planning_store import change_plan

EDITABLE=("departure_date","total_days","italy_days","vacation_days","setup_days",
          "base_city","profile","budget_scenario","preferences",
          "mandatory_destinations","excluded_destinations")
TRIP_STYLES={"balanced":"Equilibrado","economy":"Econômico",
             "experience":"Lua de mel e experiências"}
BUDGET_LABELS={"60k":"R$ 60 mil","70k":"R$ 70 mil"}

# Older valid TripPlans can omit these fields. Keep legacy documents unchanged;
# defaults apply only while projecting/reviewing editable settings.
OPTIONAL_EDITABLE_DEFAULTS={"preferences":dict,
                            "mandatory_destinations":list,
                            "excluded_destinations":list}


def _editable_value(plan:dict,key:str):
    if key in plan:
        return deepcopy(plan[key])
    if key in OPTIONAL_EDITABLE_DEFAULTS:
        return OPTIONAL_EDITABLE_DEFAULTS[key]()
    # A missing required field is still an error; never fabricate it.
    raise KeyError(key)



def settings(plan:dict)->dict:
    """Supported plan fields only; never derive official state from widgets."""
    validate_plan(plan)
    return {key:_editable_value(plan,key) for key in EDITABLE}


def preview_settings(plan:dict,changes:dict)->dict:
    """Review the full delta; refuse unsupported official cities and bad dates."""
    if not changes or not set(changes)<=set(EDITABLE):
        raise ValueError("Configuração não permitida")
    proposed=deepcopy(plan)
    proposed.update(deepcopy(changes))
    if plan.get("italy_proposal") and proposed["italy_days"]!=plan["italy_days"]:
        raise ValueError("Altere a duração pela configuração de noites na etapa Itália")
    validate_plan(proposed)
    # Existing dated outings must remain inside their respective journey stages.
    departure=date.fromisoformat(proposed["departure_date"])
    italy_end=departure+timedelta(days=proposed["italy_days"])
    trip_end=departure+timedelta(days=proposed["total_days"])
    outside=[f"{day} ({dest})" for day,dest in sorted(proposed["assignments"].items())
             if not italy_end<=date.fromisoformat(day)<trip_end]
    if outside:
        raise ValueError("A nova duração colocaria passeios fora da temporada europeia: "+", ".join(outside))
    for item in proposed.get("flexible_visits",[]):
        exact=item.get("exact_date")
        if exact and not departure<=date.fromisoformat(exact)<italy_end:
            raise ValueError("A nova duração colocaria visitas italianas fora da etapa")
    # Run the same mutation validation now, before any confirmation.
    change_plan(plan,changes)
    # Compare against the model-approved defaults for optional legacy fields.
    # This avoids KeyError and phantom edits while preserving the original
    # document and its revision until a user confirms an actual change.
    delta={}
    for key in EDITABLE:
        current=_editable_value(plan,key)
        proposed_value=_editable_value(proposed,key)
        if proposed_value!=current:
            delta[key]={"current":current,"proposed":proposed_value}
    return {"original_revision":plan["revision"],
            "plan_id":plan["plan_id"],"changes":delta,
            "same_choice":not bool(delta),"proposed_plan":proposed,
            "untouched":["packages","assignments","flexible_visits",
                         "italy_proposal","accepted_recommendations",
                         "rejected_recommendations","source_versions"]}


def reviewed_changes(plan, preview, *, expected_changes=None):
    """Check plan identity, revision and the exact currently reviewed delta."""
    if (plan["plan_id"] != preview["plan_id"]
            or plan["revision"] != preview["original_revision"]):
        raise ValueError("O planejamento mudou; revise novamente")
    changes = {key: d["proposed"] for key, d in preview["changes"].items()}
    if expected_changes is not None and changes != expected_changes:
        raise ValueError("A alternativa mudou; revise novamente")
    if changes and preview_settings(plan, changes)["changes"] != preview["changes"]:
        raise ValueError("A revisão não corresponde ao plano atual")
    return deepcopy(changes)


def preference_options(plan, discovery):
    """Expose the global catalog, preserving existing persisted alias keys."""
    from destination_identity import outing_destination_id
    names = {outing_destination_id(d["id"]): (d["id"], d["name"])
             for d in discovery["destinations"]}
    for old in plan.get("mandatory_destinations", []) + plan.get("excluded_destinations", []):
        identity = outing_destination_id(old)
        names[identity] = (old, names.get(identity, (old, old + " (registrado anteriormente)"))[1])
    return {key: name for key, name in names.values()}


def preference_review(plan, destination_ids, *, scope_ids=None):
    """Explicit intent conflicts, not automatic adoption or exclusions."""
    from destination_identity import outing_destination_id
    included={outing_destination_id(key) for key in destination_ids}
    scope=None if scope_ids is None else {outing_destination_id(key) for key in scope_ids}
    def relevant(field):
        return {outing_destination_id(key) for key in plan.get(field,[])
                if scope is None or outing_destination_id(key) in scope}
    return {"avoided_included": sorted(included & relevant("excluded_destinations")),
            "priorities_missing": sorted(relevant("mandatory_destinations") - included)}


def approve_settings(plan:dict,preview:dict,*,confirmed:bool=False)->dict:
    if not confirmed:return deepcopy(plan)
    changes=reviewed_changes(plan,preview)
    return change_plan(plan,changes) if changes else deepcopy(plan)


def alternative_timing_conflicts(plan,alternative,*,groups=None,catalog=None):
    """Validate effective calendar, not the official duration/adoption policy.

    Shared by official what-if comparisons and wider read-only simulations.
    Neither dates nor groups are removed from the candidate.
    """
    from rec08_economic_comparison_model import housing_window
    if housing_window(plan)==housing_window(alternative):
        return []
    from calendar_model import calendar_plan
    from calendar_assignment_validation import validate_new_assignments
    try:
        calendar=calendar_plan(date.fromisoformat(alternative["departure_date"]),
            alternative["total_days"],alternative["italy_days"],
            alternative["vacation_days"],alternative["setup_days"])
    except ValueError as exc:
        return [str(exc)]
    conflicts=[]
    for day,dest in sorted(alternative["assignments"].items()):
        try:
            validate_new_assignments(alternative,{day:dest})
        except ValueError as exc:
            conflicts.append(f"{day} ({dest}): {exc}")
    italian_dates={row["date"] for row in calendar if row["stage"]=="Itália"}
    for visit in alternative.get("flexible_visits",[]):
        exact=visit.get("exact_date")
        if exact and exact not in italian_dates:
            conflicts.append(f"{visit['destination_id']} ({exact}): Data fora da etapa italiana")
    if groups is not None:
        from ux48_weekend_groups_model import validate_groups
        if catalog is None:
            from attractions_model import load_attractions
            catalog=load_attractions()
        # The original plan validates identity and selected visits. Only the
        # calendar differs; exploratory totals need not be persistable.
        kwargs=dict(check_checkout=True,calendar=calendar)
        try:
            validate_groups(groups,plan,catalog,**kwargs)
        except ValueError as exc:
            conflicts.append("Grupos de viagem: "+str(exc))
            for group in groups.get("groups",[]):
                try:
                    validate_groups({**groups,"groups":[group],"rest_weekends":[]},plan,catalog,**kwargs)
                except ValueError as group_error:
                    conflicts.append(f"{group['name']} ({group['start_date']}): {group_error}")
            for start in groups.get("rest_weekends",[]):
                try:
                    validate_groups({**groups,"groups":[],"rest_weekends":[start]},plan,catalog,**kwargs)
                except ValueError as rest_error:
                    conflicts.append(f"Descanso ({start}): {rest_error}")
    return conflicts


def compare_alternative(plan:dict,candidate:dict,*,groups=None,catalog=None)->dict:
    """Non-mutating what-if; bases not supported officially stay hypothetical."""
    permitted={"base_city","total_days","italy_days","profile","budget_scenario"}
    if not set(candidate)<=permitted:
        raise ValueError("Critério de comparação desconhecido")
    alternative=deepcopy(plan)
    alternative.update(candidate)
    # Research catalog includes bases that cannot yet become official.
    unsupported=alternative["base_city"] not in BASES
    for key in ("total_days","italy_days"):
        if type(alternative[key]) is not int:
            raise ValueError("Duração inválida")
    if not MIN_TOTAL_DAYS<=alternative["total_days"]<=MAX_TOTAL_DAYS or not 8<=alternative["italy_days"]<=15:
        raise ValueError("Duração hipotética fora dos limites estudados")
    if alternative["profile"] not in PROFILES or alternative["budget_scenario"] not in BUDGET_LABELS:
        raise ValueError("Premissa hipotética inválida")
    if unsupported:
        if not isinstance(alternative["base_city"],str):
            raise ValueError("Base inválida")
        alternative["base_city"]="mulhouse" # validate unrelated fields only
    requires_italy_review=bool(plan.get("italy_proposal") and
                              alternative["italy_days"]!=plan["italy_days"])
    if requires_italy_review:
        # A hypothetical duration is not a new overnight distribution.
        alternative["italy_proposal"]=None
    try:
        validate_plan(alternative)
    except ValueError as exc:
        if str(exc)!="Data fora da etapa italiana" or alternative["italy_days"]==plan["italy_days"]:
            raise
        # Validate the rest of the structure without discarding returned choices.
        checked=deepcopy(alternative)
        for visit in checked.get("flexible_visits",[]):
            visit.pop("exact_date",None)
        validate_plan(checked)
    conflicts=alternative_timing_conflicts(plan,alternative,groups=groups,catalog=catalog)
    alternative["base_city"]=candidate.get("base_city",plan["base_city"])
    differences={key:(plan[key],alternative[key]) for key in permitted
                 if plan[key]!=alternative[key]}
    return {"official":deepcopy(plan),"alternative":alternative,
            "differences":differences,
            "unchanged":["passeios escolhidos","datas e períodos planejados",
                         ("proposta italiana oficial preservada; alternativa sem distribuição" if requires_italy_review else "propostas italianas"),"reservas (não confirmadas)",
                         "fontes e decisões do Drive"],
            "official_base_supported":not unsupported,
            "can_apply_official":not unsupported and not requires_italy_review and not conflicts,
            "timing_conflicts":conflicts,
            "requires_italy_review":requires_italy_review,
            "not_quoted":["hospedagem de 2027","transporte entre etapas",
                          "viagens e bilhetes sem pesquisa equivalente"]}


def resume_target(plan:dict)->dict:
    """Reconstruct useful continuation from recovered persisted plan, no tracking."""
    visits=plan.get("flexible_visits",[])
    if visits:
        last=visits[-1]
        return {"area":"Meu roteiro","task":"Meu planejamento",
                "stage":last["stage"],"destination_id":last["destination_id"],
                "why":"Continuar pelas escolhas recuperadas"}
    if plan["packages"]:
        last=next(reversed(plan["packages"]))
        return {"area":"Meu roteiro","task":"Meu planejamento",
                "stage":"França","destination_id":last,
                "why":"Retomar os passeios do roteiro"}
    return {"area":"Meu roteiro","task":"Meu planejamento",
            "stage":"Itália","destination_id":None,
            "why":"Começar pelos lugares da lua de mel"}


def breadcrumb(stage:str|None=None,city:str|None=None)->tuple[str,...]:
    parts=["Meu roteiro","Meu planejamento"]
    if stage:
        parts.append("Temporada europeia" if stage=="França" else stage)
    if city:
        parts.append(city)
    return tuple(parts)
