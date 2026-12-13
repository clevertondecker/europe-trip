"""FIN12B: compact, transient review of a single existing editor action.

The session retains one review, never a private quote collection or a new ledger.
Preparing a domain candidate is pure; only the existing confirmation commits it.
"""
from copy import deepcopy
from decimal import Decimal

import streamlit as st
from data_model import load_data
from formatting import brl

KEY="fin12b_pending_review"
CONTEXT="fin12b_finance_context"


def finance_context():
    # app.py sets the same public financial input used by Despesas on each run.
    context=st.session_state.get(CONTEXT)
    return (context["data"],context["source_live"]) if context else (load_data(),False)


def _current_context():
    from planning_session import active_plan
    from financial_adoption_model import decisions
    state=st.session_state
    plan=active_plan()
    return (state.get("rec03a_identity"),deepcopy(plan),
            deepcopy(state.get("ux48_weekend_groups")),decisions(state,plan))


def prepare_review(candidate, *, candidate_groups=None):
    from financial_comparison_model import review_itinerary_change
    from quote_research_ui import projection_quote_collection
    identity,before,groups,records=_current_context()
    data,live=finance_context()
    collection=projection_quote_collection(records)
    review=review_itinerary_change(data,live,before,candidate,identity=identity,groups=groups,
        candidate_groups=candidate_groups,adoptions=records,private_quote_collection=collection)
    return review


def _money(value):
    return brl(value,decimals=2,missing="A pesquisar")


def _shared_service(group,row):
    """Use native service identity, not its sequential ledger position."""
    kind=row.get("kind")
    if kind=="extra_hotel":
        scope=group["scope"]
        return (kind,scope.get("start_date"),scope.get("nights"),scope.get("overnight_location_id"))
    if kind=="rail_direction":
        legs=group.get("legs",())
        leg=next((v for v in legs if row.get("occurrence_id")==
                  f'{row.get("group_id")}:leg:{v["sequence"]}'),None)
        if leg is not None:
            return (kind,leg["origin_id"],leg["destination_id"],leg["role"],
                    leg.get("day"),leg.get("date_window"))
    return None


def _same_shared_service(old,row,new,other):
    if row.get("amount_brl") is None or other.get("amount_brl") is None:
        return False
    scope=_shared_service(old,row)
    if scope is None or scope!=_shared_service(new,other):
        return False
    # Native price, FX, quantity, commercial conditions and reference must
    # remain unchanged. A ledger sequence may move after removal of a leg.
    ignored={"occurrence_id","amount_brl"}
    if {k:v for k,v in row.items() if k not in ignored}!={
            k:v for k,v in other.items() if k not in ignored}:
        return False
    if row["amount_brl"]==other["amount_brl"]:
        return True
    return (row.get("rounding_basis")==other.get("rounding_basis")=="cumulative_cent_allocation"
            and abs(Decimal(str(row["amount_brl"]))-Decimal(str(other["amount_brl"])))<=Decimal("0.01"))


def _preserved_shared(before,after):
    """Unchanged, identifiable services in affected groups, matched once."""
    left,right=before.get("group_details",{}),after.get("group_details",{})
    result=[]
    for gid,old in left.items():
        new=right.get(gid)
        if new is None or old==new:
            continue
        remaining=list(new.get("breakdown",()))
        for row in old.get("breakdown",()):
            match=next((i for i,other in enumerate(remaining)
                        if _same_shared_service(old,row,new,other)),None)
            if match is None:
                continue
            remaining.pop(match)
            label="Hospedagem compartilhada" if row["kind"]=="extra_hotel" else "Trecho compartilhado"
            if label not in result:
                result.append(label)
    return result


def _ambiguous_groups(groups):
    """A member repeated across trips makes each involved aggregate ambiguous."""
    memberships={}
    for gid,group in groups.items():
        for dest in set(group["scope"]["destinations"]):
            memberships.setdefault(dest,set()).add(gid)
    return {gid for ids in memberships.values() if len(ids)>1 for gid in ids}


def impact_summary(review):
    """Read-only presentation of canonical reports/envelopes; no new pricing."""
    before,after=review["before"],review["after"]
    old,new=review["before_envelope"],review["after_envelope"]
    left,right=before.get("group_details",{}),after.get("group_details",{})
    affected=[gid for gid in left.keys()|right.keys() if left.get(gid)!=right.get(gid)]
    a,b=old["expenses_before_margins_brl"],new["expenses_before_margins_brl"]
    title="Parcelas consideradas no roteiro"
    known=False
    # Scope to the same affected trip only when its change explains the entire
    # monetary variation. Never divide a shared aggregate across destinations.
    if (len(affected)==1 and affected[0] in left and affected[0] in right
            and affected[0] not in (_ambiguous_groups(left)|_ambiguous_groups(right))):
        g,h=left[affected[0]],right[affected[0]]
        ga,gb=g.get("total_known_brl"),h.get("total_known_brl")
        if ga is not None and gb is not None and gb-ga==b-a:
            a,b=ga,gb
            title="Parcelas conhecidas · "+str(h.get("name") or g.get("name") or "Viagem")
            known=True
    previous=set(before.get("pending",()))|set(before.get("other_pending",()))
    current=set(after.get("pending",()))|set(after.get("other_pending",()))
    revoked=[]
    for key,label in (("adoption_status","Hipótese financeira"),("private_quote_status","Cotação privada")):
        prior=before.get(key,{})
        following=after.get(key,{})
        for ident,status in prior.items():
            if status.get("state")=="adopted" and following.get(ident,{}).get("state")!="adopted":
                revoked.append(label)
    # Historical directional decisions live in destination_details, not in
    # adoption_status. Absence of a removed destination is also loss of incidence.
    for dest,detail in before.get("destination_details",{}).items():
        if (detail.get("fare_adoption_state")=="adopted" and
                after.get("destination_details",{}).get(dest,{}).get("fare_adoption_state")!="adopted"):
            revoked.append("Tarifa direcional histórica · "+detail["name"])
    return {"title":title,"before":a,"after":b,"delta":b-a,"known":known,
            "coverage_differs":review["comparison"] is None or review["comparison"].get("coverage_differs"),
            "shared":_preserved_shared(before,after),"added":tuple(sorted(current-previous)),
            "resolved":tuple(sorted(previous-current)),"has_pending":bool(current),
            "revoked":tuple(revoked)}


def render_impact(review):
    before,after=review["before"],review["after"]
    old,new=review["before_envelope"],review["after_envelope"]
    view=impact_summary(review)
    st.markdown("**"+view["title"]+"**")
    left,right=st.columns(2)
    left.metric("Antes",_money(view["before"]))
    right.metric("Depois",_money(view["after"]))
    delta=view["delta"]
    label=("Redução conhecida" if view["known"] else "Redução nas parcelas consideradas") if delta<0 else (
          ("Aumento conhecido" if view["known"] else "Aumento nas parcelas consideradas") if delta>0 else
          "Sem variação nas parcelas consideradas")
    st.caption(label+": "+_money(abs(delta))+" · Não é economia ou custo final garantido.")
    if view["coverage_differs"]:
        st.caption("Cobertura ou escopo diferente: compare parcelas consideradas, não custos integrais.")
    if view["shared"]:
        st.caption("Permanece: "+", ".join(view["shared"])+".")
    if view["revoked"]:
        st.caption(str(len(view["revoked"]))+" escolha(s) financeira(s) deixam de ser consideradas; revise as referências.")
    elif view["added"]:
        topic=view["added"][0].split(":",1)[0].split(";",1)[0]
        if len(topic)>80:
            topic=topic[:77]+"…"
        st.caption("Pendências novas ou alteradas: "+str(len(view["added"]))+" · "+topic+". Veja os detalhes.")
    elif view["has_pending"]:
        st.caption("Ainda há despesas a pesquisar.")
    if old["recommended_brl"]!=new["recommended_brl"]:
        st.caption("Recomendação: "+_money(old["recommended_brl"])+" → "+_money(new["recommended_brl"]))
    elif old["pending_outings_provision_brl"]!=new["pending_outings_provision_brl"]:
        st.caption("A recomendação não mudou; a provisão de passeios foi reavaliada.")
    else:
        st.caption("Recomendação financeira inalterada.")
    with st.expander("Detalhar impacto"):
        a,b=before.get("known_outings_brl"),after.get("known_outings_brl")
        st.caption("Passeios europeus conhecidos: "+_money(a)+" → "+_money(b)+
                   (" · variação "+_money(b-a) if a is not None and b is not None else ""))
        from italy_financial_status import italy_status
        left,right=italy_status(before),italy_status(after)
        st.caption("Itália: "+_money(left["amount_brl"])+" → "+_money(right["amount_brl"])+
                   " · "+left["short"]+" → "+right["short"])
        st.caption("Parcelas consideradas no roteiro: "+_money(old["expenses_before_margins_brl"])+
                   " → "+_money(new["expenses_before_margins_brl"]))
        for label,k in (("Provisão de passeios","pending_outings_provision_brl"),
                        ("Reserva geral","general_reserve_brl"),
                        ("Margem italiana restante","italy_margin_remaining_brl"),
                        ("Recomendação antes da caução","recommended_brl"),
                        ("Caução reembolsável","deposit_brl"),
                        ("Caixa com caução conhecida","cash_with_known_deposit_brl")):
            st.caption(label+": "+_money(old.get(k))+" → "+_money(new.get(k)))
        if view["revoked"]:
            st.write("Escolhas que deixam de ser consideradas:")
            for label in view["revoked"]:
                st.caption(label)
        for label,items in (("Novas pendências",view["added"]),("Pendências resolvidas",view["resolved"])):
            if items:
                st.write(label+":")
                for item in items:
                    st.caption(item)


def contextual_cost(report,destination):
    """Use canonical group/destination amounts only, never historical card cost."""
    if not report or not report.get("available"):
        return None
    groups=report.get("group_details",{})
    matches=[gid for gid,g in groups.items()
             if destination in g["scope"]["destinations"]]
    if len(matches)>1 or (matches and matches[0] in _ambiguous_groups(groups)):
        return None
    if matches:
        group=groups[matches[0]]
        pending=list(group.get("pending",()))
        for member in group["scope"]["destinations"]:
            detail=report.get("destination_details",{}).get(member,{})
            pending.extend(detail.get("pending",()))
        return {"label":"Viagem · "+group["name"],"amount":group.get("total_known_brl"),
                "pending":tuple(dict.fromkeys(pending)),"shared":True}
    detail=report.get("destination_details",{}).get(destination)
    if not detail or detail.get("grouping_unresolved") or detail.get("group_id") or detail.get("shared_group_ids"):
        return None
    return {"label":detail["name"],"amount":detail.get("known_brl"),
            "pending":tuple(detail.get("pending",())),"shared":False}


def discard_review(key=None):
    pending=st.session_state.get(KEY)
    if pending and (key is None or pending["key"]==key):
        st.session_state.pop(KEY,None)


def start_review(*, key, prepare, signature, material=True, group_message=None):
    """Prepare on explicit review entry only. Never mutate a material candidate."""
    from planning_session import validate_timing_groups
    state=st.session_state
    context=_current_context()
    discard_review()
    candidate,groups,feedback=prepare()
    if candidate==context[1] and groups is None:
        material=False
    if not material:
        # Existing review screens still require their existing confirmation.
        if groups is not None:
            from ux48_weekend_groups_model import prepare_group_change
            from attractions_model import load_attractions
            groups=prepare_group_change(context[1],context[2],groups,load_attractions())
        else:
            validate_timing_groups(context[1],candidate)
        review=None
    else:
        review=prepare_review(candidate,candidate_groups=groups)
    state[KEY]={"key":key,"context":context,"signature":deepcopy(signature),
                "candidate":deepcopy(candidate),"groups":deepcopy(groups),
                "feedback":feedback,"review":review,"group_message":group_message}
    return state[KEY]


def _pending_for(key,signature,disabled=False):
    pending=st.session_state.get(KEY)
    if pending and pending["key"]==key and (
            pending["context"]!=_current_context() or pending["signature"]!=signature or disabled):
        discard_review(key)
        st.caption("A edição ou o contexto mudou. Revise novamente.")
        return None
    return pending if pending and pending["key"]==key else None


def commit_pending(key,signature,*,disabled=False):
    """Explicit confirmation only; revalidate against fresh context/evidence."""
    from planning_session import confirm_financial_review, _commit, save_weekend_groups, validate_timing_groups
    pending=_pending_for(key,signature,disabled)
    if pending is None:
        raise ValueError("Revisão indisponível ou desatualizada")
    try:
        if pending["review"] is not None:
            data,live=finance_context()
            result=confirm_financial_review(data,live,pending["review"],pending["candidate"],
                candidate_groups=pending["groups"],confirmed=True,group_message=pending["group_message"])
            if result is None:
                raise ValueError("Alteração não confirmada")
        elif pending["groups"] is not None:
            from ux48_weekend_groups_model import prepare_group_change
            from attractions_model import load_attractions
            identity,plan,groups,records=_current_context()
            prepared=prepare_group_change(plan,groups,pending["groups"],load_attractions())
            save_weekend_groups(prepared,pending["group_message"] or "Agrupamentos atualizados")
        else:
            validate_timing_groups(_current_context()[1],pending["candidate"])
            _commit(pending["candidate"])
        return pending["feedback"]
    finally:
        discard_review(key)


def render_existing_review(key,signature,*,disabled=False):
    """Show impact inside an existing review; caller owns confirm/cancel buttons."""
    pending=_pending_for(key,signature,disabled)
    if pending is None:
        st.caption("Revise novamente antes de confirmar.")
        return False
    if pending["review"] is not None:
        render_impact(pending["review"])
    return True


def reviewed_action(label, *, key, prepare, signature, disabled=False, material=True,
                    group_message=None, button_container=None, **button_options):
    """Use the existing action as entry, with one material confirmation."""
    button=st.button if button_container is None else button_container.button
    if button(label,key=key,disabled=disabled,**button_options):
        try:
            pending=start_review(key=key,prepare=prepare,signature=signature,
                material=material,group_message=group_message)
            if pending["review"] is None:
                return True,commit_pending(key,signature)
        except (ValueError,KeyError,TypeError,OSError) as exc:
            discard_review(key)
            st.error("Não foi possível preparar a revisão: "+str(exc))
            return False,None
    pending=_pending_for(key,signature,disabled)
    if pending is None:
        return False,None
    with st.container(border=True,key="fin12b_review_"+key):
        if pending["review"] is not None:
            render_impact(pending["review"])
        confirm,cancel=st.columns(2)
        if confirm.button("Confirmar alteração",key="fin12b_confirm_"+key,type="primary"):
            try:
                return True,commit_pending(key,signature)
            except (ValueError,KeyError,TypeError,OSError) as exc:
                st.error("Alteração não confirmada. Revise novamente: "+str(exc))
                return False,None
        if cancel.button("Cancelar revisão",key="fin12b_cancel_"+key):
            discard_review(key)
            st.rerun()
    return False,None


def outing_candidate(catalog,destination,attractions,period=None,*,remove=False):
    from planning_session import active_plan
    from ux45_outing_contract import apply_outing,remove_outing
    plan=active_plan()
    if remove:
        candidate,feedback=remove_outing(plan,catalog,destination,confirmed=True)
    else:
        candidate,feedback=apply_outing(plan,catalog,destination,list(attractions),period,confirmed=True)
    return candidate,None,feedback


def batch_candidate(catalog,picked,stage,available):
    from planning_session import active_plan
    from itinerary_flow_model import add_undated_choices
    if not set(picked)<=set(available):
        raise ValueError("Sua lista mudou. Revise a seleção.")
    return add_undated_choices(active_plan(),catalog,list(picked),stage),None,None


def date_candidate(catalog,stage,destination,day,*,remove=False):
    from planning_session import active_plan
    from itinerary_flow_model import ITALY_STAGE,schedule_italy_day
    from planning_store import add_assignment,remove_assignment
    plan=active_plan()
    if stage==ITALY_STAGE:
        candidate=schedule_italy_day(plan,catalog,destination,None if remove else day)
    else:
        candidate=remove_assignment(plan,day) if remove else add_assignment(plan,day,destination)
    return candidate,None,None
