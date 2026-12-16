"""UX 3.7: small contextual next-steps component, with no new top-level tabs."""
import streamlit as st

from ux37_next_actions_model import next_actions
from ux_navigation import set_task
from outing_cost_evidence import load_outing_evidence


def _open_action(action) -> None:
    from ux64_navigation_model import select_public_task
    from ux_planning_journey_ui import request_planning
    from destination_identity import canonical_destination_id

    state = st.session_state
    state["ux37_return_area"] = state.get("ux_area", "Minha viagem")
    state["ux37_return_section"] = state.get("ux_section", "Resumo")
    kind=action["id"].split(":",1)[0]
    destination=action["destination_id"]
    if kind=="organize":
        stage=action["stage"]
        request_planning(state,"organize",stage,
                         destination=destination)
        return
    if kind in ("housing","return"):
        base=state["advisor_plan"]["base_city"]
        from rec03b_handoffs import CONTEXT
        state.pop(CONTEXT,None)
        state.pop("ux37_return_research",None)
        set_task(state,"Explorar","Cidades-base")
        state["ux40_selected_city"]=base
        state["expanded_bases_detail_city"]=base
        topic="Moradia" if kind=="housing" else "Logística"
        key="ux124_topic_"+base
        state[key]=topic
        state["rec03a_profile_view_"+key]=topic
        if kind=="return":
            scope="ux124_routes_"+base
            state[scope]="Todos os destinos"
            state["rec03a_profile_view_"+scope]="Todos os destinos"
            state["ux124_route_detail_"+base+"_1"]=canonical_destination_id(destination)
            state["ux37_return_research"]={"base":base,"destination":canonical_destination_id(destination)}
        return
    if kind=="start":
        select_public_task(state,"Explorar","Descobrir")
        return
    set_task(state,action["area"],action["section"])


def _return_to_summary() -> None:
    st.session_state.pop("ux37_return_research",None)
    set_task(st.session_state, "Minha viagem", "Resumo")


def render_next_actions(plan: dict, catalog: dict) -> None:
    st.markdown("### Próximos passos da nossa viagem")
    st.caption("Sugestões baseadas no roteiro e nas pesquisas registradas; "
               "não são reservas nem confirmação de preços para 2027.")
    try:
        evidence = load_outing_evidence(catalog=catalog)
        actions = next_actions(plan, catalog, evidence, limit=4,
                               weekend_groups=st.session_state.get("ux48_weekend_groups"))
    except (OSError, ValueError, KeyError, TypeError):
        st.warning("Não foi possível conferir as pesquisas agora. "
                   "Seu planejamento não foi alterado.")
        return
    if not actions:
        st.info("Sem próximas ações identificadas nas regras atuais. "
                "Continue revisando pesquisas e reservas manualmente.")
        return
    for index, action in enumerate(actions):
        with st.container(border=True,key="ux155_next_action_"+str(index)):
            st.markdown("**" + action["title"] + "**")
            st.caption(action["status"] + " · " + action["detail"])
            with st.expander("Por que isso importa?"):
                st.write(action["why"])
                if action["source"]:
                    st.markdown("[Fonte da pesquisa](" + action["source"] + ")")
            st.button("Abrir tarefa", key="ux37_open_" + action["id"],
                      on_click=_open_action,
                      args=(action,))
    st.caption("As ações são informativas: abrir uma pesquisa não altera "
               "a cidade-base, o roteiro ou o orçamento.")


def render_return_to_summary() -> None:
    if (st.session_state.get("ux37_return_area") == "Minha viagem"
            and st.session_state.get("ux37_return_section") == "Resumo"):
        if st.button("Voltar aos próximos passos", key="ux37_return_summary",
                     on_click=_return_to_summary):
            pass
