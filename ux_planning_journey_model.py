"""Read-only planning journey. No persisted progress or new planning authority."""
from __future__ import annotations

from itinerary_flow_model import ITALY_STAGE, FRANCE_STAGE, selected_rows, UNASSIGNED
from ux61_destination_board_model import (
    build_destination_board, board_metrics, organizer_wishlist_candidates,
)


def project_planning(plan, interests, discovery, catalog, *, private_saved=False, weekend_groups=None):
    board=build_destination_board(interests,plan,discovery,catalog,weekend_groups)
    counts=board_metrics(board)
    rows=selected_rows(plan,catalog)
    batches={stage:organizer_wishlist_candidates(interests,plan,discovery,catalog,stage)
             for stage in (ITALY_STAGE,FRANCE_STAGE)}
    eligible=sum(len(b["eligible"]) for b in batches.values())
    unsupported=batches[ITALY_STAGE]["unsupported"]
    by_id={r["id"]:r for r in board}
    pending=[r for r in rows if not by_id[r["id"]]["organized"]]
    if eligible:
        action="build"
        phase="draft_with_pending" if rows else "eligible_wishes"
    elif rows:
        action="review"
        phase="draft_with_no_eligible_pending" if counts["wished"] else "draft_without_wishes"
    elif unsupported:
        action="exploratory"
        phase="exploratory_only"
    else:
        action="choose"
        phase="empty"
    # The full editor can still open an undated draft for independent saving.
    # The overview next action reflects useful travel work, not persistence.
    editor_next=action
    if action=="review" and pending:
        action="organize"
    stages={}
    for stage in (ITALY_STAGE,FRANCE_STAGE):
        stage_rows=[r for r in board if r["stage"]==stage]
        stage_counts=board_metrics(stage_rows)
        stages[stage]={**stage_counts,
                       "days":plan["italy_days"] if stage==ITALY_STAGE else plan["total_days"]-plan["italy_days"],
                       "pending":stage_counts["planned"]-stage_counts["organized"],
                       "eligible":len(batches[stage]["eligible"]),
                       "groups":len({r["group_id"] for r in stage_rows if r["planned"] and r["group_id"]})}
    next_stage=None
    if action in ("build","organize"):
        field="eligible" if action=="build" else "pending"
        next_stage=next((stage for stage in (ITALY_STAGE,FRANCE_STAGE)
                         if stages[stage][field]),None)
    commitments=[]
    seen_groups=set()
    for row in board:
        if not row["planned"]:
            continue
        for day in row["individual_dates"]:
            commitments.append({"kind":"individual","name":row["name"],"stage":row["stage"],
                                "start":day,"end":day,"period":None})
        if not row["individual_dates"] and row["individual_period"]:
            commitments.append({"kind":"individual","name":row["name"],"stage":row["stage"],
                                "start":None,"end":None,"period":row["individual_period"]})
        group_id=row["group_id"]
        if group_id and group_id not in seen_groups:
            seen_groups.add(group_id)
            if row["group_dates"] or row["group_period"]:
                dates=row["group_dates"]
                commitments.append({"kind":"group","name":row["group_name"],"stage":row["stage"],
                                    "start":dates[0] if dates else None,"end":dates[-1] if dates else None,
                                    "period":row["group_period"]})
    commitments.sort(key=lambda r:(r["start"] is None,r["start"] or "",r["name"]))
    return {"stages":stages,"next_stage":next_stage,"commitments":commitments,
            "editor_next":editor_next,
            "counts":counts,"rows":rows,"board":board,"batches":batches,"eligible_count":eligible,
            "unsupported":unsupported,"pending":pending,"next":action,"phase":phase,
            "private_saved":bool(private_saved),
            "steps":[
                ("choose","Escolher destinos",f'{counts["wished"]} desejados'),
                ("build","Montar roteiro",f'{counts["planned"]} incluídos'),
                ("organize","Organizar visitas",f'{counts["organized"]} com período ou data'),
                ("review","Revisar e salvar","Salvo em espaço privado" if private_saved else "Rascunho a salvar"),
            ]}


def clear_planning_context(state):
    """Discard ephemeral planning UI state after a restore or identity change."""
    for key in list(state.keys()):
        if isinstance(key,str) and (key.startswith(("flow_journey_","ita01_","ita05c_","italy_honeymoon_"))
                                    or key in ("italy_starter_pending","fin12b_pending_review","fin12b_preset_navigation")):
            state.pop(key,None)


def clear_workflow_context(state):
    """Only on plan replacement/identity transition, not ordinary navigation."""
    for key in list(state.keys()):
        if isinstance(key,str) and key.startswith(("workflow_","ux37_return_","fin12b_")):
            state.pop(key,None)


def review_day(value):
    """Locale-independent short date, without changing the canonical ISO day."""
    from datetime import date
    months=("jan","fev","mar","abr","mai","jun","jul","ago","set","out","nov","dez")
    day=date.fromisoformat(value)
    return f"{day.day:02d} {months[day.month-1]}"


def review_agenda(rows, board, stage):
    """Read-only ordered entries; never infer an individual day from a group."""
    from itinerary_flow_model import period_options
    by_id={r["id"]:r for r in board}
    periods=period_options(stage)
    entries=[]
    # Groups remain atomic agenda blocks; preserve their recorded sequence.
    group_first={}
    if stage==FRANCE_STAGE:
        for timing in board:
            group=timing.get("group_id")
            days=timing.get("individual_dates",[])
            if group and days:
                day=min(days)
                group_first[group]=min(day,group_first.get(group,day))
    for row in rows:
        if row["stage"]!=stage:
            continue
        timing=by_id[row["id"]]
        dates=sorted(timing["individual_dates"])
        period=timing["individual_period"]
        group_dates=sorted(timing["group_dates"])
        group_period=timing["group_period"]
        group_id=timing["group_id"]
        if stage==ITALY_STAGE:
            heading=period or ("Com data" if dates else "A organizar")
            group_key=("period",heading)
            order=(0,periods.index(period) if period in periods else len(periods),"") if period else (1 if dates else 2,0,"")
        elif group_id:
            heading=timing["group_name"] or "Viagem em grupo"
            group_key=("group",group_id)
            if group_dates:
                heading+=" · "+review_day(group_dates[0])
                if group_dates[-1]!=group_dates[0]:
                    heading+=" a "+review_day(group_dates[-1])
            elif group_period:
                heading+=" · "+group_period
            first=group_dates[0] if group_dates else group_first.get(group_id,"")
            order=(0 if first else 1 if group_period else 2,first,0,group_id)
        else:
            heading=None
            group_key=("individual",None)
            order=(0 if dates else 1 if period else 2,(dates or [""])[0],1,row["name"].casefold(),row["id"])
        flexible=bool(period or group_period or group_dates)
        within=(timing.get("group_sequence") or 0,) if stage==FRANCE_STAGE and group_id else (not bool(dates),(dates or [""])[0])
        entries.append({"row":row,"timing":timing,"heading":heading,"group_key":group_key,
                        "day":" · ".join(map(review_day,dates)) if dates else "Flexível" if flexible else "A organizar",
                        "action":"Ajustar dia" if dates else "Definir dia" if flexible else "Organizar",
                        "sort":(order,within,row["name"].casefold(),row["id"])})
    return sorted(entries,key=lambda entry:entry["sort"])
