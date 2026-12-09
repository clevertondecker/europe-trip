"""Read-only projection of ITA01 lodging and editorial days, not a calendar writer."""
from copy import deepcopy
from datetime import date
from html import escape

import streamlit as st

from itinerary_flow_model import ITALY_STAGE, UNASSIGNED, get_choice, selected_rows_for_stage


def project_italy_timeline(snapshot, plan, catalog, *, suggestion=None, discarded_ids=()):
    """Group relative days by nights; never derive visit IDs from editorial text.

    Exact dates belong to selected_rows_for_stage. Only associate them with
    relative days when the displayed snapshot is the adopted one; a different
    draft cannot reinterpret the official dates or silently move visits.
    """
    stays = [("italy_rome", snapshot["rome_nights"]),
             ("italy_" + snapshot["coast_base_proposed"], snapshot["coast_nights"])]
    if snapshot["naples_nights"]:
        stays.append(("italy_naples", snapshot["naples_nights"]))
    names = {key: get_choice(catalog, key)["name"] for key, _ in stays}
    total = sum(nights for _, nights in stays)
    if total + 1 != snapshot["days"] or len(snapshot["days_detail"]) != total + 1:
        raise ValueError("Distribuição e programa italiano incompatíveis")
    adopted = snapshot == plan.get("italy_proposal") and snapshot["days"] == plan["italy_days"]
    from italy_personalization_model import project_structured_program
    program,assignments=project_structured_program(snapshot,suggestion,catalog,plan.get("flexible_visits",[]),
                                                  plan["departure_date"],discarded_ids=discarded_ids)
    by_day={a["day"]:a for a in assignments}
    departure = date.fromisoformat(plan["departure_date"])
    visits_by_day = {}
    other_visits = []
    for visit in selected_rows_for_stage(plan, catalog, ITALY_STAGE):
        names_by_id = {a["id"]: a["name"] for a in get_choice(catalog, visit["id"])["attractions"]}
        row = {**visit, "attraction_names": [names_by_id[a] for a in visit["attractions"] if a in names_by_id]}
        if adopted and visit["exact_dates"]:
            day = (date.fromisoformat(visit["exact_dates"][0]) - departure).days + 1
            if 1 <= day <= snapshot["days"]:
                visits_by_day.setdefault(day, []).append(row)
                continue
        other_visits.append(row)

    def day_row(number, kind, overnight):
        title, place, activities, intensity, mode, attention = program[number-1]
        return {"number": number, "kind": kind, "overnight": overnight,
                "title": title, "editorial_place": place, "activities": activities,
                "intensity": intensity, "mode": mode, "attention": attention,
                "official_visits": visits_by_day.get(number, []), "suggestion":by_day.get(number)}

    groups = []
    number = 1
    previous = None
    for key, nights in stays:
        rows = []
        for offset in range(nights):
            title = program[number-1][0]
            kind = ("arrival" if number == 1 else
                    "transfer" if offset == 0 else
                    "free" if title == "Dia livre" else "visit")
            row = day_row(number, kind, names[key])
            if kind == "transfer":
                row["from"] = previous
            rows.append(row)
            number += 1
        groups.append({"id": key, "name": names[key], "nights": nights, "days": rows})
        previous = names[key]
    return {"adopted": adopted, "groups": groups, "departure": day_row(number, "departure", None),
            "other_visits": other_visits, "days": snapshot["days"], "nights": total,
            "program":program}


INTENSITY = {"low": "leve", "medium": "moderado", "high": "alto"}
MODES = {"leonardo": "Trem aeroportuário (referência)", "walk": "A pé",
         "metro_walk": "Metrô e caminhada", "rail": "Trem",
         "rail_bus_or_ferry": "Trem e ônibus ou ferry", "ferry_bus": "Ferry e ônibus",
         "ferry_or_bus": "Ferry ou ônibus", "bus_or_ferry": "Ônibus ou ferry",
         "optional_ferry": "Ferry opcional", "walk_or_optional_ferry": "A pé ou ferry opcional",
         "train_or_ferry": "Trem ou ferry", "road_or_bus": "Transporte terrestre",
         "alibus": "Ônibus aeroportuário (referência)", "a definir": "A definir"}
ATTENTION = {"flex": "Flexível", "reservation": "Verificar ingressos e horários",
             "weather": "Condições e retorno a confirmar", "logistics": "Logística a verificar",
             "flight": "Conexão de saída a confirmar"}


def _official_visit(visit):
    from ux_planning_journey_ui import request_planning

    timing = ", ".join(visit["exact_dates"]) or (
        visit["period"] if visit["period"] != UNASSIGNED else "Data e período a definir")
    st.markdown("**Visita do roteiro: " + visit["name"] + "**")
    st.caption(timing + " · " + (" · ".join(visit["attraction_names"]) or "Atrações a escolher"))
    st.button("Organizar " + visit["name"], key="ita05d_edit_visit_" + visit["id"],
              on_click=request_planning,
              args=(st.session_state, "organize", ITALY_STAGE),
              kwargs={"destination": visit["id"]})


def render_stay_strip(stays):
    """A compact proportion bar with a text legend; no narrow text columns."""
    colors=("#b79573","#31938d","#8090a1")
    total=sum(n for _,n in stays)
    if total<=0:
        return
    label=" · ".join(f"{name}: {n} {'noite' if n==1 else 'noites'}" for name,n in stays)
    pieces="".join(
        f'<div style="flex:{n} 1 0;min-width:0;background:{colors[i]};height:9px;border-radius:3px"></div>'
        for i,(_,n) in enumerate(stays))
    st.markdown(f'<div role="img" aria-label="{escape(label,quote=True)}" '
                f'style="display:flex;gap:3px;width:100%;margin:4px 0">{pieces}</div>',
                unsafe_allow_html=True)
    st.caption(label)


def _edit_day_structure(row, snapshot, plan, catalog, suggestion, editor_key, discarded_ids):
    """Edit the current draft only, using the existing destination catalog.

    Existing saved visits are edited in the organizer. A changed outing
    invalidates its old logistic evidence and has to be reviewed anew.
    """
    from italy_personalization_model import edit_suggested_day,_assignment_activities,personal_note,with_personal_note,matching_assignments
    number=row["number"]
    current=row["suggestion"]
    official={v["destination_id"] for v in plan.get("flexible_visits",[]) if v["stage"]==ITALY_STAGE}
    start=date.fromisoformat(plan["departure_date"])
    occupied=any(v["stage"]==ITALY_STAGE and v.get("exact_date") and
                 (date.fromisoformat(v["exact_date"])-start).days+1==number
                 for v in plan.get("flexible_visits",[]))
    if occupied:
        st.caption("Já há uma visita com data neste dia. Organize-a no roteiro salvo.")
        return None
    rome_end=snapshot["rome_nights"]
    coast_end=rome_end+snapshot["coast_nights"]
    allowed=[key for key in snapshot["itinerary_place_ids"] if key not in discarded_ids
             and (key=="italy_rome" if number<=rome_end else
                  key=="italy_naples" if number>coast_end else
                  key not in ("italy_rome","italy_naples"))]
    # Match the same Rome exception used by the validated projection:
    # different unscheduled experiences may be suggested on another day.
    dated={v["destination_id"]:v for v in plan.get("flexible_visits",[])
           if v["stage"]==ITALY_STAGE and v.get("exact_date")}
    allowed=[key for key in allowed if key not in dated or
             (key=="italy_rome" and any(a["id"] not in dated[key]["attractions"]
                                      for a in get_choice(catalog,key)["attractions"]))]
    ids=[key for key in (current["destination_ids"] if current else []) if key in allowed]
    activity_map=_assignment_activities(current) if current else {}
    from hashlib import sha256
    import json
    scope=sha256(json.dumps([allowed,ids,activity_map],sort_keys=True).encode()).hexdigest()[:10]
    prefix=f"ita01_editor_{editor_key}_{number}_{scope}_structure_"
    # Key scopes to the structural choice, not the text of personal notes.
    kind=st.radio("Tipo de dia",["Passeio","Dia livre"],index=0 if ids else 1,
                  horizontal=True,key=prefix+"kind")
    selected=[]
    chosen={}
    if kind=="Passeio":
        labels={key:get_choice(catalog,key)["name"] for key in allowed}
        selected=st.multiselect("Destinos do dia",allowed,default=ids,
                                format_func=lambda x:labels[x],key=prefix+"destinations",placeholder="Escolha os destinos")
        for key in selected:
            attractions={a["id"]:a["name"] for a in get_choice(catalog,key)["attractions"]
                         if key not in dated or a["id"] not in dated[key]["attractions"]}
            if key in official:
                st.caption(labels[key]+": altere as atrações salvas em Meu roteiro. Este ajuste é apenas uma sugestão.")
            selected_activities=st.multiselect("Experiências · "+labels[key],list(attractions),
                                default=[a for a in activity_map.get(key,[]) if a in attractions],
                                format_func=lambda x:attractions[x],max_selections=5,key=prefix+key,
                                placeholder="Escolha as experiências")
            chosen[key]=selected_activities
    if not st.button("Concluir edição do passeio",key=prefix+"save",
                     disabled=kind=="Passeio" and not selected):
        return None
    original=deepcopy(snapshot["days_detail"][number-1])
    if kind=="Dia livre":
        updated=["Dia livre",original[1],"Descanso, praia ou experiências à escolha.","low","a definir","flex"]
    else:
        # Explicit selections, not NLP over the previous editorial description.
        names=[get_choice(catalog,key)["name"] for key in selected]
        named=[]
        for key in selected:
            named.extend(a["name"] for a in get_choice(catalog,key)["attractions"] if a["id"] in chosen.get(key,[]))
        updated=[" e ".join(names),original[1],"; ".join(named) or "Experiências a escolher.",
                 "medium","a definir","logistics"]
    # Keep a manually written note when editing structured choices.
    # A previous note may refer to an old destination; mark it for review.
    note=personal_note(original,suggestion["days_detail"][number-1])
    if note:
        updated[2]=with_personal_note(updated[2],note)
    proposed=edit_suggested_day(suggestion,number,updated,selected,chosen)
    candidate=deepcopy(snapshot)
    candidate["days_detail"][number-1]=updated
    valid=matching_assignments(candidate,proposed,plan.get("flexible_visits",[]),plan["departure_date"],
                               discarded_ids=discarded_ids)
    for key in selected:
        combined={a for item in valid for a in _assignment_activities(item).get(key,[])}
        if len(combined)>5:
            st.warning("Cada destino admite até cinco atrações. Revise as experiências nos outros dias.")
            return None
    suggestion.clear()
    suggestion.update(proposed)
    st.session_state["ita05c_day_structure_changed"]=True
    # These two widgets have not been instantiated on this run.
    for suffix in ("title","activities"):
        st.session_state.pop(f"ita01_editor_{editor_key}_{number}_{suffix}",None)
    return updated


def render_italy_timeline(snapshot, plan, catalog, *, editor_key=None,
                          suggestion=None, discarded_ids=frozenset(), show_distribution=True):
    """Render and optionally edit the same existing editorial rows in place.

    Returns only the editorial rows. No write to TripPlan or calendar here.
    The owner retains preview, validation, confirmation and draft persistence.
    """
    from ux_planning_journey_ui import request_planning
    from destination_photo_assets import preferred_destination_photo
    from ux501_destination_photo_service import curated_destination_photo
    from ux501_destination_discovery_ui import _render_destination_media

    working = deepcopy(snapshot)
    if editor_key is not None and suggestion is None:
        for number, row in enumerate(working["days_detail"], 1):
            for index, suffix in ((0, "title"), (2, "activities")):
                key = f"ita01_editor_{editor_key}_{number}_{suffix}"
                if key in st.session_state:
                    row[index] = st.session_state[key]
    view = project_italy_timeline(working, plan, catalog,suggestion=suggestion,discarded_ids=discarded_ids)
    working["days_detail"]=view["program"]
    from italy_personalization_model import suggestion_layout
    compatible=bool(suggestion and suggestion.get("layout")==suggestion_layout(working))
    st.markdown("#### Nossa lua de mel · roteiro diário")
    st.caption("Distribuição e programa adotados" if view["adopted"] else "Rascunho de proposta — não adotado")
    st.caption("Programa sugerido, não agenda. Datas oficiais têm prioridade; chegada do voo a confirmar.")
    st.write(f"**{view['days']} dias · {view['nights']} noites · {len(view['groups'])} hospedagens**")
    if show_distribution:
        render_stay_strip([(g["name"],g["nights"]) for g in view["groups"]])
    st.caption(f"{sum(d['kind']=='free' for g in view['groups'] for d in g['days'])} dias livres no programa")
    if any(v for g in view["groups"] for d in g["days"] for v in d["official_visits"]) or view["other_visits"] or view["departure"]["official_visits"]:
        st.button("Organizar visitas no roteiro", key="ita05d_open_organize",
                  on_click=request_planning, args=(st.session_state, "organize", ITALY_STAGE))
    focus_key=f"ita01_editor_{editor_key}_focus"
    focus=st.session_state.get(focus_key) if editor_key is not None else None
    labels = {"arrival":"Chegada","transfer":"Troca de hospedagem",
              "free":"Dia livre sugerido","visit":"Programa sugerido","departure":"Saída"}

    def toggle_day(number):
        st.session_state[focus_key]=None if st.session_state.get(focus_key)==number else number

    def render_day(row):
        number,kind=row["number"],row["kind"]
        title=row["title"] or labels[kind]
        if kind=="transfer":
            title=labels[kind]+" · "+row["from"]+" → "+row["overnight"]
            if row["title"] not in ("Troca de hospedagem","Troca de base","Chegada à costa","Transfer para "+row["overnight"]):
                title+=" · "+row["title"]
        elif kind=="free":
            title=labels[kind]
        elif kind=="departure":
            title="Saída da Itália" if title in ("Saída","Saída da Itália") else title
        day=st.container(key=f"ux137e_day_{kind}_{number}")
        left,right=day.columns([8,2],gap="small")
        with left:
            symbol={"arrival":"✈","transfer":"↔","free":"☀","visit":"•","departure":"✈"}[kind]
            if kind=="visit" and row["attention"]=="weather":
                symbol="≈"
            st.markdown(f'**Dia {number:02d} · {symbol} {escape(title)}** '
                        f'<span class="ux137e-day-type ux137e-type-{kind}">{escape(labels[kind])}</span>',
                        unsafe_allow_html=True)
            from italy_personalization_model import NOTE_LABEL
            program,_,note=row["activities"].partition(NOTE_LABEL)
            item=row["suggestion"]
            if item:
                mapping=item["activities_by_destination"]
                names=[a["name"] for dest in item["destination_ids"]
                       for a in get_choice(catalog,dest)["attractions"] if a["id"] in mapping.get(dest,[])]
                program="Experiências: "+(" · ".join(names) or "A escolher")
            parts=[program] if program else []
            if kind=="transfer" or row["attention"] in ("weather","flight"):
                parts.extend([MODES.get(row["mode"],"Transporte a verificar"),
                              ATTENTION.get(row["attention"],"Condições a verificar")])
            if parts:
                st.caption(" · ".join(parts))
            if note:
                st.caption("Observações pessoais: "+note)
            for visit in row["official_visits"]:
                _official_visit(visit)
        with right:
            if editor_key is not None:
                st.button("Fechar" if focus==number else "Editar",
                          key=f"ita05c_edit_day_{number}",on_click=toggle_day,args=(number,),
                          icon=":material/edit:" if focus!=number else None)
        if focus==number:
            with day.container(border=True):
                original=working["days_detail"][number-1]
                if compatible and kind in ("visit","free"):
                    updated=_edit_day_structure(row,working,plan,catalog,suggestion,editor_key,discarded_ids)
                    if updated is not None:
                        working["days_detail"][number-1]=updated
                        original=updated
                elif kind in ("visit","free"):
                    st.caption("Gere uma sugestão para escolher experiências por dia. Visitas salvas são editadas no organizador.")
                if suggestion is not None:
                    from italy_personalization_model import NOTE_LABEL,personal_note,with_personal_note
                    baseline=suggestion["days_detail"][number-1] if compatible else original
                    note=personal_note(original,baseline)
                    note_key=f"ita01_editor_{editor_key}_{number}_note"
                    note=st.text_area("Observações pessoais",value=note,max_chars=550-len(NOTE_LABEL),key=note_key)
                    program=original[2].split(NOTE_LABEL,1)[0]
                    working["days_detail"][number-1][2]=with_personal_note(program,note)
                    st.caption("Título e experiências são definidos pelas escolhas do passeio.")
                else:
                    title=st.text_input("Título do dia",value=original[0],max_chars=550,
                                        key=f"ita01_editor_{editor_key}_{number}_title")
                    activities=st.text_area("Observações e programa do dia",value=original[2],max_chars=550,
                                            key=f"ita01_editor_{editor_key}_{number}_activities")
                    working["days_detail"][number-1][0]=title
                    working["days_detail"][number-1][2]=activities
                st.caption("Esforço "+INTENSITY.get(row["intensity"],"a verificar")
                           +" · "+MODES.get(row["mode"],"Transporte a verificar")
                           +" · "+ATTENTION.get(row["attention"],"Condições a verificar"))
                st.caption("Seu roteiro salvo e as datas oficiais não mudam aqui.")

    for stay in view["groups"]:
        with st.container(border=True,key="ux137e_stay_"+stay["id"]):
            photo = preferred_destination_photo(
                {"id": stay["id"], "name": stay["name"]},
                curated_destination_photo(stay["id"]))
            if photo:
                media, header = st.columns([2, 5], gap="medium",vertical_alignment="center")
                with media:
                    _render_destination_media({"name": stay["name"]}, photo)
            else:
                header = st.container()
            header.markdown("**" + stay["name"] + " · " + str(stay["nights"]) + " noite(s)**")
            header.caption("Hospedagem sugerida · dias " + str(stay["days"][0]["number"]) +
                           "–" + str(stay["days"][-1]["number"]))
            for row in stay["days"]:
                render_day(row)
    with st.container(border=True,key="ux137e_departure"):
        render_day(view["departure"])
    if view["other_visits"]:
        with st.expander("Visitas já incluídas no roteiro ("+str(len(view["other_visits"]))+")",expanded=False):
            st.caption("Estas escolhas não são agendadas pelo programa editorial. "
                       "Datas e períodos continuam válidos até revisão explícita.")
            for visit in view["other_visits"]:
                _official_visit(visit)
    with st.expander("Esforço, transporte e condições dos dias"):
        for row in [d for g in view["groups"] for d in g["days"]]+[view["departure"]]:
            st.caption(f"Dia {row['number']:02d} · "+INTENSITY.get(row["intensity"],"a verificar")
                       +" · "+MODES.get(row["mode"],"Transporte a verificar")
                       +" · "+ATTENTION.get(row["attention"],"Condições a verificar"))
            item=row["suggestion"]
            if item:
                if item.get("visit_minutes_range"):
                    lo,hi=item["visit_minutes_range"]
                    st.caption(f"Visita: {lo}–{hi} min, sem deslocamentos, filas ou retorno.")
                if item.get("group_note"):
                    st.caption(item["group_note"])
                for leg in item.get("legs",[]):
                    duration=(str(leg["operator_minutes"])+" min do operador"
                              if leg["operator_minutes"] is not None else "duração não verificada")
                    st.caption(leg["label"]+" · "+leg["mode"]+" · "+duration+" · "+leg["risks"])
                    st.markdown("[Fonte do trecho]("+leg["source_url"]+") · "+leg["checked_at"])
                if item["attention"] in ("weather","logistics") and not item.get("legs"):
                    st.caption("Acesso e retorno ainda a confirmar.")
    return working["days_detail"]
