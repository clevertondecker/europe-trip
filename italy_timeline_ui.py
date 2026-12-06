"""Read-only projection of ITA01 lodging and editorial days, not a calendar writer."""
from copy import deepcopy
from datetime import date

import streamlit as st

from itinerary_flow_model import ITALY_STAGE, UNASSIGNED, get_choice, selected_rows_for_stage


def project_italy_timeline(snapshot, plan, catalog):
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
        title, place, activities, intensity, mode, attention = snapshot["days_detail"][number-1]
        return {"number": number, "kind": kind, "overnight": overnight,
                "title": title, "editorial_place": place, "activities": activities,
                "intensity": intensity, "mode": mode, "attention": attention,
                "official_visits": visits_by_day.get(number, [])}

    groups = []
    number = 1
    previous = None
    for key, nights in stays:
        rows = []
        for offset in range(nights):
            title = snapshot["days_detail"][number-1][0]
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
            "other_visits": other_visits, "days": snapshot["days"], "nights": total}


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


def render_italy_timeline(snapshot, plan, catalog, *, editor_key=None):
    """Render and optionally edit the same existing editorial rows in place.

    Returns only the editorial rows. No write to TripPlan or calendar here.
    The owner retains preview, validation, confirmation and draft persistence.
    """
    from ux_planning_journey_ui import request_planning
    from destination_photo_assets import preferred_destination_photo
    from ux501_destination_photo_service import curated_destination_photo
    from ux501_destination_discovery_ui import _render_destination_media

    working = deepcopy(snapshot)
    if editor_key is not None:
        for number, row in enumerate(working["days_detail"], 1):
            for index, suffix in ((0, "title"), (2, "activities")):
                key = f"ita01_editor_{editor_key}_{number}_{suffix}"
                if key in st.session_state:
                    row[index] = st.session_state[key]
    view = project_italy_timeline(working, plan, catalog)
    st.markdown("#### Nossa lua de mel · roteiro diário")
    st.caption("Distribuição e programa adotados" if view["adopted"] else "Rascunho de proposta — não adotado")
    st.caption("Programa sugerido, não agenda. Datas oficiais têm prioridade; chegada do voo a confirmar.")
    st.write(f"**{view['days']} dias · {view['nights']} noites · {len(view['groups'])} hospedagens**")
    cols=st.columns(len(view["groups"]),gap="small")
    for col,stay in zip(cols,view["groups"]):
        with col.container(border=True):
            st.markdown("**"+stay["name"]+"**")
            st.caption(f"{stay['nights']} noites · {stay['nights']/view['nights']:.0%} das noites")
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
        left,right=st.columns([8,2],gap="small")
        with left:
            st.markdown(f"**Dia {number:02d} · {title}**")
            if row["activities"]:
                st.caption(row["activities"])
            for visit in row["official_visits"]:
                _official_visit(visit)
        with right:
            if editor_key is not None:
                st.button("Fechar" if focus==number else "Editar",
                          key=f"ita05c_edit_day_{number}",on_click=toggle_day,args=(number,),
                          width="stretch")
        if focus==number:
            with st.container(border=True):
                original=working["days_detail"][number-1]
                title=st.text_input("Título do dia",value=original[0],max_chars=550,
                                    key=f"ita01_editor_{editor_key}_{number}_title")
                activities=st.text_area("Experiências e descanso",value=original[2],max_chars=550,
                                        key=f"ita01_editor_{editor_key}_{number}_activities")
                working["days_detail"][number-1][0]=title
                working["days_detail"][number-1][2]=activities
                st.caption("Esforço "+INTENSITY.get(row["intensity"],"a verificar")
                           +" · "+MODES.get(row["mode"],"Transporte a verificar")
                           +" · "+ATTENTION.get(row["attention"],"Condições a verificar"))
                st.caption("Edição da sugestão, sem alterar a agenda oficial.")

    for stay in view["groups"]:
        with st.container(border=True):
            photo = preferred_destination_photo(
                {"id": stay["id"], "name": stay["name"]},
                curated_destination_photo(stay["id"]))
            if photo:
                media, header = st.columns([1, 7], gap="small")
                with media:
                    _render_destination_media({"name": stay["name"]}, photo)
            else:
                header = st.container()
            header.markdown("**" + stay["name"] + " · " + str(stay["nights"]) + " noite(s)**")
            header.caption("Hospedagem sugerida · dias " + str(stay["days"][0]["number"]) +
                           "–" + str(stay["days"][-1]["number"]))
            for row in stay["days"]:
                render_day(row)
    with st.container(border=True):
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
    return working["days_detail"]
