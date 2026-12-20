"""Read-only projection of ITA01 lodging and editorial days, not a calendar writer."""
from copy import deepcopy
from datetime import date
from html import escape

import streamlit as st

from itinerary_flow_model import ITALY_STAGE, UNASSIGNED, get_choice, selected_rows_for_stage


def project_italy_timeline(snapshot, plan, catalog, *, suggestion=None, discarded_ids=()):
    """Group relative days by nights; never derive visit IDs from editorial text.

    Exact dates belong to selected_rows_for_stage. Associate them with relative
    days only when the structural identities match the adopted layout; a draft
    with different dates or lodging boundaries cannot reinterpret visits.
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
    from italy_personalization_model import editorial_day_keys, project_structured_program
    day_keys = editorial_day_keys(snapshot)
    overrides = snapshot.get("day_overrides", {})
    official_snapshot = plan.get("italy_proposal")
    same_calendar = bool(official_snapshot and snapshot["days"] == plan["italy_days"] and
                         day_keys == editorial_day_keys(official_snapshot))
    program,assignments=project_structured_program(snapshot,suggestion,catalog,plan.get("flexible_visits",[]),
                                                  plan["departure_date"],discarded_ids=discarded_ids)
    by_day={a["day"]:a for a in assignments}
    departure = date.fromisoformat(plan["departure_date"])
    visits_by_day = {}
    other_visits = []
    for visit in selected_rows_for_stage(plan, catalog, ITALY_STAGE):
        names_by_id = {a["id"]: a["name"] for a in get_choice(catalog, visit["id"])["attractions"]}
        row = {**visit, "attraction_names": [names_by_id[a] for a in visit["attractions"] if a in names_by_id]}
        if same_calendar and visit["exact_dates"]:
            day = (date.fromisoformat(visit["exact_dates"][0]) - departure).days + 1
            if 1 <= day <= snapshot["days"]:
                visits_by_day.setdefault(day, []).append(row)
                continue
        other_visits.append(row)

    def day_row(number, kind, overnight):
        title, place, activities, intensity, mode, attention = program[number-1]
        key = day_keys[number-1]
        manual = overrides.get(key, {})
        effective = manual.get("kind", kind)
        route_changed = (effective != kind or "origin" in manual or "destination" in manual
                         or "mode" in manual)
        return {"number": number, "key": key, "kind": effective, "structural_kind": kind,
                "overnight": overnight, "manual": manual, "route_changed": route_changed,
                "title": manual.get("title", title if effective == kind else ""),
                "origin": manual.get("origin"), "destination": manual.get("destination"),
                "editorial_place": place, "activities": activities,
                "intensity": intensity, "mode": manual.get("mode", "a definir" if route_changed else mode),
                "attention": attention, "official_visits": visits_by_day.get(number, []),
                "suggestion": by_day.get(number)}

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
         "alibus": "Ônibus aeroportuário (referência)", "a definir": "A definir",
         "air": "Avião", "bus": "Ônibus", "car": "Carro", "ferry": "Barco / ferry",
         "multimodal": "Multimodal", "other": "Outro"}
MANUAL_MODES = ("air", "rail", "bus", "car", "ferry", "multimodal", "other", "a definir")
MODE_ICONS = {"air": "✈", "rail": "🚆", "bus": "🚌", "car": "🚗", "ferry": "⛴",
              "multimodal": "🚆＋🚌", "other": "↔", "a definir": "?",
              "rail_bus_or_ferry": "🚆＋🚌/⛴", "ferry_bus": "⛴＋🚌",
              "ferry_or_bus": "⛴/🚌", "bus_or_ferry": "🚌/⛴",
              "train_or_ferry": "🚆/⛴", "road_or_bus": "🚗/🚌",
              "optional_ferry": "⛴?", "walk_or_optional_ferry": "🚶/⛴?",
              "walk": "🚶", "metro_walk": "🚇＋🚶"}
DAY_KINDS = {"arrival": "Chegada", "transfer": "Deslocamento", "visit": "Passeio",
             "free": "Dia livre", "rest": "Descanso", "departure": "Saída"}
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
    # The underlying choice remains available even while an override masks it.
    current=next((item for item in matching_assignments(snapshot,suggestion,plan.get("flexible_visits",[]),
                 plan["departure_date"],discarded_ids=discarded_ids,ignore_day_overrides=True)
                 if item["day"]==number),None)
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
    kind=st.radio("Sugestão de experiências",["Passeio","Dia livre"],index=0 if ids else 1,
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
    if kind=="Passeio" and not selected:
        return False
    if selected==ids and chosen=={key:activity_map.get(key,[]) for key in ids}:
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
                               discarded_ids=discarded_ids,ignore_day_overrides=True)
    for key in selected:
        combined={a for item in valid for a in _assignment_activities(item).get(key,[])}
        if len(combined)>5:
            st.warning("Cada destino admite até cinco atrações. Revise as experiências nos outros dias.")
            return False
    return updated, proposed


def render_italy_timeline(snapshot, plan, catalog, *, editor_key=None,
                          suggestion=None, discarded_ids=frozenset(), show_distribution=True,
                          day_overrides=None):
    """Render and optionally edit the same existing editorial rows in place.

    Returns editorial rows and, when supplied, updates the caller's draft
    day_overrides map on explicit save only. No TripPlan or calendar write.
    """
    from ux_planning_journey_ui import request_planning
    from destination_photo_assets import preferred_destination_photo
    from ux501_destination_photo_service import curated_destination_photo
    from ux501_destination_discovery_ui import _render_destination_media

    working = deepcopy(snapshot)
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
              "free":"Dia livre sugerido","visit":"Programa sugerido","rest":"Descanso","departure":"Saída"}

    def toggle_day(number):
        old=st.session_state.get(focus_key)
        # Clear both the closing editor and the newly opened editor. Saved
        # values are rehydrated from the draft, not stale widget state.
        for day_number in {old, number} - {None}:
            for widget in list(st.session_state):
                if isinstance(widget,str) and widget.startswith(f"ita01_editor_{editor_key}_{day_number}_"):
                    st.session_state.pop(widget,None)
        st.session_state[focus_key]=None if old==number else number

    def render_day(row):
        number,kind=row["number"],row["kind"]
        title=row["title"] or labels[kind]
        manual=row["manual"]
        if kind=="transfer" and row["structural_kind"]=="transfer" and not manual:
            title=labels[kind]+" · "+row["from"]+" → "+row["overnight"]
            if row["title"] not in ("Troca de hospedagem","Troca de base","Chegada à costa","Transfer para "+row["overnight"]):
                title+=" · "+row["title"]
        elif kind=="free" and "title" not in manual:
            title=labels[kind]
        elif manual and "title" not in manual and (row["origin"] or row["destination"]):
            title=" → ".join(x or "A definir" for x in (row["origin"],row["destination"]))
        else:
            title=title or DAY_KINDS[kind]
        if kind=="departure":
            title="Saída da Itália" if title in ("Saída","Saída da Itália") else title
        day=st.container(key=f"ux137e_day_{kind}_{number}")
        left,right=day.columns([8,2],gap="small")
        with left:
            symbol={"arrival":"↔","transfer":"↔","free":"☀","rest":"☕","visit":"•","departure":"↔"}[kind]
            label=DAY_KINDS[kind] if manual else labels[kind]
            if "mode" in manual:
                symbol=MODE_ICONS.get(row["mode"],"↔")
            elif kind in ("arrival","transfer","departure"):
                # Use the known projected modal where unambiguous; retain
                # the generic event icon for mixed or unspecified transport.
                symbol=MODE_ICONS.get(row["mode"],symbol)
                symbol={"leonardo":"🚆","alibus":"🚌"}.get(row["mode"],symbol)
            elif kind=="visit" and row["attention"]=="weather":
                symbol="≈"
            st.markdown(f'**Dia {number:02d} · {symbol} {escape(title)}** '
                        f'<span class="ux137e-day-type ux137e-type-{kind}">{escape(label)}</span>',
                        unsafe_allow_html=True)
            from italy_personalization_model import NOTE_LABEL
            program,_,note=row["activities"].partition(NOTE_LABEL)
            item=row["suggestion"]
            if item:
                mapping=item["activities_by_destination"]
                names=[a["name"] for dest in item["destination_ids"]
                       for a in get_choice(catalog,dest)["attractions"] if a["id"] in mapping.get(dest,[])]
                program="Experiências: "+(" · ".join(names) or "A escolher")
            if row["route_changed"]:
                parts=[]
                if program and not item:
                    st.caption("Programa anterior preservado para revisão: "+program)
                if item:
                    parts.append(program)
                if (row["origin"] or row["destination"]) and "title" in manual:
                    parts.append(" → ".join(x or "A definir" for x in (row["origin"],row["destination"])))
                if kind in ("arrival","transfer","departure") or "mode" in manual:
                    parts.append(MODES.get(row["mode"],"A definir") if "mode" in manual else "Transporte a definir")
                parts.append("Personalização editorial; tarifa e viabilidade a confirmar")
                if row["attention"] in ("flight","weather","reservation"):
                    parts.append(ATTENTION[row["attention"]])
            else:
                parts=[program] if program else []
                if kind=="transfer" or row["attention"] in ("weather","flight"):
                    parts.extend([MODES.get(row["mode"],"Transporte a verificar"),
                                   ATTENTION.get(row["attention"],"Condições a verificar")])
            if parts:
                st.caption(" · ".join(parts))
            if manual:
                st.caption("Pernoite previsto: "+(row["overnight"] or "Sem pernoite na Itália"))
                if kind!=row["structural_kind"] and (kind in ("arrival","transfer","departure") or row["structural_kind"] in ("arrival","transfer","departure")):
                    st.warning("O tipo editorial não altera a chegada, a troca de hospedagem ou a saída estrutural.")
                # Only exact, unique catalog labels establish a known identity.
                # Free text and aliases are not evidence of a logistical conflict.
                destination=row["destination"]
                known_names=[get_choice(catalog,key)["name"] for key in snapshot["itinerary_place_ids"]]
                if (kind=="transfer" and row["overnight"] and destination
                        and known_names.count(destination)==1
                        and known_names.count(row["overnight"])==1
                        and destination!=row["overnight"]):
                    st.warning("O destino editorial é diferente da hospedagem prevista. "
                               "Verifique se esse deslocamento corresponde ao seu planejamento.")
                if row["official_visits"] and row["route_changed"]:
                    st.warning("Visitas oficiais mantidas; revise eventuais conflitos em Organizar.")
            if note:
                st.caption("Observações pessoais: "+note)
            for visit in row["official_visits"]:
                _official_visit(visit)
        with right:
            if editor_key is not None:
                st.button("Cancelar" if focus==number else "Editar",
                          key=f"ita05c_edit_day_{number}",on_click=toggle_day,args=(number,),
                          icon=":material/edit:" if focus!=number else None)
        if focus==number:
            with day.container(border=True):
                original=working["days_detail"][number-1]
                prefix=f"ita01_editor_{editor_key}_{number}_"
                from italy_personalization_model import NOTE_LABEL,personal_note,with_personal_note,validate_day_overrides
                kinds=["automatic",*DAY_KINDS]
                manual_kind=st.selectbox("Tipo de dia",kinds,index=kinds.index(manual.get("kind","automatic")),
                                         format_func=lambda value: DAY_KINDS.get(value,"Automático"),key=prefix+"kind")
                effective=row["structural_kind"] if manual_kind=="automatic" else manual_kind
                fields={}
                if manual_kind!="automatic":
                    fields["kind"]=manual_kind
                if effective in ("arrival","transfer","departure","visit"):
                    for field,label in (("origin","Origem"),("destination","Destino")):
                        names=list(dict.fromkeys(get_choice(catalog,key)["name"]
                                                for key in working["itinerary_place_ids"]))
                        saved=manual.get(field,"")
                        options=["automatic",*names,"custom"]
                        initial=saved if saved in names else "custom" if saved else "automatic"
                        reference=(row.get("from") if field=="origin" else row["overnight"]) if row["structural_kind"]=="transfer" else (row["overnight"] if field=="destination" and row["structural_kind"]=="arrival" else None)
                        selected=st.selectbox(label,options,index=options.index(initial),
                            format_func=lambda name: ("Automático"+(" · "+reference if reference else "")
                                if name=="automatic" else "Outro" if name=="custom" else name),
                            key=prefix+field+"_catalog")
                        value=st.text_input(label+(" personalizada" if field=="origin" else " personalizado"),value=saved if saved not in names else "",
                            max_chars=550,key=prefix+field).strip() if selected=="custom" else selected
                        if selected!="automatic" and value:
                            fields[field]=value
                    modes=["automatic",*MANUAL_MODES]
                    mode=st.selectbox("Meio de transporte",modes,index=modes.index(manual.get("mode","automatic")),
                                      format_func=lambda value: MODES.get(value,"Automático"),key=prefix+"mode")
                    if mode!="automatic":
                        fields["mode"]=mode
                custom_title=st.text_input("Título personalizado (opcional)",value=manual.get("title",""),
                                           max_chars=550,key=prefix+"title").strip()
                if custom_title:
                    fields["title"]=custom_title
                proposed_structure=None
                if compatible and row["structural_kind"] in ("visit","free") and effective in ("visit","free") and not any(k in fields for k in ("origin","destination")):
                    with st.expander("Experiências do passeio"):
                        proposed_structure=_edit_day_structure(row,working,plan,catalog,suggestion,editor_key,discarded_ids)
                baseline=suggestion["days_detail"][number-1] if compatible else original
                note=personal_note(original,baseline)
                note=st.text_area("Observações pessoais",value=note,max_chars=550-len(NOTE_LABEL),
                                  key=prefix+"note")
                st.caption("Pernoite previsto: "+(row["overnight"] or "Sem pernoite na Itália")+
                           ". Alterar este dia não modifica o roteiro salvo nem os bilhetes.")
                buttons=st.columns(2)
                save=buttons[0].button("Concluir edição",key=prefix+"save",type="primary",
                                      disabled=proposed_structure is False or day_overrides is None)
                reset=buttons[1].button("Restaurar automático",key=prefix+"reset",
                                        disabled=not manual or day_overrides is None)
                if save or reset:
                    updated=deepcopy(day_overrides)
                    if reset or not fields:
                        updated.pop(row["key"],None)
                    else:
                        updated[row["key"]]=fields
                    validate_day_overrides({**working,"day_overrides":updated})
                    if save:
                        if proposed_structure:
                            original,proposed=proposed_structure
                            suggestion.clear()
                            suggestion.update(proposed)
                        working["days_detail"][number-1]=deepcopy(original)
                        working["days_detail"][number-1][2]=with_personal_note(original[2].split(NOTE_LABEL,1)[0],note)
                    day_overrides.clear()
                    day_overrides.update(updated)
                    st.session_state[focus_key]=None
                    st.session_state["ita05c_day_structure_changed"]=True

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
                       +" · "+(MODES.get(row["mode"],"Transporte a verificar") if not row["route_changed"] or "mode" in row["manual"] else "Transporte a definir")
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
