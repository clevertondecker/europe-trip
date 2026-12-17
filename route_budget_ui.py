"""FIN04A read-only itinerary estimate; no mutation of plan or historical budget."""
from contextlib import nullcontext
import streamlit as st
from data_model import money_brl
from formatting import brl
from ux_widget_state import widget_state
from base_scenario_model import base_country, base_options, hypothetical_city_name
from route_budget_model import (itinerary_projection_inputs, route_budget_projection,
                                outing_hypothesis_scope)


def outing_status_text(report):
    """No misleading count: pending includes both costs and logistics."""
    state = report["price_state"]
    if state == "empty":
        return "Nenhum passeio europeu selecionado."
    if state == "unknown":
        return "Passeios selecionados: custos a pesquisar."
    return "Passeios selecionados: referências parciais; custos e condições a validar."


def outing_amount_label(report):
    """Distinguish absence of selection/price from a known partial amount."""
    state = report["price_state"]
    if state == "empty":
        return "Nenhum passeio selecionado"
    if state == "unknown" or report["known_outings_brl"] is None:
        return "Custos a pesquisar"
    return money_brl(report["known_outings_brl"]) + " em referências parciais"


_UNREAD_QUOTES=object()


def outing_consultation_rows(report):
    """A non-additive presentation of canonical group/destination amounts."""
    groups=report.get("group_details",{})
    destinations=report.get("destination_details",{})
    memberships={}
    for gid,g in groups.items():
        for dest in g["scope"]["destinations"]:
            memberships.setdefault(dest,[]).append(gid)
    ambiguous={gid for gid,g in groups.items()
               if any(len(memberships[d])>1 for d in g["scope"]["destinations"])}
    result={}
    for gid,g in groups.items():
        members=tuple(g["scope"]["destinations"])
        overlaps=gid in ambiguous
        result[("group",gid)]={"name":g["name"],"amount":g["known_brl"] if overlaps else g["total_known_brl"],
            "members":members,"overlap":overlaps,
            "pending":tuple(g["pending"])+tuple(p for d in members if d in destinations for p in destinations[d]["pending"])}
    for dest,d in destinations.items():
        member_groups=memberships.get(dest,())
        if len(member_groups)==1 and member_groups[0] not in ambiguous:
            continue
        result[("destination",dest)]={"name":d["name"],"amount":d["known_brl"],
            "members":(dest,),"overlap":bool(member_groups),"pending":tuple(d["pending"])}
    return result


def _outing_pending_label(item):
    if item["overlap"]:
        return "Atribuição por ocorrência a revisar"
    pending=item["pending"]
    if not pending:
        return "Conferir condições e cobertura"
    for terms,label in ((("agrup","percurso"),"Definir percurso"),(("transporte","retorno","ida"),"Transporte"),
                        (("pernoite","hotel"),"Pernoite"),(("ingresso","atividade"),"Atividades")):
        if any(any(t in p.casefold() for t in terms) for p in pending):
            return label
    return "Referências a revisar"


def render_route_budget(data, source_live, plan, *, context="summary", result=None,
                        composition=None, manual_outing_delta=0, catalog_excess=0,
                        eur_fx=6.3, chf_fx=7.1, target=None, details_container=None,
                        summary_in_comparison=False, use_adopted_fares=True, use_researched_outings=False,
                        grounded=False, open_simulation_outings=False, private_quote_collection=_UNREAD_QUOTES,
                        detail_groups=None):
    dashboard = context == "dashboard"
    # Optional presentation slots owned by the official view. Other callers
    # retain their original render order, controls and semantics.
    groups = detail_groups if dashboard and detail_groups is not None else {}
    cost_details = groups.get("costs")
    evidence_details = groups.get("evidence")
    history_details = groups.get("history")
    use_researched_outings=use_researched_outings or grounded
    if not summary_in_comparison and not dashboard:
        st.markdown("#### Quanto custará nossa viagem?")
        if context == "simulation" and result is not None:
            st.caption("Alternativa simulada · dois adultos · não altera o roteiro salvo.")
        else:
            st.caption("Roteiro atual · dois adultos · a meta não limita o cálculo.")
    from financial_adoption_model import decisions, remove_adoption, LABELS
    adopted = decisions(st.session_state, plan) if result is None or use_adopted_fares else {}
    if private_quote_collection is _UNREAD_QUOTES:
        from quote_research_ui import projection_quote_collection
        private_quote_collection=projection_quote_collection(adopted) if use_researched_outings else None
    core_adopted = {k: v for k, v in adopted.items() if k in LABELS} if result is None else {}
    def render_recovery_controls():
        """Allow explicit removal even if projection/grouping fails."""
        if result is not None or (not core_adopted and not adopted.get("fares") and not adopted.get("private_quotes")):
            return
        from financial_adoption_model import remove_fare, remove_private_quote_adoption
        with st.expander("Hipóteses adotadas no orçamento atual", expanded=dashboard):
            st.caption("Decisões independentes das simulações. Não são reservas. Use o salvamento privado para recuperá-las em outra sessão.")
            if dashboard:
                st.caption("A estimativa está indisponível. Você pode remover uma decisão específica sem alterar o roteiro.")
            for kind in core_adopted:
                label = LABELS[kind]
                st.button("Remover hipótese de " + label, key="fin06b_remove_" + context + "_" + kind,
                          on_click=remove_adoption, args=(st.session_state, plan, kind))
            if result is None:
                for dest in sorted(adopted.get("fares",{})):
                    st.button("Remover referência de "+dest.replace("_"," ").title(), key=("fin06b2_recovery_fare_" if dashboard else "ux146_recovery_fare_"+context+"_")+dest,
                              on_click=remove_fare, args=(st.session_state,plan,dest))
            if result is None:
                for pointer in adopted.get("private_quotes",[]):
                    quote_id=pointer["quote_id"]
                    _,dest,service=pointer["scope"][3]
                    st.button(f"Remover adoção de {dest} · {service}",key="fin12_quote_recovery_"+context+"_"+quote_id,
                              on_click=remove_private_quote_adoption,args=(st.session_state,plan,quote_id))
    recovery_rendered=False
    if not dashboard and result is None and (core_adopted or adopted.get("private_quotes") or adopted.get("fares")):
        render_recovery_controls()
        recovery_rendered=True
    try:
        basis, kwargs = itinerary_projection_inputs(
            data, source_live, plan, result=result, composition=composition,
            manual_outing_delta=manual_outing_delta, catalog_excess=catalog_excess,
            eur_fx=eur_fx, chf_fx=chf_fx, target=target, adoptions=adopted, groups=st.session_state.get("ux48_weekend_groups"),
            use_researched_outings=use_researched_outings,private_quote_collection=private_quote_collection,
            use_researched_italy=grounded and result is None,use_researched_stay=grounded and result is None)
        report = route_budget_projection(plan, basis, **kwargs)
    except ValueError as exc:
        st.warning("Estimativa do roteiro indisponível: " + str(exc))
        if not recovery_rendered:
            render_recovery_controls()
        return None
    # One ephemeral scope shared by both views. Restore/account change also
    # clears these keys through the existing REC03A lifecycle.
    scope = outing_hypothesis_scope(st.session_state.get("rec03a_identity"), plan, report)
    if st.session_state.get("fin04a_scope") != scope:
        for key in list(st.session_state):
            if isinstance(key, str) and key.startswith("fin04a_"):
                st.session_state.pop(key, None)
        st.session_state["fin04a_scope"] = scope
    if not report["available"]:
        st.warning("Seleção desatualizada. Estimativa do roteiro indisponível; consulte a referência histórica separadamente.")
        if not recovery_rendered:
            render_recovery_controls()
        return report
    orphaned = set(adopted.get("fares",{}))-set(report["destination_ids"]) if result is None else set()
    def render_orphans():
        from financial_adoption_model import remove_fare
        if orphaned:
            with (history_details if history_details is not None else st).expander("Referências de passeios fora do roteiro atual"):
                st.caption("Decisões preservadas para revisão, não incluídas no cálculo.")
                for dest in sorted(orphaned):
                    st.button("Remover referência de "+dest,key="fin06b1_orphan_"+context+"_"+dest,
                              on_click=remove_fare,args=(st.session_state,plan,dest))
    if not dashboard:
        render_orphans()
    for kind, item in (() if dashboard else report.get("adoption_status", {}).items()):
        label = LABELS[kind]
        if item["state"] == "review":
            st.warning(label + ": " + item["reason"] + (". Estimativa reavaliada; adoção preservada para revisão." if grounded else ". Provisão histórica mantida até revisão."))
            if context != "simulation":
                from financial_review_handoff import request_review
                st.button("Revisar " + label, key="fin06b_review_"+context+"_"+kind,
                          on_click=request_review, args=(st.session_state,plan,kind))
        else:
            st.caption(label + ": hipótese adotada no orçamento da viagem · " + item["name"]
                       + " · câmbio da adoção preservado; não é cotação confirmada.")
            if item["conditions"]:
                with st.expander("Condições da moradia adotada"):
                    for note in item["conditions"]["limitations"]:
                        st.caption(note)
                    if item["conditions"]["contract_terms"]:
                        st.caption(item["conditions"]["contract_terms"])
                    if item["conditions"]["cancellation_terms"]:
                        st.caption(item["conditions"]["cancellation_terms"])
    if dashboard:
        from financial_dashboard_model import dashboard_projection
        from financial_dashboard_ui import render_financial_dashboard
        try:
            view = dashboard_projection(report)
        except ValueError as exc:
            st.warning("Distribuição indisponível: " + str(exc))
            render_recovery_controls()
            return None
        if view is None:
            st.warning("Composição do roteiro indisponível.")
            render_recovery_controls()
            return None
    city = hypothetical_city_name(plan["base_city"], base_options(include_candidates=True))
    recommendation_slot = cash_slot = coverage_slot = None
    if not summary_in_comparison:
        if dashboard:
            with st.container(key="fin06b2_total", border=True, gap="small"):
                st.caption(f'{city} · {report["base_days"] + report["italy_days"]} dias · dois adultos · '
                           f'{report["italy_days"]} dias na Itália + {report["base_days"]} dias na base')
                if grounded:
                    with st.container(key="ux153_headline", gap="small"):
                        primary, secondary = st.columns([1.2, 1], gap="medium")
                        with primary:
                            recommendation_slot = st.container(key="ux153_recommendation", gap="small")
                        with secondary:
                            with st.container(key="ux151_financial_subtotal",gap="small"):
                                st.metric("Subtotal das despesas consideradas", money_brl(report["partial_total_brl"]))
                    st.caption("Estimativa parcial fundamentada · " + str(report["reference_source"]) +
                               " · inclui reserva · preços de 2027 a validar. Não é custo final.")
                    coverage_slot = st.container(key="ux153_coverage", gap="small")
                    cash_slot = st.container(key="ux153_cash", gap="small")
                else:
                    st.metric("Subtotal das despesas consideradas", money_brl(report["partial_total_brl"]))
                    st.caption("Estimativa parcial · " + str(report["reference_source"]) +
                               " · inclui reserva · preços de 2027 a validar. Não é custo final.")
        else:
            # Group the informational summary using native spacing, not CSS
            # overrides on every nested widget. All amounts and caveats stay.
            with st.container(key="ux147_route_summary_"+context,gap="small"):
                st.caption(f'{city} · {report["base_days"] + report["italy_days"]} dias de viagem · '
                           f'{report["base_days"]} dias na base · {report["italy_days"]} dias na Itália · '
                           f'{len(report["destination_ids"])} destinos europeus selecionados.')
                st.metric("Subtotal das despesas consideradas", money_brl(report["partial_total_brl"]))
                st.caption(("Projeção fundamentada · " if grounded else "Referência histórica · ")+"Inclui reserva. Não é custo final, mínimo garantido ou economia confirmada.")
    # Keep material coverage notices between the headline and cash, without
    # duplicating the existing warnings or changing other consumers.
    with (coverage_slot if coverage_slot is not None else nullcontext()):
        if grounded:
            from italy_financial_status_ui import render_italy_projection_status
            render_italy_projection_status(report,key="fin07c_"+context,show_amount=not dashboard,
                                          show_action=not dashboard,compact=context=="simulation")
        if grounded and not summary_in_comparison:
            unknown=[r for r in report["rows"] if r.get("coverage")=="unknown" and r["amount_brl"] is None
                     and not (report.get("italy_estimate_blocker") and r.get("category")=="italy")]
            if unknown:
                italy_pending=[r for r in unknown if r["key"] in ("italy_airport_transfer","italy_other")]
                rest=[r["label"] for r in unknown if r not in italy_pending]
                if italy_pending:
                    labels={"italy_airport_transfer":"atribuição dos traslados de aeroporto",
                            "italy_other":"gastos locais ainda não cobertos"}
                    st.warning("Itália: falta revisar "+ " e ".join(labels[r["key"]] for r in italy_pending)
                               +". Esses valores não estão no subtotal.")
                    if dashboard:
                        from financial_review_handoff import request_review
                        st.button("Revisar custos pendentes da Itália",key="fin_italy_pending_"+context,
                                  on_click=request_review,args=(st.session_state,plan,"italy"))
                    else:
                        st.caption("Revise Traslados e demais custos na hipótese italiana.")
                if rest:
                    st.warning(f"{len(rest)} parcelas sem valor considerado: "+", ".join(rest)+
                               ". Não estão incluídas no subtotal; consulte a memória de cálculo antes de avaliar o orçamento.")
    # Populate only after validating the optional inputs in the details section.
    # On every rerun this slot starts empty, preventing stale or invalid ranges.
    range_summary_slot = None if summary_in_comparison else st.container(key="fin04b_range_summary")
    reserve_slot = st.container(key="fin09d_reserve_"+context) if grounded else None
    state = report["price_state"]
    outing_label = outing_amount_label(report)
    if dashboard:
        reference_view=None
        if adopted or grounded:
            try:
                from route_budget_model import current_itinerary_projection
                reference_view=dashboard_projection(current_itinerary_projection(data,source_live,plan,groups=st.session_state.get("ux48_weekend_groups")))
            except (ValueError,KeyError,TypeError):
                pass
        durability=None
        if adopted:
            from attractions_model import load_attractions
            from continuity_ui import resolve_private_status, _private_store
            durability=resolve_private_status(plan,load_attractions(),store_available=_private_store() is not None)
        render_financial_dashboard(report, plan, view, reference_view=reference_view, durability=durability,
                                   show_reserve=reserve_slot is None,
                                    show_kpis=recommendation_slot is None,
                                    stage_details=cost_details)
        if grounded and reference_view is not None:
            with (history_details if history_details is not None else st).expander("Consultar referência histórica do roteiro, sem adoções"):
                st.caption("Subtotal anterior das parcelas consideradas: "+money_brl(reference_view["total_brl"])+
                           ". Inclui as antigas provisões e referências ilustrativas; escopos diferentes, não calcular economia.")
    elif not summary_in_comparison:
        with st.container(key="ux147_route_resources_"+context,gap="small"):
            reserve_col, outing_col = st.columns(2,gap="small")
            if context=="simulation":
                reserve_col.markdown("Reserva de emergência (já incluída): **" + money_brl(report["reserve_brl"]) + "**")
                outing_col.markdown("Passeios europeus: **" + outing_label + "**")
                st.caption(outing_status_text(report)+" Demais despesas ainda incluem provisões ou hipóteses; não são preços finais.")
            else:
                reserve_col.caption("Reserva de emergência (já incluída)")
                reserve_col.markdown("**" + money_brl(report["reserve_brl"]) + "**")
                outing_col.caption("Passeios europeus")
                outing_col.markdown("**" + outing_label + "**")
                st.caption(outing_status_text(report))
                st.caption("Demais despesas ainda incluem provisões ou hipóteses; não são preços finais.")
    if not summary_in_comparison and report["target_brl"] is not None:
        difference = report["partial_difference_to_target_brl"]
        st.caption("Meta de comparação: " + money_brl(report["target_brl"]) +
                   (" · diferença não comparável: cobertura incompleta" if difference is None else
                    " · diferença aritmética (não é margem disponível): " + money_brl(difference)))
    if not grounded and not dashboard and not summary_in_comparison:
        if not report.get("italy_hypothesis_applied",report["italy_hypothesis_adopted"]):
            reference_days = report["italy_reference_days"]
            italy = next((r for r in report["rows"] if r["label"] == f"Itália (~{reference_days} dias)"), None)
            if italy:
                text = ("Itália: " + money_brl(italy["amount_brl"]) +
                        f' em provisão histórica de cerca de {reference_days} dias; roteiro de {report["italy_days"]} dias.')
                if report["italy_days"] != report["italy_reference_days"]:
                    st.warning(text + " O valor não foi recalculado. Revise a hipótese da Itália em Simulações → Personalizar gastos.")
                else:
                    st.caption(text + " Revise em Simulações → Personalizar gastos.")
        elif report.get("italy_decision_origin")=="automatic":
            st.caption("Itália: estimativa automática do roteiro; "+("provisão histórica compatível mantida." if report.get("italy_historical_fallback") else "despesas e condições pendentes na composição."))
        else:
            st.caption("Itália: hipótese aplicada para a duração atual, incluída no subtotal.")
    if not grounded and not dashboard and not summary_in_comparison and report.get("italy_contingency_brl"):
        st.caption("Lua de mel: base fundamentada "+money_brl(report["italy_contingency_base_brl"])
                   +f' + margem de segurança de {report["italy_contingency_pct"]}% ('
                   +money_brl(report["italy_contingency_brl"])+"). Margem não é preço pesquisado; "
                   "despesas sem preço continuam pendentes.")
    if not dashboard and base_country(plan["base_city"]) != "França":
        st.warning("Base fora da França: provisões herdadas de moradia, alimentação e transporte não são preços locais confirmados.")
    from financial_quote_handoff import plan_scope
    open_outings = ((dashboard and st.session_state.get("fin06b1_outings_open")==plan_scope(plan,st.session_state.get("rec03a_identity")))
                    or (context=="simulation" and open_simulation_outings))
    from hashlib import sha256
    visual_scope=sha256(repr(plan_scope(plan,st.session_state.get("rec03a_identity"))).encode()).hexdigest()[:16]
    can_add_range = bool(report["destination_ids"] and report["pending"])
    if report["removed_manual_outing_delta_brl"]:
        guidance = (
            "Se ainda necessário, informe somente a parcela não coberta na faixa adicional abaixo."
            if can_add_range else
            "O ajuste pertence à simulação da referência histórica. Selecione destinos com despesas pendentes para utilizar a hipótese adicional do roteiro.")
        st.warning("O ajuste manual anterior de passeios (" +
                   money_brl(report["removed_manual_outing_delta_brl"]) +
                   ") não foi transferido automaticamente. " + guidance)
    with (cost_details if cost_details is not None else st).expander("Custos dos passeios",expanded=open_outings):
        city=hypothetical_city_name(plan["base_city"],base_options(include_candidates=True))
        st.caption(f'{city} · {report["base_days"]} dias na base · dois adultos. '
                   "Despesas sem preço não são zero; custos compartilhados aparecem na viagem.")
        items=outing_consultation_rows(report)
        from ux_shared_ui_presentation import destination_flags, flagged_destination_name
        from attractions_model import load_attractions
        try:
            flags=destination_flags(load_attractions()["destinations"]) if items else {}
        except (OSError,ValueError,KeyError,TypeError):
            # Decorative metadata must never make the financial report unavailable.
            flags={}
        selected=None
        selected_group=None
        if items:
            st.dataframe([{"Viagem ou passeio":flagged_destination_name(v["name"],k[1],flags) if k[0]=="destination" else v["name"],
                "Valor considerado":(money_brl(v["amount"])+(" · compartilhado" if k[0]=="group" and v["overlap"] else " · agregado" if v["overlap"] else "")) if v["amount"] is not None else "A pesquisar",
                "Cobertura":"Parcial / a revisar" if v["amount"] is not None else "Não quantificada",
                "Principal pendência":_outing_pending_label(v)} for k,v in items.items()],
                hide_index=True,width="stretch")
            selected=st.selectbox("Consultar passeio ou viagem",list(items),
                format_func=lambda k:items[k]["name"],
                **widget_state("ux146_outing_"+context+"_"+visual_scope,next(iter(items)),lambda v:v in items))
            selected=selected if selected in items else next(iter(items))
            selected_group=selected[1] if selected[0]=="group" else None
        else:
            st.caption("Nenhum passeio europeu selecionado.")
        if selected_group is not None:
            from ux48_weekend_groups_model import STRATEGY_LABELS
            st.markdown("**Despesas compartilhadas por viagem**")
            for gid,group in report["group_details"].items():
                if gid!=selected_group:
                    continue
                st.markdown("**"+group["name"]+"** · "+STRATEGY_LABELS[group["scope"]["strategy"]])
                st.caption("Subtotal parcial da viagem: "+(money_brl(group["total_known_brl"]) if group["total_known_brl"] is not None and not items[selected]["overlap"] else "A pesquisar")+
                           " · Compartilhado: "+(money_brl(group["known_brl"]) if group["known_brl"] is not None else "A pesquisar")+
                           " · Destinos: "+(money_brl(group["destination_known_brl"]) if group["destination_known_brl"] is not None and not items[selected]["overlap"] else "A pesquisar")+
                           ". A soma é apenas uma visão do ledger, não outro custo.")
                by_occurrence={row["occurrence_id"]:row for row in group["breakdown"]}
                names={k:d["name"] for k,d in report["destination_details"].items()}
                names[plan["base_city"]]=city
                def place_label(v):
                    return names.get(v,v.replace("_"," ").title())
                st.dataframe([{"Trecho":place_label(leg["origin_id"])+" → "+place_label(leg["destination_id"]),
                               "Dia":leg["day"] or ("No intervalo da viagem" if leg["reference"] else "A definir"),
                               "Moeda / casal":(f'{leg["reference"]["currency"]} {leg["reference"]["couple_amount"]:g}'
                                                if leg["reference"] else "A pesquisar"),
                               "Valor":money_brl(by_occurrence[f'{gid}:leg:{leg["sequence"]}']["amount_brl"])
                                       if f'{gid}:leg:{leg["sequence"]}' in by_occurrence else "A pesquisar",
                               "Condição":leg["reason"],"Fonte":leg["reference"]["source_url"] if leg["reference"] else None}
                              for leg in group["legs"]],hide_index=True,width="stretch",
                              column_config={"Fonte":st.column_config.LinkColumn("Fonte",display_text="Consultar")})
                for row in group["breakdown"]:
                    if row["kind"]=="extra_hotel":
                        st.caption(f'{row["quantity"]} noite(s) · {place_label(row["overnight_location_id"])} · '+money_brl(row["amount_brl"]))
                if group["pending"]:
                    with st.expander("Pendências da viagem"):
                        for pending in group["pending"]:
                            st.caption("• "+pending)
        destination_details=report.get("destination_details",{})
        dest=None
        if selected_group is not None:
            members=[d for d in items[selected]["members"] if d in destination_details and
                     ("destination",d) not in items]
            if members:
                dest=st.selectbox("Destino da viagem",members,format_func=lambda d:destination_details[d]["name"],
                    **widget_state("ux146_member_"+context+"_"+visual_scope+"_"+selected_group,members[0],lambda v:v in members))
        elif selected:
            dest=selected[1]
        if destination_details and st.checkbox("Detalhar componentes por destino",key="fin06c2_components_"+context+"_"+scope):
            _render_outing_components(report,flags=flags)
        for dest, detail in ((dest,destination_details[dest]),) if dest in destination_details else ():
            with st.container(key="ux146_selected_outing_detail_"+context,gap="small"):
                st.markdown("### Detalhe · "+flagged_destination_name(detail["name"],dest,flags))
                with st.container(key="ux155_outing_summary_"+context,border=True,gap="xxsmall"):
                    value = detail["known_brl"]
                    st.markdown("**Parcelas consideradas: "+(money_brl(value) if value is not None else "A pesquisar")+"**")
                    if value is None:
                        st.caption("Nenhum valor monetário conhecido; não significa custo zero.")
                    st.caption("Custos da viagem compartilhados não são repetidos neste destino." if detail.get("group_id") else "Parcelas conhecidas do destino.")
                    if detail["pending"]:
                        st.markdown("**Pendências: "+_outing_pending_label({"pending":detail["pending"],"overlap":False})+"**")
                    if detail["free_visits"]:
                        st.caption("Sem ingresso aplicável: "+", ".join(detail["free_visits"]))
                if detail["pending"] or detail["conditional"]:
                    with st.expander("Pendências e condições do destino"):
                        for pending in detail["pending"]:
                            st.caption("• "+pending)
                        for condition in detail["conditional"]:
                            st.caption("• "+condition)
                if detail["breakdown"]:
                    st.dataframe([{"Despesa":r["item"],"Valor considerado":money_brl(r["amount_brl"]) if r.get("amount_brl") is not None else "Não discriminado em reais",
                        "Referência":f'{r["currency"]} {r["known_eur"]:g}',
                        "Cobertura":{"partial":"Parcial","complete":"Completa no escopo","unknown":"Desconhecida"}.get(r.get("coverage"),"Escopo a conferir"),
                        "Origem":{"estimate":"Estimativa","published_price":"Preço publicado","manual":"Manual"}.get(r.get("evidence_kind"),"Referência"),
                        "Decisão":{"adopted":"Adotada","automatic":"Automática"}.get(r.get("decision_origin"),"Referência sem adoção")}
                        for r in detail["breakdown"]],hide_index=True,width="stretch")
                    with st.expander("Fontes das despesas consideradas"):
                        for item in detail["breakdown"]:
                            st.caption(item["item"]+" · "+str(item.get("checked_at") or "data não informada"))
                            for url in dict.fromkeys([item.get("source_url"),*(item.get("source_urls") or [])]):
                                if url:
                                    st.markdown(f"[Consultar fonte]({url})")
                _render_destination_references(report,dest,detail,context,scope)
                _render_directional_choice(plan, dest, detail, context, adopted,
                                           editable=result is None and not detail["grouping_unresolved"] and not detail.get("financial_selection",{}).get("dates_incompatible"))
    if can_add_range:
        with (cost_details if cost_details is not None else st).expander("Faixa com hipóteses adicionais dos passeios"):
            st.caption("Informe uma faixa para despesas ainda não incluídas acima, sem repetir "
                       "bilhetes conhecidos, alimentação diária ou moradia principal. "
                       "Esta faixa é uma hipótese sua, não uma cotação pesquisada.")
            enabled = st.checkbox("Incluir faixa hipotética",
                                  **widget_state("fin04a_range_" + scope, False, lambda v: type(v) is bool))
            if enabled:
                _prepare_complementary_range(report, scope, eur_fx, chf_fx)
                c1, c2 = st.columns(2)
                def valid_amount(value):
                    return value is None or (type(value) in (int, float) and 0 <= value <= 10000000)
                low = c1.number_input("Adicional mínimo (R$)", min_value=0., max_value=10000000.,
                                      value=None, step=100.,
                                      **widget_state("fin04a_low_" + scope, None, valid_amount))
                high = c2.number_input("Adicional máximo (R$)", min_value=0., max_value=10000000.,
                                       value=None, step=100.,
                                       **widget_state("fin04a_high_" + scope, None, valid_amount))
                if low is None or high is None:
                    st.caption("Informe os dois valores; campos vazios não significam zero.")
                else:
                    try:
                        report = route_budget_projection(plan, basis, pending_range=(low, high), **kwargs)
                    except ValueError as exc:
                        st.warning(str(exc))
                    else:
                        st.caption("Faixa válida. Consulte o resultado junto ao subtotal no início da seção.")
    with (details_container if details_container is not None else nullcontext()):
        if dashboard:
            render_orphans()
        if report.get("private_quote_status"):
            from financial_adoption_model import remove_private_quote_adoption
            with (cost_details if cost_details is not None else st).expander("Cotações vinculadas ao roteiro"):
                for pointer in adopted.get("private_quotes",[]):
                    quote_id=pointer["quote_id"]
                    _,dest,service=pointer["scope"][3]
                    status=report["private_quote_status"].get(quote_id,{})
                    st.caption(f'{dest} · {service}: '+("Adotada e considerada" if status.get("state")=="adopted" else
                               "A revisar; preço anterior não utilizado"))
                    if result is None:
                        st.button(f"Remover adoção de {dest} · {service}",key="fin12_quote_remove_"+context+"_"+quote_id,
                                  on_click=remove_private_quote_adoption,args=(st.session_state,plan,quote_id))
        if dashboard and core_adopted:
            with (cost_details if cost_details is not None else st).expander("Hipóteses adotadas no orçamento atual"):
                st.caption("Decisões independentes das simulações. Não são reservas. Use o salvamento privado para recuperá-las.")
                for kind in core_adopted:
                    item=report.get("adoption_status",{}).get(kind,{})
                    st.markdown("**"+LABELS[kind]+"**")
                    if item.get("state")=="review":
                        st.caption(item["reason"]+(". Estimativa reavaliada; decisão anterior não aplicada." if grounded else ". Provisão histórica mantida até revisão."))
                    elif item:
                        st.caption(item["name"]+" · câmbio da adoção preservado.")
                    for note in (item.get("conditions") or {}).get("limitations",[]):
                        st.caption(note)
                    for field in ("contract_terms","cancellation_terms"):
                        if (item.get("conditions") or {}).get(field):
                            st.caption(item["conditions"][field])
        with (evidence_details if evidence_details is not None else st).expander("Composição detalhada das despesas", expanded=context == "details"):
            st.caption("Premissas de consumo: " + str(report["reference_label"]) + " · " + report["reference_source"] +
                       " · valores considerados conforme origem e cobertura de cada parcela.")
            rows = report["rows"]
            st.dataframe([{"Categoria": row["label"],
                           "Valor considerado": outing_label if row["key"] == "excursions" else brl(
                               row["amount_brl"], missing="Não aplicável" if row.get("coverage")=="not_applicable" else "A pesquisar"),
                           "Origem": row["origin"]} for row in rows],
                         hide_index=True, width="stretch", height=min(650, 38 + 35 * len(rows)))
            if grounded:
                _render_evidence_memory(report)
            chart_rows = [{"Categoria": row["label"], "Valor (R$)": float(row["amount_brl"])}
                          for row in rows if row["amount_brl"] is not None and (row["key"] != "excursions" or state == "partial")]
            if chart_rows and not dashboard:
                st.bar_chart(chart_rows, x="Categoria", y="Valor (R$)", horizontal=True, height=300)
                st.caption("Distribuição das parcelas consideradas; despesas sem preço não são barras de valor zero.")
                if any(row["Valor (R$)"] < 0 for row in chart_rows):
                    st.caption("Valores negativos são deduções de despesas já cobertas, não receitas.")
            if report["destination_names"]:
                st.caption("Destinos: " + ", ".join(report["destination_names"]))
            if report["free_visits"]:
                st.caption("Visitas externas/públicas sem ingresso aplicável: " + ", ".join(report["free_visits"]) +
                           ". Não significa que transporte ou outras atividades sejam gratuitos.")
        if not dashboard and not summary_in_comparison:
            if report["deposit_brl"] is None:
                st.caption("Caução desconhecida e fora do subtotal.")
            else:
                st.caption("Caução conhecida, fora do subtotal: " + money_brl(report["deposit_brl"]) + ".")
        with (history_details if history_details is not None else st).expander("Conciliação e referências consideradas"):
            st.caption("Rubrica de passeios retirada integralmente: " + money_brl(report["removed_outing_amount_brl"]) +
                       " · provisão proporcional de partida: " + money_brl(report["inherited_outing_provision_brl"]) +
                       " · ajuste manual anterior: " + money_brl(report["removed_manual_outing_delta_brl"]) +
                       " · excedente conhecido anterior: " + money_brl(report["removed_catalog_excess_brl"]) +
                       ". Nenhuma dessas parcelas é somada automaticamente aos novos bilhetes.")
            st.caption(f'Câmbio: R$ {eur_fx:g}/€ e R$ {chf_fx:g}/CHF. '+
                       ("Ida e retorno independentes, referências automáticas ou adotadas; agrupamentos sem percurso definido não somados. "
                        if use_researched_outings else "Referências direcionais adotadas ou ida e volta histórica ilustrativa para o casal. "
                        "Destinos são calculados independentemente; agrupamentos podem mudar os custos. ")+
                       "Não confirma retorno, descontos ou tarifa de 2027.")
            if report["breakdown"]:
                st.dataframe([{"Item": r["item"], "Moeda": r["currency"],
                               "Valor de referência": r["known_eur"], "Condição": r["condition"]}
                              for r in report["breakdown"]], hide_index=True, width="stretch")
        with (evidence_details if evidence_details is not None else st).expander("Memória das demais despesas"):
            for row in report["rows"]:
                if row["key"] != "excursions":
                    st.text(row["label"] + " — " + row["detail"])
        with (evidence_details if evidence_details is not None else st).expander("Custos pendentes e condições"):
            if not report["destination_ids"]:
                st.caption("Nenhum passeio europeu selecionado; o subtotal não inclui visitas futuras.")
            else:
                st.caption("Despesas e logística dos passeios a verificar:")
                for item in report["pending"]:
                    st.text("• " + item)
                if report["conditional"]:
                    st.caption("Condições das referências:")
                    for item in report["conditional"]:
                        st.text("• " + item)
            st.caption("Outras despesas da viagem ainda dependem de validação:")
            for item in report["other_pending"]:
                if not item.startswith(("Passeios do roteiro oficial:", "Bilhetes do roteiro oficial", "Passeios:")):
                    st.text("• " + item)
    if not summary_in_comparison and report["conditional_range_brl"] is not None:
        with range_summary_slot:
            a, b = report["conditional_range_brl"]
            st.markdown("Com adicionais hipotéticos: **" + money_brl(a) +
                        " – " + money_brl(b) + "**.")
            st.caption("Somente os adicionais hipotéticos dos passeios foram somados. Não é previsão probabilística; outras despesas ainda podem variar.")
            if report["range_difference_to_target_brl"] is not None:
                a, b = report["range_difference_to_target_brl"]
                st.caption("Diferença da faixa hipotética para a meta: " + money_brl(a) + " a " + money_brl(b) + ".")
    if reserve_slot is not None:
        from financial_dashboard_ui import render_planning_reserve
        with reserve_slot:
            render_planning_reserve(report,plan,summary_slot=recommendation_slot,cash_slot=cash_slot)
    return report



def _render_destination_references(report,dest,detail,context,scope):
    """Only selected reference conditions, preserving every source and unit."""
    from outing_cost_evidence import lunch_replacement_reference
    refs=[]
    for ref in detail.get("selected_ticket_research",[]):
        price=ref["amount"]*(2 if ref["unit"]=="person" else 1)
        refs.append(("Acesso opcional" if ref["status"]=="conditional" else "Ingresso",
                     f'{ref["currency"]} {price:g} / casal',ref))
    for ref in detail.get("dining_references",[]):
        price=ref["amount"]*(2 if ref["unit"]=="person" else 1)
        refs.append(("Alimentação contextual",f'{ref["currency"]} {price:g} / casal',ref))
    labels={"person_day":"casal/dia","group_day":"grupo/dia","person_oneway":"casal/trecho",
            "person_ticket":"casal/bilhete","room_night":"quarto/noite"}
    for ref in detail.get("complementary_references",[]):
        lo,hi=ref["couple_unit_min"],ref["couple_unit_max"]
        price=f"{lo:g}" if lo==hi else f"{lo:g}–{hi:g}"
        label={"local_transport":"Transporte local","extra_hotel":"Pernoite externo"}.get(ref["category"],"Referência complementar")
        refs.append((label,f'{ref["currency"]} {price} / {labels[ref["unit"]]}',ref))
    if not refs:
        return
    st.markdown("**Referências pesquisadas** · "+str(len(refs)))
    from formatting import html_safe
    # Read-only semantic rows reflow on narrow displays without hiding the
    # price, original unit, incidence, reference identity or consultation date.
    st.markdown('<div class="ux155-reference-list">'+''.join(
        '<div class="ux155-reference-row"><div><strong>'+html_safe(name)+'</strong>'
        '<small>'+html_safe(f"Ref. {i+1:02d} · "+str(ref.get("verified_at") or "Data não informada"))+'</small>'
        '</div><div><strong>'+html_safe(price)+'</strong><small>'+
        ("Considerada" if ref.get("included_in_budget") else "Não somada")+
        '</small></div></div>' for i,(name,price,ref) in enumerate(refs))+'</div>',unsafe_allow_html=True)
    with st.expander("Fontes e condições das referências"):
        options=list(range(len(refs)))
        idx=st.selectbox("Consultar referência do passeio",options,
            format_func=lambda i:f"{refs[i][0]} · {refs[i][1]} · Ref. {i+1:02d}",
            **widget_state("ux146_outing_ref_"+context+"_"+scope+"_"+dest,0,lambda v:v in options))
        if idx not in options:
            idx=0
        name,price,ref=refs[idx]
        st.caption(name+" · "+price+" · "+ref["validity_period"])
        st.caption("Consulta: "+str(ref.get("verified_at") or "Data não informada"))
        st.caption(ref["notes"])
        st.markdown(f'[Consultar fonte]({ref["source_url"]})')
        for i,url in enumerate(ref.get("additional_source_urls",[]),1):
            st.markdown(f"[Fonte complementar {i}]({url})")
        if ref.get("included_in_budget") and "planning_unit_amount" in ref:
            st.caption(f'Incluído como hipótese: {ref["currency"]} {ref["planning_unit_amount"]:g} × {ref["quantity"]} · {ref["scope_note"]}')
        if ref.get("category")=="dining":
            st.caption("FIN09A já inclui alimentação. Somente o diferencial da ocasião substituída pode ser adicional.")
            delta=lunch_replacement_reference(report,ref)
            if delta is None and ref.get("excluded_weekdays"):
                st.caption("Diferencial não disponível se o calendário ou a referência de almoço não forem compatíveis.")
            if delta is not None:
                st.caption("Hipótese de substituir um almoço simples já previsto: "+
                    money_brl(delta["alternative_brl"])+" − "+money_brl(delta["baseline_brl"])+
                    " = "+money_brl(delta["difference_brl"])+" de adicional, sem bebida nem sobremesa novas. Não somado automaticamente.")
    st.caption("Referências não somadas podem orientar a preparação global de adicionais, sem duplicar o orçamento.")


def _render_directional_choice(plan, dest, detail, context, adopted, *, editable):
    """No default tariff selection, no assumed symmetric return or discount."""
    from hashlib import sha256
    from financial_adoption_model import adopt_fare, remove_fare
    refs = detail.get("directional_references")
    existing = adopted.get("fares", {}).get(dest)
    if detail["fare_adoption_state"] == "review":
        st.warning("Hipótese anterior incompatível; selecione novamente as referências.")
    if detail.get("grouping_unresolved"):
        st.warning("Viagem agrupada: não adote bilhetes independentes sem revisar o percurso.")
    regular_context=detail.get("financial_selection",{}).get("regular_direction_context",())
    regional_products=(refs or {}).get("regional_alternatives",[])
    if regular_context or regional_products:
        with st.expander("Referências de transporte e alternativas regionais"):
            for ref in regular_context:
                label="Ida" if ref["direction"]=="outbound" else "Retorno"
                state="Incluída no subtotal" if ref["included_in_budget"] else "Referência contextual, não somada"
                st.markdown(f'[{label}: tarifa normal observada]({ref["source_url"]}) · {ref["currency"]} {ref["couple_amount"]:g} para dois · {state}')
                st.caption(f'Data observada: {ref["observed_date"]} · {ref["conditions"]} Não é opção do editor histórico em EUR.')
            for product in regional_products:
                unit={"group_day":"dia","person_day":"dia","person_roundtrip":"ida e volta"}[product["price_unit"]]
                st.markdown(f'Alternativa regional não somada: [{product["name"]}]({product["source_url"]}) · {product["currency"]} {product["couple_amount"]:g} para o casal / {unit}'+
                            (" (desde)" if product["price_kind"]=="from" else ""))
                st.caption(product["validity"]+" · "+product["geography"]+" · "+product["conditions"]+
                           " · Não é tarifa direcional, não acumular com bilhetes cobertos.")
    if not refs:
        return
    choices = {}
    suffix = sha256(repr((plan["base_city"], plan["departure_date"], plan["total_days"],
                         plan["italy_days"], dest, refs)).encode()).hexdigest()[:14]
    key = "fin06b_fare_" + context + "_" + suffix
    for direction, label in (("outbound", "Ida"), ("inbound", "Retorno")):
        section = refs.get(direction) or {}
        bounds = section.get("range_eur")
        candidates = section.get("references", [])
        if not bounds:
            st.caption(label + (": sem referência histórica em EUR no editor de adoção."
                if any(r["direction"]==direction for r in detail.get("financial_selection",{}).get("regular_direction_context",()))
                else ": sem referência monetária direcional qualificada."))
            choices[direction] = None
            continue
        st.caption(f"{label}: €{bounds[0]:g}–{bounds[1]:g} para dois · referência histórica, não cotação.")
        if editable:
            def label_option(i, options=candidates):
                if i is None:
                    return "Não incorporar este sentido"
                item = options[i]
                return f'€{item["couple_eur"]:g} · {item.get("observed_date") or "data histórica"} · Ref. {i+1:02d}'
            prior=(existing or {}).get("choices",{}).get(direction)
            default=1+candidates.index(prior) if prior in candidates else 0
            options=[None,*range(len(candidates))]
            idx = st.selectbox(label + " — referência a adotar",options,
                               format_func=label_option,**widget_state(key+"_"+direction,
                                   options[default],lambda v:v in options))
            choices[direction] = candidates[idx] if idx is not None else None
            if choices[direction] is not None:
                item = choices[direction]
                st.caption("Consulta: " + str(item["checked_at"]) + " · " +
                           str(item.get("brand") or "marca não documentada") + " · classe " +
                           str(item.get("fare_class") or "não documentada"))
                st.caption("Estações: " + str(item.get("origin_station") or "não documentada") +
                           " → " + str(item.get("destination_station") or "não documentada"))
                st.caption("Condições: " + str(item.get("conditions") or "não documentadas") +
                           " · tarifa inicial, elegibilidade e disponibilidade não verificadas.")
    if refs.get("two_direction_eur") and all((refs.get(d) or {}).get("range_eur") is not None
                                              and (refs.get(d) or {}).get("references")
                                              for d in ("outbound","inbound")):
        low, high = refs["two_direction_eur"]
        st.caption(f"Soma indicativa de sentidos independentes: €{low:g}–{high:g}; datas e condições podem diferir.")
    if editable and any(choices.values()):
        st.caption("A escolha prevalece neste sentido; o outro pode utilizar estimativa automática compatível."
                   if "financial_selection" in detail else
                   "A escolha substitui toda a tarifa ilustrativa anterior deste destino; sentido não escolhido permanece pendente.")
        if st.button("Adotar referência de transporte · " + detail["name"], key=key + "_apply"):
            try:
                adopt_fare(st.session_state, plan, dest, choices)
            except ValueError as exc:
                st.warning(str(exc))
            else:
                for direction in ("outbound","inbound"):
                    st.session_state.pop(key+"_"+direction+"_shadow",None)
                st.rerun()
    if existing and (editable or (context != "simulation" and detail.get("grouping_unresolved"))):
        st.button("Remover hipótese de transporte · " + detail["name"], key=key + "_remove",
                  on_click=remove_fare, args=(st.session_state, plan, dest))


def _prepare_complementary_range(report, scope, eur_fx, chf_fx):
    """Copy an explicit unit-based hypothesis into the existing FIN04A range."""
    from outing_cost_evidence import complementary_range,lunch_replacement_reference
    available={}
    lunches={}
    for dest, detail in report.get("destination_details", {}).items():
        if detail.get("grouping_unresolved") or detail.get("financial_selection",{}).get("dates_incompatible"):
            continue
        for ref in detail.get("dining_references",[]):
            delta=lunch_replacement_reference(report,ref)
            if delta is not None:
                lunches.setdefault(dest,[]).append((ref,delta))
        for ref in detail.get("complementary_references", []):
            if ref.get("included_in_budget"):
                continue  # Already in the same ledger; never transfer it as an extra.
            # A hotel in the base itself would duplicate the principal stay.
            if ref["category"]=="extra_hotel":
                from destination_identity import outing_destination_id
                if (outing_destination_id(dest)==outing_destination_id(report["base_id"])
                        or (detail.get("directional_references") or {}).get("kind")=="dated_day"):
                    continue
            available.setdefault((dest, ref["category"]), []).append(ref)
    if not (available or lunches) or not st.checkbox("Preparar adicionais pesquisados", key="fin04a_prepare_"+scope):
        return
    st.caption("Escolha uma alternativa por destino e categoria e informe a quantidade de unidades. Não soma automaticamente passes, descontos ou pernoites.")
    chosen=[]
    for (dest, category), refs in sorted(available.items()):
        key="fin04a_extra_"+scope+"_"+dest+"_"+category
        labels={"Não incluir":None}
        for ref in refs:
            labels[f'{ref["id"]} · {ref["currency"]} {ref["couple_unit_min"]:g}–{ref["couple_unit_max"]:g} · {ref["validity_period"]}']=ref
        label=st.selectbox(dest+" · "+("Transporte local" if category=="local_transport" else "Pernoite externo"),
                           list(labels), key=key)
        ref=labels[label]
        if ref is not None:
            st.caption(ref["notes"])
            qty=st.number_input("Quantidade de unidades para o casal", min_value=0, max_value=100,
                                value=0, step=1, key=key+"_"+ref["id"]+"_qty")
            if qty:
                chosen.append((ref,int(qty)))
    from decimal import Decimal
    meal_choices=[]
    for dest,options in sorted(lunches.items()):
        # One replacement per selected destination, not one meal per night.
        labels={"Não substituir":None}
        for ref,delta in options:
            restriction=" · confirmar dia permitido" if ref.get("excluded_weekdays") else ""
            labels[f'{ref["currency"]} {ref["amount"]:g}/adulto · adicional {money_brl(delta["difference_brl"])}'+restriction]= (ref,delta)
        label=st.selectbox(dest+" · Substituir um almoço simples já previsto",list(labels),
                           key="fin04a_lunch_"+scope+"_"+dest)
        if labels[label] is not None:
            meal_choices.append(labels[label])
    if meal_choices and len(meal_choices)>min(d["max_couple_lunches"] for _,d in meal_choices):
        st.warning("Mais substituições do que almoços simples previstos no orçamento.")
        return
    if not chosen and not meal_choices:
        return
    low,high=complementary_range(chosen,eur_fx,chf_fx) if chosen else (0,0)
    difference=sum((d["difference_brl"] for _,d in meal_choices),Decimal(0))
    low=float(Decimal(str(low))+difference)
    high=float(Decimal(str(high))+difference)
    if meal_choices:
        st.caption("Somente a diferença de almoços simples já previstos: "+money_brl(difference)+
                   ". Confirme a ocasião escolhida e o funcionamento do local; não representa reserva.")
    st.caption("Adicional pesquisado parcial: "+money_brl(low)+" – "+money_brl(high)+". Outros custos podem continuar desconhecidos.")
    from hashlib import sha256
    signature=sha256(repr((scope,chosen,meal_choices,eur_fx,chf_fx)).encode()).hexdigest()[:16]
    confirmed=st.checkbox("Verifiquei que não duplica bilhetes, passes, refeições nem moradia já contabilizados.",
                          key="fin04a_confirm_extra_"+signature)
    existing=tuple(st.session_state.get("fin04a_"+field+"_"+scope+"_shadow") for field in ("low","high"))
    replacing=any(v is not None for v in existing) and existing!=(low,high)
    replace_confirmed=True
    if replacing:
        st.warning("Já existe uma faixa hipotética preenchida. A transferência substitui seus dois valores; não soma os adicionais à faixa anterior.")
        replace_signature=sha256(repr((signature,existing)).encode()).hexdigest()[:16]
        replace_confirmed=st.checkbox("Confirmo a substituição da faixa anterior.",key="fin04a_replace_extra_"+replace_signature)
    if st.button("Substituir faixa hipotética" if replacing else "Transferir para faixa hipotética",
                 key="fin04a_copy_extra_"+signature,disabled=not (confirmed and replace_confirmed)):
        for field,value in (("low",low),("high",high)):
            st.session_state["fin04a_"+field+"_"+scope+"_shadow"]=float(value)
        st.caption("Faixa preenchida como hipótese editável; não altera decisões adotadas ou valores persistidos.")


def _render_outing_components(report, *, flags=None):
    """Present the existing ledger, not a second financial projection."""
    def amounts(rows):
        from collections import defaultdict
        from decimal import Decimal
        totals=defaultdict(Decimal)
        for row in rows:
            totals[row["currency"]]+=Decimal(str(row["known_eur"]))
        return " + ".join(f"{cur} {value:.2f}" for cur,value in sorted(totals.items())) if totals else "Pendente"
    from ux_shared_ui_presentation import flagged_destination_name
    flags=flags or {}
    records=[]
    for dest,d in report["destination_details"].items():
        rows=d["breakdown"]
        legs={direction:amounts([r for r in rows if r.get("kind")=="rail_direction" and r.get("direction")==direction])
              for direction in ("outbound","inbound")}
        from destination_identity import outing_destination_id
        local=outing_destination_id(dest)==outing_destination_id(report["base_id"])
        if d.get("group_id"):
            legs=dict.fromkeys(legs,"Consultar despesas da viagem")
        elif local:
            legs=dict.fromkeys(legs,"Não aplicável (interurbano)")
        legacy=[r for r in rows if r.get("kind")=="legacy_roundtrip"]
        admissions=[r for r in rows if r.get("kind")=="admission"]
        known_admissions=len(admissions)+len(d["free_visits"])
        admission_text=amounts(admissions) if admissions else (
            "Sem ingresso aplicável" if d["free_visits"] else "Pendente")
        if known_admissions<len(d["attraction_ids"]) and known_admissions:
            admission_text+=" · outras atividades pendentes"
        refs=d.get("complementary_references",[])
        local_refs=sum(r["category"]=="local_transport" for r in refs)
        hotel_refs=sum(r["category"]=="extra_hotel" for r in refs)
        hotels=[r for r in rows if r.get("kind")=="extra_hotel"]
        kind=(d.get("directional_references") or {}).get("kind")
        researched=report.get("outing_estimate_coverage") is not None
        records.append({"Destino":flagged_destination_name(d["name"],dest,flags),("Ida considerada" if researched else "Ida adotada"):legs["outbound"],
            ("Retorno considerado" if researched else "Retorno adotado"):legs["inbound"],
            "Ida/volta legada (ilustração)":amounts(legacy) if legacy else "—",
            "Atrações consideradas":admission_text,
            "Urbano / última milha":f"{local_refs} referência(s); revisar cobertura" if local_refs else "Revisar cobertura",
            "Pernoite externo":(amounts(hotels)+" · hipótese sazonal" if hotels else
                "Não aplicável à visita local" if local else
                "Não indicado na visita de um dia" if kind=="dated_day" else
                f"{hotel_refs} referência(s); necessidade a verificar" if hotel_refs else "A verificar se necessário"),
            "Subtotal do ledger":money_brl(d["known_brl"]) if d["known_brl"] is not None else "Desconhecido",
            "Agrupamento":"Estratégia definida · custos no grupo" if d.get("group_id") else "Revisar" if d["grouping_unresolved"] else "Não confirmado"})
    st.dataframe(records,hide_index=True,width="stretch",
                 column_order=["Destino", "Ida considerada" if researched else "Ida adotada",
                               "Retorno considerado" if researched else "Retorno adotado",
                               "Atrações consideradas","Subtotal do ledger","Agrupamento",
                               "Urbano / última milha","Pernoite externo","Ida/volta legada (ilustração)"] if records else None,
                 column_config={"Destino":st.column_config.TextColumn("Destino",width="medium"),
                                "Atrações consideradas":st.column_config.TextColumn("Atrações consideradas",width="medium"),
                                "Subtotal do ledger":st.column_config.TextColumn("Subtotal do ledger",width="medium")})
    st.caption("Valores por moeda antes de conversão; subtotal usa o mesmo ledger. "+
               ("Sentidos automáticos e adotados são distinguidos nas fontes; complementos sem escopo não somados. "
                if report.get("outing_estimate_coverage") is not None else
                "Ida/volta legada não representa preços independentes. Referências novas só entram nos valores adotados após sua escolha. ")+
               "Adicionais FIN04A são separados e não alteram esse subtotal.")


def _render_evidence_memory(report):
    """Expose the actual ledger, not a second estimate."""
    labels={"partial":"Parcial","unknown":"Desconhecida","complete":"Completa no escopo",
            "not_applicable":"Não aplicável"}
    records=[]
    for row in report["rows"]:
        coverage=row.get("coverage")
        if not coverage:
            continue
        records.append({"Parcela":row["label"],"Cobertura":labels.get(coverage,coverage),
                        "Origem":row["origin"],"Limitações":row["detail"]})
    if records:
        st.caption("Cobertura por parcela · preço ausente não é zero; cobertura completa não confirma 2027.")
        st.dataframe(records,hide_index=True,width="stretch")
    sources=[]
    for row in report["rows"]:
        for ref in row.get("provenance",()):
            if not isinstance(ref,dict):
                continue
            sources.append({"Parcela":row["label"],"Referência":str(ref.get("reference_id") or ref.get("item") or ""),
                "Fonte":ref.get("source_url") or ", ".join(ref.get("source_urls",[])),
                "Consulta":ref.get("checked_at"),"Moeda":ref.get("currency"),
                "Unidade":ref.get("unit"),"Quantidade":str(ref.get("quantity","")),
                "Câmbio":str(ref.get("fx","")),"Valor considerado":brl(ref.get("amount_brl"),missing="A pesquisar")})
    if sources:
        st.caption("Evidências efetivamente consideradas · os valores já estão no subtotal.")
        st.dataframe(sources,hide_index=True,width="stretch")
