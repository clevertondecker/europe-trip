"""FIN05A presentation: compact dashboard, using the existing route projection."""
import streamlit as st
from base_scenario_model import base_options, hypothetical_city_name, base_country
from data_model import money_brl
from formatting import html_safe
from rec08_economic_comparison_model import housing_window
from ux_shared_ui_presentation import kpi_cards, section_heading
from ux64_navigation_model import select_public_task
from financial_quote_handoff import open_financial_quotes


def _amount(group):
    if group is None or (group["missing"] and not group["amount_brl"]):
        return "A pesquisar"
    if group["no_selection"]:
        return "Não selecionado"
    return money_brl(group["amount_brl"]) + (" + pendências" if group["missing"] else "")


def render_financial_priorities(priorities, *, official=False):
    """Same priority presentation for the saved plan and simulated alternative."""
    for item in priorities:
        st.markdown("**" + item["title"] + "**")
        value = item["amount_brl"]
        status = item["status"]
        if value is not None:
            status += " · Valor considerado: " + money_brl(value)
        else:
            status += " · Valor não quantificado"
        st.caption(status)
        action = item["action"]
        if official and item["key"] in ("italy", "flight"):
            action = "Use o cartão correspondente acima para abrir a revisão. " + action
        st.caption(item["fact"] + " " + action)
    if not priorities:
        st.caption("Nenhuma prioridade específica identificada; consulte as limitações na memória de cálculo.")


def _render_decision_cards(report, plan, view, reference_view=None):
    from financial_review_handoff import request_review
    from financial_adoption_model import remove_adoption
    st.markdown("#### Revise as estimativas da sua viagem")
    st.caption("Hipóteses e provisões, não preços contratados. Salve as decisões pelo controle privado do planejamento.")
    cards = (("flight","Passagens","Revisar estimativa"),
             ("italy","Lua de mel","Revisar custos italianos"),
             ("food","Alimentação","Personalizar consumo"),
             ("housing","Moradia","Consultar imóveis"),
             ("outings","Passeios","Consultar custos por destino"))
    statuses=report.get("adoption_status",{})
    for key,title,action in cards:
        group=view["by_key"].get(key)
        if group is None:
            continue
        status=statuses.get(key,{})
        with st.container(border=True):
            left,right=st.columns([3,2])
            left.markdown("**"+title+"**")
            right.markdown("**"+_amount(group)+"**")
            if status.get("state")=="review":
                left.caption("Precisa de revisão · provisão mantida")
                st.caption(status["reason"])
            elif status.get("state")=="adopted":
                left.caption("Hipótese adotada · "+" · ".join(group["states"]))
                st.caption(status["name"])
            else:
                left.caption(" · ".join(group["states"]))
            prior=(reference_view or {}).get("by_key",{}).get(key)
            if prior is not None and (group["amount_brl"]!=prior["amount_brl"] or (key=="housing" and status.get("state")=="adopted")):
                delta=group["amount_brl"]-prior["amount_brl"]
                right.caption("Referência sem adoções: "+_amount(prior))
                right.caption(("+" if delta>0 else "−")+money_brl(abs(delta))+" · diferença de parcelas consideradas")
                if key=="housing":
                    from money_units import money_delta
                    deduction=sum((money_delta(r["amount_brl"]) for r in report["rows"]
                                   if r["key"]=="covered_fees" and r["amount_brl"] is not None),money_delta(0))
                    st.caption("Ajuste de taxas já provisionadas: "+money_brl(deduction)+
                               " · impacto líquido da moradia: "+money_brl(delta+deduction)+
                               ". Caução fora das despesas.")
            if key=="housing":
                st.caption(str(housing_window(plan)["nights"])+" noites · taxas e deduções no detalhamento")
            if key=="outings":
                st.caption(str(len(report["destination_ids"]))+" destinos · despesas sem preço permanecem pendentes")
            if key=="flight":
                st.caption("Revisão exploratória; adoção de passagens não disponível.")
            if status:
                cols=st.columns([3,1])
                cols[0].button("Revisar hipótese",key="fin06b1_card_"+key,on_click=request_review,args=(st.session_state,plan,key))
                cols[1].button("Remover",key="fin06b1_remove_"+key,on_click=remove_adoption,args=(st.session_state,plan,key))
            else:
                st.button(action,key="fin06b1_card_"+key,on_click=request_review,args=(st.session_state,plan,key))


def render_financial_dashboard(report, plan, view, *, reference_view=None):
    """Render only presentation; caller owns the subtotal, range and widgets."""
    _render_decision_cards(report,plan,view,reference_view)
    cards = kpi_cards([
        {"name": "Despesas sem reserva", "value": money_brl(view["expenses_brl"]),
         "hint": "Parcelas consideradas", "icon": "▤"},
        {"name": "Reserva de emergência", "value": money_brl(view["reserve_brl"]),
         "hint": "Já incluída no subtotal", "icon": "◈"},
        {"name": "Caução reembolsável",
         "value": "A pesquisar" if report["deposit_brl"] is None else money_brl(report["deposit_brl"]),
         "hint": "Separada das despesas", "icon": "◎"},
    ])
    for col, markup in zip(st.columns(3, gap="small"), cards):
        col.markdown(markup, unsafe_allow_html=True)

    distribution, priorities = st.columns([3, 2], gap="medium")
    with distribution:
        _render_distribution(view)
    with priorities:
        st.markdown(section_heading("PRIORIDADES", "O que merece nossa atenção?",
                                   variant="compact"), unsafe_allow_html=True)
        render_financial_priorities(view["priorities"], official=True)
        st.button("Abrir simulações", key="ux84_go_simulations", type="primary",
                  on_click=select_public_task, args=(st.session_state, "Orçamento", "Simulações"))
        st.caption("Revise moradia, Itália e outras hipóteses sem alterar o roteiro salvo.")
        st.button("Consultar cotações",key="fin05d_open_quotes",on_click=open_financial_quotes,
                  args=(st.session_state,"official"))
        st.caption("A memória de cálculo está abaixo.")

    st.markdown(section_heading("NOSSO ROTEIRO", "As duas etapas da viagem",
                               variant="compact"), unsafe_allow_html=True)
    italy, europe = st.columns(2, gap="small")
    with italy:
        with st.container(border=True):
            st.markdown("**Lua de mel na Itália**")
            st.markdown(f'### {report["italy_days"]} dias · {_amount(view["by_key"].get("italy"))}')
            if report["italy_hypothesis_adopted"]:
                st.caption("Hipótese italiana utilizada; preços a validar.")
            else:
                message = f'Provisão histórica de cerca de {report["italy_reference_days"]} dias.'
                if report["italy_days"] != report["italy_reference_days"]:
                    st.warning(message + " O valor não foi recalculado para a duração atual.")
                else:
                    st.caption(message)
    with europe:
        with st.container(border=True):
            city = hypothetical_city_name(plan["base_city"], base_options(include_candidates=True))
            window = housing_window(plan)
            st.markdown("**Temporada em " + city + "**")
            st.markdown(f'### {report["base_days"]} dias · {window["nights"]} noites')
            st.caption("Moradia: " + _amount(view["by_key"].get("housing")))
            st.caption(f'{len(report["destination_ids"])} destinos · passeios: '
                       + _amount(view["by_key"].get("outings")))
            if report["price_state"] == "partial":
                st.caption("Passeios: referências parciais.")
    if base_country(plan["base_city"]) != "França":
        st.warning("Base fora da França: provisões herdadas não são preços locais confirmados.")
    st.caption("Passagens, seguro, taxas gerais e reserva não foram atribuídos arbitrariamente a uma etapa.")


def _render_distribution(view):
    st.markdown(section_heading("RECURSOS DA VIAGEM", "Para onde vai o dinheiro?",
                               "Parcelas consideradas, não preços finais.",
                               variant="compact"), unsafe_allow_html=True)
    # All bars share the largest absolute net amount as scale. If a group
    # is negative, use a common centered zero; text exposes the exact sign.
    scale = view["bar_scale_brl"]
    signed = view["signed_bars"]
    rows = []
    for group in view["groups"]:
        label = html_safe(group["label"])
        value = html_safe(_amount(group))
        status = html_safe(" · ".join(group["states"]))
        share = ""
        bar = ""
        known = not group["no_selection"] and (not group["missing"] or group["amount_brl"])
        if known and view["proportional"]:
            ratio = float(group["amount_brl"] / view["total_brl"] * 100)
            share = f" · {ratio:.1f}%".replace(".", ",")
        if known and scale:
            width = float(abs(group["amount_brl"]) / scale * (50 if signed else 100))
            left = 50 - width if group["amount_brl"] < 0 else 50 if signed else 0
            color = "#b77937" if group["amount_brl"] < 0 else "#397c88"
            axis = ('<span style="position:absolute;left:50%;height:100%;width:1px;background:currentColor;opacity:.4"></span>'
                    if signed else "")
            bar = ('<div aria-hidden="true" style="position:relative;height:7px;background:rgba(120,140,145,.14);'
                   'border-radius:5px;margin-top:5px;overflow:hidden">' + axis +
                   f'<span style="position:absolute;left:{left:.5f}%;width:{width:.5f}%;height:100%;background:{color}"></span></div>')
        adjustment = ""
        if group["negative_brl"] < 0:
            adjustment = ("<small>Inclui deduções/ajustes: "
                          + html_safe(money_brl(group["negative_brl"])) + "</small>")
        rows.append(
            '<div style="padding:5px 0">'
            '<div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;align-items:baseline">'
            f'<strong>{label}</strong><strong style="font-variant-numeric:tabular-nums">{value}{share}</strong></div>'
            f'<small>{status}</small>{bar}{adjustment}</div>')
    st.markdown('<div aria-label="Distribuição financeira">' + "".join(rows) + '</div>',
                unsafe_allow_html=True)
    if signed:
        st.caption("Barras à esquerda do zero são ajustes/deduções, não receitas. "
                   "A escala é comum a todas as parcelas.")
    elif not view["proportional"]:
        st.caption("Barras mostram os valores líquidos conhecidos; sem percentuais quando há deduções ou lacunas.")
    else:
        st.caption("Percentuais do subtotal considerado; barras na escala da maior parcela.")
    st.caption("Despesas sem preço não foram somadas. Ajustes da fonte não são despesas.")
