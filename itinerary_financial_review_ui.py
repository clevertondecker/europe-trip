"""FIN12B: compact, transient review of a single existing editor action.

The session retains one review, never a private quote collection or a new ledger.
Preparing a domain candidate is pure; only the existing confirmation commits it.
"""
from copy import deepcopy
from decimal import Decimal

import streamlit as st
from data_model import load_data, money_brl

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
    return money_brl(value) if value is not None else "A pesquisar"


def _known(report):
    return report.get("known_outings_brl")


def _preserved_shared(before,after):
    """Report only unchanged, explicitly shared producer occurrences."""
    def rows(report):
        return {(gid,r["occurrence_id"]):r for gid,g in report.get("group_details",{}).items()
                for r in g.get("breakdown",()) if r.get("occurrence_id") and r.get("amount_brl") is not None}
    old,new=rows(before),rows(after)
    result=[]
    for key,row in old.items():
        other=new.get(key)
        if other is None:
            continue
        # A sequence key alone is not a stable service identity if routing changes.
        if row==other:
            label="Hospedagem compartilhada" if row.get("kind")=="extra_hotel" else "Trecho compartilhado"
            if label not in result:
                result.append(label)
    return result


def render_impact(review):
    before,after=review["before"],review["after"]
    old,new=review["before_envelope"],review["after_envelope"]
    a,b=old["expenses_before_margins_brl"],new["expenses_before_margins_brl"]
    st.markdown("**Impacto nas despesas consideradas**")
    left,right=st.columns(2)
    left.metric("Antes",_money(a))
    right.metric("Depois",_money(b))
    delta=b-a
    st.caption(("Redução conhecida: " if delta<0 else "Aumento conhecido: " if delta>0 else
                "Sem variação nas parcelas consideradas: ")+_money(abs(delta))+
               " · Não é economia ou custo final garantido.")
    if review["comparison"] is None or review["comparison"].get("coverage_differs"):
        st.caption("Cobertura ou escopo diferente: compare parcelas consideradas, não custos integrais.")
    shared=_preserved_shared(before,after)
    if shared:
        st.caption("Permanece: "+", ".join(shared)+".")
    previous=set(before.get("pending",()))|set(before.get("other_pending",()))
    current=set(after.get("pending",()))|set(after.get("other_pending",()))
    added=current-previous
    if added:
        st.caption("Novas pendências: "+str(len(added))+" · "+sorted(added)[0])
    elif current:
        st.caption("Ainda há despesas a pesquisar.")
    if old["recommended_brl"]!=new["recommended_brl"]:
        st.caption("Recomendação: "+_money(old["recommended_brl"])+" → "+_money(new["recommended_brl"]))
    else:
        st.caption("Recomendação financeira inalterada.")
    with st.expander("Detalhar impacto"):
        for label,k in (("Passeios europeus conhecidos","known_outings_brl"),):
            st.caption(label+": "+_money(before.get(k))+" → "+_money(after.get(k)))
        for label,k in (("Provisão de passeios","pending_outings_provision_brl"),
                        ("Reserva geral","general_reserve_brl"),
                        ("Margem italiana restante","italy_margin_remaining_brl"),
                        ("Recomendação antes da caução","recommended_brl"),
                        ("Caução reembolsável","deposit_brl"),
                        ("Caixa com caução conhecida","cash_with_known_deposit_brl")):
            st.caption(label+": "+_money(old.get(k))+" → "+_money(new.get(k)))
        for label,items in (("Novas pendências",added),("Pendências resolvidas",previous-current)):
            if items:
                st.write(label+":")
                for item in sorted(items):
                    st.caption(item)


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
    with st.container(border=True):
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
