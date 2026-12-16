"""FIN05D: research and compare scoped references before using FIN02."""
import streamlit as st
from data_model import money_brl
from html import escape
from base_scenario_model import base_options, hypothetical_city_name
from housing_finance_model import housing_finance_hypothesis
from housing_finance_ui import (LABELS, COMPONENTS, group_housing_observations, split_housing_observations,
                                housing_display_unit, observed_total_display, split_other_stay_windows, compact_property_observations)
from financial_quote_handoff import (PUBLIC_KINDS, PRIVATE_KINDS, request_reference, ERROR,
    simulation_draft, window_for_days, load_housing_references, private_allowed, ACTIVE, row_token, housing_snapshot)
from route_budget_model import grounded_itinerary_projection
from official_budget_model import REFERENCE_EUR_BRL, REFERENCE_CHF_BRL
from quote_research_ui import render_quotes_details, private_quote_collection, projection_quote_collection
from ux64_navigation_model import select_public_task
from ux_widget_state import widget_state


# Source labels are presentation, not identities or eligibility rules.
QUOTE_SOURCE_LABELS={**LABELS,"assisted":"Minha pesquisa de hospedagem","simple":"Minha cotação salva",
                     "historical_rec06":"Anúncio histórico","monthly_data47b":"Referência mensal",
                     "structured":"Observação de mercado"}


def _housing_rent_origin(housing,*,adopted=False):
    """Describe the rent input, not the quality of every component of net cost."""
    row=housing.get("rows",{}).get("rent",{})
    decision=row.get("decision_origin")
    evidence=row.get("evidence_kind")
    origin=str(row.get("origin") or "").casefold()
    if adopted or decision=="adopted" or "adotad" in origin:
        return "Hipótese de moradia adotada no orçamento; não é reserva."
    if decision=="manual" or origin.startswith("hipótese manual"):
        return "Hipótese manual de aluguel; preço a confirmar."
    if decision=="historical" or origin.startswith("provisão de referência"):
        suffix=" com ajuste manual" if "ajuste manual" in origin else ""
        return "Provisão histórica"+suffix+"; não é preço pesquisado da cidade."
    if decision=="automatic":
        if evidence=="provision":
            return "Provisão de planejamento baseada em referências; não é cotação integral."
        if evidence in ("estimate","published_price"):
            return "Estimativa baseada em referências de mercado; não é preço contratado."
        return "Estimativa automática; qualidade da evidência a confirmar."
    return "Origem do aluguel não discriminada; consulte a memória de cálculo."


def _show_housing_snapshot(housing,city,days,*,alternative=False,adopted=False):
    scope="na alternativa" if alternative else "no roteiro atual"
    if housing.get("net_brl") is None:
        st.metric("Aluguel considerado "+scope,money_brl(housing["rent"]))
        st.caption(f"{_name(city)} · {days-1} noites · somente aluguel; encargos e caução não discriminados. Não é cotação confirmada.")
        st.caption("Origem do aluguel: "+_housing_rent_origin(housing,adopted=adopted))
        return
    st.metric("Moradia · valor líquido",money_brl(housing["net_brl"]))
    context_label="Alternativa simulada" if alternative else "Roteiro atual"
    st.caption(f"{context_label} · {_name(city)} · {days-1} noites · parcelas conhecidas, não cotação confirmada. Caução fora da despesa.")
    st.caption("Origem do aluguel: "+_housing_rent_origin(housing,adopted=adopted))
    with st.expander("Composição da moradia"):
        for key,label in (("rent","Aluguel"),("fees","Taxas"),("utilities","Utilidades"),
                          ("gross_brl","Despesa bruta conhecida"),("covered","Conciliação (dedução)"),
                          ("net_brl","Impacto líquido conhecido"),("deposit_brl","Caução reembolsável")):
            value=housing.get(key)
            st.caption(label+": "+(money_brl(value) if value is not None else "Não discriminado/a confirmar"))
        if housing.get("conditions_pending") or any(v in ("unknown","partial","not_itemized") for v in housing.get("coverage",{}).values()):
            st.caption("Há parcelas ou condições a confirmar; o impacto conhecido não é necessariamente o custo integral.")


def _name(city):
    return hypothetical_city_name(city, base_options(include_candidates=True))


def reference_cards(table, observations=None):
    """Read-only compact reference summaries from the same comparison rows."""
    cards=[]
    groups=group_housing_observations(observations) if observations is not None else tuple(((None,r),) for r in table)
    for group in groups:
        names=" / ".join(dict.fromkeys(str(r["Imóvel"]) for _,r in group))
        parts=['<article class="ux137f-quote-card"><strong>'+escape(names)+'</strong>']
        for _,row in compact_property_observations(group):
            def field(key):
                return escape(str(row[key] if row[key] is not None else "A pesquisar"))
            parts.append(
                f'<div class="ux137f-quote-values" data-quote-label="{field("Referência")} · {field("Imóvel")} · {field("Preço original")} · {field("Origem")}" data-original="{field("Preço original")}" data-known="{field("Valor conhecido")}" data-status="{field("Compatibilidade")} · {field("Escopo")}"><span>{field("Referência")} · <b>{field("Preço original")}</b></span>'
                f'<span>Valor conhecido: <b class="ux137f-money">{field("Valor conhecido")}</b></span></div>'
                f'<small>{field("Compatibilidade")} · {field("Escopo")} · {field("Origem")} · consulta: {field("Consulta")}</small>')
        parts.append("</article>")
        cards.append("".join(parts))
    return '<div class="ux137f-quote-list">'+''.join(cards)+'</div>'


_UNCOMPUTED_REPORT=object()


def _render_housing(data, plan, finance_live, collection, *, private_quote_snapshot=None, current_report=_UNCOMPUTED_REPORT):
    from financial_review_handoff import housing_review
    review=housing_review(st.session_state,plan)
    draft = simulation_draft(st.session_state, plan)
    official_days = plan["total_days"] - plan["italy_days"]
    contexts = ["Roteiro atual", "Alternativa simulada"] if draft else ["Roteiro atual"]
    intent = st.session_state.pop("fin05c_quotes_intent", None)
    if intent in ("official", "alternative", True):
        use_alternative = intent in ("alternative", True) and draft is not None
        st.session_state["fin05d_context_shadow"] = contexts[1] if use_alternative else contexts[0]
        suffix = "_alternative" if use_alternative else ""
        city_key = "fin05d_city" + suffix + "_shadow"
        city = draft["city"] if use_alternative else plan["base_city"]
        if st.session_state.get(city_key) != city:
            st.session_state[city_key] = city
            st.session_state.pop("fin05d_selected" + suffix + "_shadow", None)
    context = st.radio("Período de pesquisa", contexts, horizontal=True,
                       **widget_state("fin05d_context", contexts[0], lambda v: v in contexts))
    alternative = context == "Alternativa simulada"
    days = draft["days"] if alternative else official_days
    default_city = draft["city"] if alternative else plan["base_city"]
    italy_days = draft.get("italy_days", plan["italy_days"]) if alternative else plan["italy_days"]
    window = window_for_days(plan, days, italy_days)
    st.caption(f'{days} dias · {window["checkin"]} a {window["checkout"]} · {window["nights"]} noites · dois adultos. '
               "Referências para pesquisa; não comprovam disponibilidade ou preço em 2027.")
    if alternative:
        housing = draft.get("housing")
        if housing is not None:
            _show_housing_snapshot(housing,default_city,days,alternative=True)
            st.caption("Última simulação calculada.")
        else:
            st.caption("Valor da alternativa ainda não calculado.")
    try:
        from financial_adoption_model import decisions
        report = (grounded_itinerary_projection(data, finance_live, plan,
                                              adoptions=decisions(st.session_state, plan), groups=st.session_state.get("ux48_weekend_groups"),
                                              private_quote_collection=private_quote_snapshot)
                  if current_report is _UNCOMPUTED_REPORT else current_report)
        if report is None:
            raise ValueError("Projeção atual indisponível")
        rent = next((r["amount_brl"] for r in report["rows"] or [] if r["key"] == "rent"), None)
        if report["available"] and rent is not None:
            if alternative:
                st.caption(f"Roteiro salvo: {_name(plan['base_city'])} · {official_days} dias · aluguel {money_brl(rent)}.")
            else:
                adoption = report.get("adoption_status", {}).get("housing", {})
                row=next(r for r in report["rows"] if r["key"]=="rent")
                snapshot=housing_snapshot(report)
                if snapshot is None:
                    snapshot={"rent":rent,"rows":{"rent":row}}
                _show_housing_snapshot(snapshot,plan["base_city"],official_days,adopted=adoption.get("state")=="adopted")
                if adoption.get("state") == "adopted":
                    st.caption("Valor escolhido para o orçamento; não é reserva. Confira o salvamento privado.")
                with st.expander("Origem e condições da estimativa"):
                    st.caption(row["detail"])
                if adoption.get("state") == "review":
                    st.warning(adoption["reason"] + ". Revise a hipótese.")
        else:
            st.caption("Provisão atual indisponível.")
    except (ValueError, TypeError, KeyError):
        st.caption("Provisão atual indisponível.")
    if alternative:
        st.info(f"Pesquisa para alternativa de {_name(default_city)}, {days} dias. "
                "Ao escolher outra cidade, a alternativa será atualizada apenas ao encaminhar uma referência.")
    if review and not alternative:
        st.session_state["fin05d_filter_shadow"]="Todas as referências"
        st.session_state["fin05d_selected_shadow"]=review["id"]
        st.caption("Revisão da hipótese de moradia anterior. Se a referência não estiver disponível, selecione outra e confirme novamente.")
    from housing_assisted_ui import session_market_inputs
    session_market=session_market_inputs(st.session_state,plan)
    market=[]
    simple=[]
    with st.expander("Fontes de hospedagem"):
        st.caption("As referências do aplicativo estão sempre disponíveis. Os filtros pessoais apenas mudam a lista, não o orçamento.")
        if st.checkbox("Minhas pesquisas de hospedagem",
                       **widget_state("fin05d_market", True, lambda v: type(v) is bool)):
            market=session_market["market_observations"]
        status=session_market["restore_status"]
        if status=="loaded":
            st.caption("Pesquisas privadas recuperadas nesta sessão.")
        elif status=="empty":
            st.info("Coleção privada consultada: nenhuma pesquisa cadastrada.")
        elif status=="local":
            st.caption("Pesquisas da sessão preservadas. Para salvar ou reconciliar, use a pesquisa de moradia da cidade.")
        elif status=="unauthorized":
            st.info("Armazenamento privado indisponível para esta conta/plano. Verifique o acesso.")
        elif status=="unavailable":
            st.warning("Não foi possível recuperar as pesquisas privadas. Nenhum registro foi alterado.")
        elif status=="blocked":
            st.caption("Para recuperar neste contexto, abra a pesquisa de moradia da cidade.")
        else:
            st.caption("Pesquisas privadas ainda não recuperadas.")
        if session_market["can_restore"]:
            label="Tentar recuperar novamente" if status in ("unavailable","unauthorized") else "Recuperar minhas pesquisas de hospedagem"
            if st.button(label,key="ux150_restore_market"):
                from housing_assisted_ui import recover_session_market
                with st.spinner("Recuperando pesquisas privadas…"):
                    recover_session_market(plan)
                st.rerun()
        if session_market["market_observations"] and session_market["market_window"] is None:
            st.caption("Selecione uma janela na pesquisa de moradia da cidade.")
        if st.checkbox("Minhas cotações salvas",
                       **widget_state("fin05d_simple", True, lambda v: type(v) is bool)):
            if collection is None:
                st.caption("Acesse a coleção na aba Minhas cotações para incluir seus preços.")
            else:
                simple=collection["quotes"]
                if st.session_state.get("ux38_refresh_failed"):
                    st.caption("Cópia desatualizada, somente para consulta.")
    try:
        research, rows = load_housing_references(window, plan["plan_id"], market=market, simple=simple)
        names = {r["id"]: r["name"] for r in research["cities"]}
    except (ValueError, KeyError, TypeError, OSError):
        st.warning("Referências de moradia indisponíveis.")
        return
    if not names:
        st.info("Nenhuma cidade pesquisada.")
        return
    suffix = "_alternative" if alternative else ""
    city_options = dict(names)
    if default_city not in names:
        city_options[default_city] = _name(default_city) + " · sem referências cadastradas"
    city = st.selectbox("Cidade pesquisada", list(city_options), format_func=city_options.get,
                        **widget_state("fin05d_city"+suffix, default_city,
                                       lambda v: v in city_options))
    if city != default_city:
        st.caption(f"Pesquisando {_name(city)}; o valor considerado acima continua vinculado a {_name(default_city)}. Consultar não altera o roteiro.")
    if city not in names:
        st.info("Não há referências cadastradas para esta cidade. Selecione outra cidade somente se quiser pesquisar uma alternativa.")
        return
    visible = sorted((r for r in rows if r["base_id"] == city),
                     key=lambda r: (not r["applicable"], r.get("property_key") or r["id"], r["kind"], r["id"]))
    # Number the complete ordered city list before filtering, not the visible subset.
    # These labels identify observations on this screen; adoption still uses canonical row IDs.
    reference_labels = {row["id"]: f"Ref. {index:02d}" for index, row in enumerate(visible, 1)}
    filters = st.radio("Mostrar", ["Todas as referências", "Com preço", "Aplicáveis à janela"],
                       horizontal=True, **widget_state("fin05d_filter", "Todas as referências",
                       lambda v: v in ("Todas as referências", "Com preço", "Aplicáveis à janela")))
    if filters == "Com preço":
        visible = [r for r in visible if r["amount"] is not None]
    elif filters == "Aplicáveis à janela":
        visible = [r for r in visible if r["applicable"] and r["amount"] is not None]
    if not visible:
        st.info("Não há referências para estes filtros; não significa custo zero.")
        return
    table, hypotheses = [], {}
    for row in visible:
        h = None
        if row["applicable"]:
            try:
                h = housing_finance_hypothesis(row, window, eur_fx=REFERENCE_EUR_BRL, chf_fx=REFERENCE_CHF_BRL)
            except (ValueError, TypeError, KeyError):
                pass
        if h is not None:
            hypotheses[row["id"]] = h
        table.append({"Referência":reference_labels[row["id"]], "Imóvel":row["name"], "Identidade":row.get("property_key"),
                      "Origem":QUOTE_SOURCE_LABELS[row["kind"]],
                      "Preço original": "A pesquisar" if row["amount"] is None else
                          f'{row["currency"]} {row["amount"]:,.2f} / ' + housing_display_unit(row),
                      "Valor conhecido":money_brl(h["known_expense_brl"]) if h else
                           observed_total_display(row,window,REFERENCE_EUR_BRL,REFERENCE_CHF_BRL) or "Não disponível",
                      "Escopo":(f'Mensal anunciado · {row["checkin"]} a {row["checkout"]} · não é total' if row["kind"]=="preliminary_monthly" else
                                f'Total publicado · {row["checkin"]} a {row["checkout"]} · encargos publicados incluídos'
                                if row["kind"]=="preliminary_stay_total" else
                                "Total documentado" if h and h["complete_expense"] else "Parcial / a validar"),
                      "Compatibilidade":"A confirmar" if h and row["requires_confirmation"] else
                          "Hipótese aplicável" if h else "Planejamento parcial · não adotável" if row["kind"] in ("preliminary_monthly","preliminary_stay_total") else "Não aplicável / pendente",
                      "Consulta":row["checked_at"], "Fonte":row["source_url"]})
    observations=list(zip(visible,table))
    groups=group_housing_observations(observations)
    st.markdown(f"**{len(groups)} opções de imóvel · {len(visible)} observações em {names[city]}**")
    st.caption("Valores conhecidos em BRL usam cobrança proporcional quando aplicável e câmbio ilustrativo "
               "R$ 6,30/€ e R$ 7,10/CHF. Não são totais necessariamente equivalentes.")
    st.caption("Use o número da referência para cruzar preços, fontes e seleção. Referências com a mesma identidade podem "
               "corresponder ao mesmo imóvel; não são necessariamente opções independentes.")
    # Reserve the selected-detail location immediately below the selector;
    # all filtered observations remain accessible without horizontal scrolling.
    detail_slot = st.container(key="ux137f_quote_detail")
    with st.container(key="ux137f_quote_list"):
        current,other=split_other_stay_windows(observations,window)
        priced,unpriced=split_housing_observations(current)
        if priced:
            st.markdown(reference_cards(table,priced),unsafe_allow_html=True)
        if unpriced:
            with st.expander("Imóveis sem preço"):
                st.markdown(reference_cards(table,unpriced),unsafe_allow_html=True)
        if other:
            with st.expander(f"Outras datas · {len(other)} totais publicados (não extrapolar)"):
                st.markdown(reference_cards(table,other),unsafe_allow_html=True)
    with st.expander("Tabela completa, fontes e condições"):
        st.dataframe(table,hide_index=True,width="stretch",column_config={"Fonte":st.column_config.LinkColumn("Fonte")})
    options = {r["id"]: r for r in visible}
    if review and review["id"] not in options:
        st.warning("Referência anterior não disponível na lista atual. Se for privada, carregue-a explicitamente.")
    chosen = detail_slot.selectbox("Consultar uma referência", [None, *options],
                          format_func=lambda x:"Selecione um imóvel" if x is None else
                              reference_labels[x] + " · " + options[x]["name"] + " · " + next(r["Preço original"] for r in table if r["Referência"]==reference_labels[x]) + " · " + QUOTE_SOURCE_LABELS[options[x]["kind"]],
                          **widget_state("fin05d_selected"+suffix, None, lambda v:v is None or v in options))
    if chosen is None:
        return
    row = options[chosen]
    h = hypotheses.get(chosen)
    selected=next(item for item in table if item["Referência"]==reference_labels[chosen])
    with detail_slot.container(border=True):
        st.markdown("**" + reference_labels[chosen] + " · " + row["name"] + "**")
        st.caption(QUOTE_SOURCE_LABELS[row["kind"]] + " · consultado em " + str(row["checked_at"] or "data desconhecida"))
        st.caption(f'Janela: {window["checkin"]} a {window["checkout"]} · {window["nights"]} noites.')
        st.text("Preço original: "+selected["Preço original"])
        st.caption(selected["Compatibilidade"]+" · "+selected["Escopo"])
        if not h:
            if row["kind"] == "preliminary_stay_total":
                st.caption(f'Datas da observação: {row["checkin"]} a {row["checkout"]}. '
                           "Encargos publicados já incluídos; preço final e condições de reserva a confirmar.")
                st.caption("Total observado em reais: " + selected["Valor conhecido"])
            else:
                st.caption("Preço mensal exibido; total integral da estadia não confirmado." if row["kind"]=="preliminary_monthly"
                           else "Valor conhecido em reais: Não disponível.")
        if h:
            st.metric("Despesa conhecida da estadia (hipótese)", money_brl(h["known_expense_brl"]))
            st.caption("Caução fora da despesa: " + (money_brl(h["deposit_brl"]) if h["deposit_brl"] is not None else "A pesquisar"))
        if row["source_url"]:
            st.link_button("Abrir fonte do imóvel", row["source_url"])
        with st.expander("Condições e composição da referência"):
            for note in row["limitations"]:
                st.caption(note)
            if row["contract_terms"]:
                st.caption("Condições: " + row["contract_terms"])
            if row["cancellation_terms"]:
                st.caption("Cancelamento: " + row["cancellation_terms"])
            if row["components"]:
                st.dataframe([{"Componente":COMPONENTS.get(k,k),"Valor original":v if v is not None else "A pesquisar"}
                              for k,v in row["components"].items()],hide_index=True,width="stretch")
        eligible = h is not None and row["kind"] in (*PUBLIC_KINDS,*PRIVATE_KINDS) and private_allowed(st.session_state,plan,row["kind"])
        if eligible:
            ctx=st.session_state.get(ACTIVE)
            same=(isinstance(ctx,dict) and ctx.get("id")==row["id"] and ctx.get("base_id")==city
                  and ctx.get("window")==window and ctx.get("token")==row_token(row,window,ctx["scope"]))
            st.caption(f"A simulação usará {names[city]} e {days} dias. "+
                       ("A confirmação anterior só será restaurada se continuar válida." if same else
                        "O imóvel será selecionado, mas nenhum valor será aplicado sem confirmação."))
            st.button("Revisar imóvel em Simulações", key="fin05d_send_reference", type="primary",
                      on_click=request_reference, args=(st.session_state, plan, row, window, italy_days))
        else:
            st.info("Referência para pesquisa; ainda não elegível para adoção financeira.")


def render_financial_quotes(data, plan, finance_live):
    with st.container(key="ux147_quotes"):
        _render_financial_quotes(data, plan, finance_live)


def _render_financial_quotes(data, plan, finance_live):
    with st.container(key="ux147_quote_header",gap="small"):
        st.markdown("## Cotações")
        st.caption("Pesquise preços e condições; revisar uma referência não altera o orçamento nem confirma reservas.")
        message = st.session_state.pop(ERROR, None)
        if message:
            st.warning(message)
        with st.container(horizontal=True,gap="small",key="ux147_quote_navigation"):
            st.button("Voltar à visão financeira", key="fin05d_back_finance", on_click=select_public_task,
                      args=(st.session_state, "Orçamento", "Visão financeira"),width="content")
            if simulation_draft(st.session_state,plan):
                st.button("Voltar à simulação em andamento",key="fin05d_resume_simulation",
                          on_click=select_public_task,args=(st.session_state,"Orçamento","Simulações"),width="content")
            else:
                st.button("Voltar a Simulações",key="ux145_return_consultation",on_click=select_public_task,
                          args=(st.session_state,"Orçamento","Simulações"),width="content")
    from financial_adoption_model import decisions
    private_quote_snapshot=projection_quote_collection(decisions(st.session_state,plan))
    # Native tabs are all mounted. Preserve the explicit general-reference
    # opt-in and the single shared private snapshot/context on every rerun.
    with st.container(key="ux147_quote_tabs"):
        public, private, italy, general = st.tabs(
            ["Moradia · referências", "Minhas cotações", "Lua de mel · referências", "Geral"])
    report=None
    with italy:
        from financial_adoption_model import decisions
        from italy_financial_status_ui import render_italy_projection_status
        try:
            report=grounded_itinerary_projection(data,finance_live,plan,adoptions=decisions(st.session_state,plan),
                groups=st.session_state.get("ux48_weekend_groups"),private_quote_collection=private_quote_snapshot)
        except (ValueError,KeyError,TypeError):
            st.warning("Estimativa italiana indisponível; consulte a visão financeira.")
        else:
            st.caption("Referências do roteiro atual, sem alterar valores ou reservas. Para testar outra distribuição, use Simulações.")
            render_italy_projection_status(report,key="fin07c_quotes",show_amount=True,show_action=True,show_components=True)
    with general:
        if st.checkbox("Consultar passagens, seguro e despesas gerais",key="fin06c3_quote_context"):
            render_trip_expense_references()
    # Load only on explicit UX38 action. Share its already authenticated
    # collection with the reference selector, not a second private store.
    with private:
        context = private_quote_collection(key="ux38_load")
        render_quotes_details(plan, collection_context=context, private_quote_snapshot=private_quote_snapshot,report=report)
    with public:
        _render_housing(data, plan, finance_live, context[1],private_quote_snapshot=private_quote_snapshot,current_report=report)


def render_trip_expense_references():
    """Read-only research in Cotações and Simulações; no independent budget."""
    from dq21_travel_model import airfare_research_context
    from data_model import general_expense_references
    from city_market import routine_cost_examples
    try:
        air=airfare_research_context()
        insurance=general_expense_references()
        routine=routine_cost_examples()
    except (OSError, ValueError, KeyError, TypeError):
        st.warning("Referências de viagem temporariamente indisponíveis.")
        return
    st.caption("Valores contextuais; nenhuma cotação completa para a janela de 2027. Não alteram o orçamento.")
    air_tab, insurance_tab, setup_tab=st.tabs(["Passagens","Seguro","Instalação"])
    with air_tab:
        st.markdown("**Passagens — anúncios em outras datas**")
        observations=air["observations"]
        def period(row):
            return (f'{row["start"]} a {row["end"]}' if row["end"] is not None
                    else f'Partida {row["start"]}; pesquisa padrão {row["duration_days"]} dias, retorno não exibido')
        if observations:
            st.dataframe([{"Companhia":r["carrier"],"Trecho":r["origin"]+" ↔ "+r["destination"],
                           "Ida e volta / pessoa":money_brl(r["amount"]),"Período":period(r)}
                          for r in observations],hide_index=True,width="stretch")
            with st.expander("Fontes e condições das passagens"):
                ix=st.selectbox("Consultar anúncio",list(range(len(observations))),
                    format_func=lambda i:f'{observations[i]["carrier"]} · {observations[i]["origin"]} ↔ {observations[i]["destination"]} · {period(observations[i])}',
                    key="ux146_air_observation")
                row=observations[ix]
                st.caption(period(row)+" · consultado em "+row["checked_at"])
                st.caption(row["conditions"])
                st.link_button("Consultar fonte da passagem",row["source_url"])
                for row in air["conditions"]:
                    st.markdown(f'[{row["name"]}]({row["source_url"]})')
                    st.caption(row["note"])
        st.markdown("**Itinerários para cotação — nenhuma opção precificada integralmente**")
        leads=air["itinerary_leads"]
        if leads:
            ix=st.selectbox("Consultar itinerário",list(range(len(leads))),
                format_func=lambda i:leads[i]["label"],key="ux146_air_lead")
            lead=leads[ix]
            st.caption(" → ".join(lead["segments"])+" · total do casal a pesquisar")
            with st.expander("Condições e fontes do itinerário"):
                st.caption(lead["conditions"])
                st.markdown(" · ".join(f"[Fonte {i+1}]({url})" for i,url in enumerate(lead["source_urls"])))
        st.caption("Para simular um itinerário completo, confira Brasil → Itália, Itália → base (aéreo ou terrestre), base → Brasil, bagagens, conexões e os traslados atribuídos a Passagens em FIN03B. Não some tarifas incompatíveis.")
    with insurance_tab:
        st.markdown("**Seguro e taxas — ainda sem cotação completa**")
        def insurance_price(row):
            if row["amount"] is None:
                return "Preço a pesquisar"
            if row["unit"]=="person_90_days":
                return money_brl(row["amount"])+" / pessoa / 90 dias (levantamento secundário)"
            return f'US$ {row["amount"]:.2f} / pessoa / 28 dias'
        if insurance:
            st.dataframe([{"Serviço":r["name"],"Preço":insurance_price(r),"Consulta":r["checked_at"]}
                          for r in insurance],hide_index=True,width="stretch")
            with st.expander("Fontes e condições do seguro"):
                ix=st.selectbox("Consultar referência de seguro",list(range(len(insurance))),
                    format_func=lambda i:insurance[i]["name"],key="ux146_insurance_reference")
                row=insurance[ix]
                st.caption(row["checked_at"]+" · "+row["conditions"])
                st.link_button("Consultar fonte",row["source_url"])
    with setup_tab:
        st.markdown("**Instalação e rotina — referências FIN06C1**")
        st.dataframe([{"Local":r["venue"],"Cidade":r["city"],"Unidade":r["unit"],"EUR":r["amount_eur"],
                       "Fonte":r["source_url"],"Condições":r["notes"]} for r in routine["recurring"]],
                     hide_index=True,width="stretch",column_config={"Fonte":st.column_config.LinkColumn("Fonte")})
        st.caption("Despesas opcionais não são totais da instalação. Exclua contas, higiene, internet e serviços já incluídos. Caução e reserva continuam separadas.")


        st.caption("Exemplo exploratório de instalação: escolha quantidades apenas de itens ainda não cobertos. Não modifica a verba de instalação.")
        rows=routine["recurring"]
        common=[r for r in rows if r["city"]=="franca" and r["category"] in ("Higiene","Limpeza","Telefonia")]
        labels={r["unit"]:r for r in common}
        phone=st.selectbox("Plano telefônico (alternativas)",["Não incluir",*[k for k,r in labels.items() if r["category"]=="Telefonia"]])
        quantities={}
        for unit,row in labels.items():
            if row["category"]!="Telefonia" or unit==phone:
                quantities[unit]=st.number_input(unit+" · quantidade não coberta",min_value=0,max_value=100,value=0,step=1)
        from decimal import Decimal
        subtotal=sum((Decimal(str(labels[u]["amount_eur"]))*n for u,n in quantities.items()),Decimal(0))
        st.caption(f"Subtotal ilustrativo €{subtotal:.2f} · linhas × mensalidades de telefonia, quando selecionada. SIM, adaptadores, taxas e outras despesas não cotadas; não é total de instalação.")
        st.caption("Lavanderia e coworking são recorrentes/opcionais; não incluídos neste exemplo de instalação.")


def render_airfare_hypothesis(scope, provision_brl, *, italy_hypothesis=None):
    """Manual preparation; explicit copy to the existing adjustment only."""
    from dq21_travel_model import (airfare_research_context, AIRFARE_COST_FIELDS,
                                   manual_airfare_delta)
    if not st.checkbox("Preparar hipótese aérea por trecho",key="fin06c3_air_edit_"+scope):
        return
    try:
        leads=airfare_research_context()["itinerary_leads"]
    except (OSError,ValueError,TypeError,KeyError):
        leads=[]
    names={r["id"]:r["label"] for r in leads}
    option=st.selectbox("Estratégia de itinerário",["manual",*names],format_func=lambda k:names.get(k,"Outro itinerário"),
                        key="fin06c3_air_option_"+scope)
    if option in names:
        lead=next(r for r in leads if r["id"]==option)
        st.caption(" · ".join(lead["segments"])+" · "+lead["conditions"])
    prefix="fin06c3_air_"+scope+"_"+option+"_"
    labels=("Brasil → Itália","Itália → base (uma alternativa aérea ou terrestre)",
            "Europa → Brasil","Bagagem adicional não incluída","Traslados e acessos não incluídos em Itália ou outras rubricas")
    if italy_hypothesis is None:
        st.warning("A Itália ainda usa provisão histórica de composição desconhecida. Confirme a cobertura antes de substituir a verba de Passagens.")
    else:
        allocations=italy_hypothesis.get("airport_allocations",{})
        if allocations:
            st.caption("Atribuições FIN03B aplicadas: "+", ".join(k+" → "+("Passagens" if v=="airfare" else "Itália") for k,v in sorted(allocations.items()))+".")
        local=italy_hypothesis.get("components_eur",{}).get("extra_local_transport")
        if local is not None:
            st.caption(f"Transporte complementar já na Itália: €{local:.2f}; não repita esses trechos.")
    st.caption("Reais inteiros para o casal. Se um bilhete cobre ida e retorno, distribua seu total entre ambos uma única vez. Zero explícito só quando incluído ou não necessário. Vazio é desconhecido.")
    costs={k:st.number_input(label,min_value=0,max_value=100000,value=None,step=100,key=prefix+k)
           for k,label in zip(AIRFARE_COST_FIELDS,labels)}
    from hashlib import sha256
    fingerprint=sha256(repr((scope,option,costs,provision_brl)).encode()).hexdigest()[:20]
    confirmed=st.checkbox("Revisei datas, conexões, bagagens e os traslados atribuídos a Passagens em FIN03B; nenhum trecho está duplicado ou ausente.",
                         key=prefix+"confirm_"+fingerprint)
    try:
        result=manual_airfare_delta(costs,provision_brl,confirmed=confirmed)
    except ValueError as exc:
        st.warning(str(exc))
        return
    st.caption("Subtotal informado: "+money_brl(result["partial_brl"])+" · hipótese manual, não cotação.")
    if not result["eligible"]:
        st.caption("Complete os valores e confirme o escopo antes de transferir.")
        return
    if st.button("Usar hipótese no ajuste de Passagens desta simulação",key=prefix+"apply_"+fingerprint):
        st.session_state["unified_flight_extra"]=result["delta_brl"]
        st.session_state["fin06c3_airfare_handoff"]={"scope":scope,"delta":result["delta_brl"]}
        st.success("Ajuste encaminhado. Confira o total abaixo; nenhuma adoção no orçamento oficial.")
