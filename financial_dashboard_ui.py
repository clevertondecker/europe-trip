"""FIN05A presentation: compact dashboard, using the existing route projection."""
import streamlit as st
from base_scenario_model import base_options, hypothetical_city_name, base_country
from data_model import money_brl
from formatting import html_safe
from financial_dashboard_model import dashboard_projection
from rec08_economic_comparison_model import housing_window
from ux_shared_ui_presentation import kpi_cards, section_heading


def _amount(group):
    if group is None or (group["missing"] and not group["amount_brl"]):
        return "A pesquisar"
    if group["no_selection"]:
        return "Não selecionado"
    return money_brl(group["amount_brl"])


def render_financial_dashboard(report, plan, view):
    """Render only presentation; caller owns the subtotal, range and widgets."""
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

    st.markdown(section_heading("RECURSOS DA VIAGEM", "Para onde vai o dinheiro?",
                               "Distribuição das parcelas consideradas; não é uma previsão de preços finais.",
                               variant="compact"), unsafe_allow_html=True)
    # Native text remains readable without the graphic. Bars show share of the
    # considered subtotal only; if signed/unknown rows prevent that, use text.
    for group in view["groups"]:
        label = html_safe(group["label"])
        value = html_safe(_amount(group))
        status = html_safe(" · ".join(group["states"]))
        share = ""
        bar = ""
        if view["proportional"] and not group["missing"] and not group["no_selection"]:
            ratio = float(group["amount_brl"] / view["total_brl"] * 100)
            share = f" · {ratio:.1f}%".replace(".", ",")
            bar = ('<div aria-hidden="true" style="height:7px;background:rgba(120,140,145,.14);'
                   'border-radius:5px;margin-top:5px;overflow:hidden">'
                   f'<div style="height:100%;width:{ratio:.4f}%;background:#397c88;border-radius:5px"></div></div>')
        st.markdown(
            '<div style="padding:2px 0 5px">'
            '<div style="display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;align-items:baseline">'
            f'<span><strong>{label}</strong> <small>{status}</small></span>'
            f'<strong style="font-variant-numeric:tabular-nums">{value}{share}</strong></div>{bar}</div>',
            unsafe_allow_html=True)
    if not view["proportional"]:
        st.caption("Valores assinados e parcelas desconhecidas são mantidos; sem gráfico proporcional.")
    st.caption("Percentuais, quando exibidos, referem-se apenas ao subtotal considerado. "
               "As origens podem ser mistas; despesas desconhecidas não foram precificadas.")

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

    st.markdown(section_heading("PRIORIDADES", "O que merece nossa atenção?",
                               variant="compact"), unsafe_allow_html=True)
    for title, fact, action in view["insights"]:
        st.markdown("**" + title + "** — " + fact)
        st.caption(action)
    if not view["insights"]:
        st.caption("Consulte a memória de cálculo para verificar as limitações restantes.")
