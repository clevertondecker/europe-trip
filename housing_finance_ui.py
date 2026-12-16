"""FIN02: a read-only evidence selector inside the FIN01 simulator."""
from hashlib import sha256
from html import escape
from financial_quote_handoff import (editor_namespace, active_reference, matching_reference, ACTIVE,
    load_housing_references, switch_editor_reference, private_allowed)
from ux64_navigation_model import select_public_task
from money_units import money_delta
import streamlit as st

from base_research_expanded_model import load_research
from housing_finance_model import housing_finance_hypothesis, evidence_token, missing_supplement_fields, comparison_housing_reference, housing_reconciliation_limit
from data_model import money_brl

LABELS={"candidate":"Candidato sem preço","preliminary_monthly":"Preço mensal preliminar (não adotável)",
        "preliminary_stay_total":"Total publicado da estadia (não adotável)","historical_rec06":"Anúncio histórico REC06",
        "historical_expanded":"Anúncio histórico","monthly_data47b":"Referência mensal DATA47B","structured":"Observação estruturada DATA26A",
        "assisted":"Pesquisa assistida HOUSING01","simple":"Cotação simples UX38"}
COMPONENTS={"lodging":"Hospedagem publicada","published_taxes_and_fees":"Encargos agregados publicados",
            "rent_total":"Aluguel","cleaning_fee":"Limpeza","service_fee":"Serviço",
            "mandatory_taxes":"Tributos","utilities_total":"Utilidades (contas e internet)",
            "refundable_deposit":"Caução reembolsável"}



def group_housing_observations(observations):
    """Only producer-proven listing identities in the same city join rows."""
    groups = {}
    for index, (row, display) in enumerate(observations):
        identity = row.get("property_key")
        key = (row["base_id"], "property", identity) if identity else (row["base_id"], "observation", index)
        groups.setdefault(key, []).append((row, display))
    return tuple(groups.values())


def split_housing_observations(observations):
    """Keep mixed priced/unpriced observations together under one property."""
    priced, unpriced = [], []
    for group in group_housing_observations(observations):
        target = priced if any(row["amount"] is not None for row, _ in group) else unpriced
        target.extend(group)
    return priced, unpriced


def compact_property_observations(group):
    """A candidate header is not another price; keep full evidence outside cards."""
    if any(row is not None and row.get("amount") is not None for row, _ in group):
        return [(row, display) for row, display in group
                if row is None or row.get("kind") != "candidate" or row.get("amount") is not None]
    return group


def housing_reference_markup(observations):
    """Read-only presentation; no new financial observations or prices."""
    def field(value):
        return escape(str(value if value is not None else "A pesquisar"))
    cards = []
    for group in group_housing_observations(observations):
        _, first = group[0]
        names = " / ".join(dict.fromkeys(display["Imóvel"] for _, display in group))
        parts = [f'<article class="ux137f-quote-card"><strong>{field(first["Cidade"])} · {field(names)}</strong>']
        for _, display in compact_property_observations(group):
            parts.append(
                '<div class="ux137f-quote-values">'
                f'<span>Original: <b class="ux137f-money">{field(display["Preço original"])}</b></span>'
                f'<span>Valor conhecido: <b class="ux137f-money">{field(display["Valor conhecido (R$)"])}</b></span></div>'
                f'<small>{field(display["Datas da referência"])} · {field(display["Escopo"])} · {field(display["Compatibilidade"])}</small>'
                f'<small>{field(display["Evidência"])} · consulta: {field(display.get("Consulta"))}</small>')
            source = safe_housing_source(display.get("Fonte"))
            if source:
                parts.append(f'<small><a href="{escape(source, quote=True)}" target="_blank" rel="noopener noreferrer">Fonte da observação</a></small>')
        parts.append("</article>")
        cards.append("".join(parts))
    return '<div class="ux137f-quote-list">' + "".join(cards) + "</div>"

def safe_housing_source(value):
    """Only ordinary HTTP(S) sources become clickable."""
    from urllib.parse import urlsplit
    if not isinstance(value, str) or any(ord(ch) < 32 for ch in value):
        return None
    try:
        url = urlsplit(value)
        if url.scheme in ("http", "https") and url.hostname and not url.username and not url.password:
            return value
    except ValueError:
        pass
    return None


def split_other_stay_windows(observations, window):
    """Only collapse other-date published totals; all remain inspectable."""
    current, other = [], []
    for row, display in observations:
        target = (other if row["kind"] == "preliminary_stay_total"
                  and (row["checkin"],row["checkout"]) != (window["checkin"],window["checkout"])
                  else current)
        target.append((row,display))
    return current, other


def housing_display_unit(row):
    return {"displayed_monthly": "mês exibido",
            "displayed_stay_total": "estadia (total publicado)"}.get(row["unit"], row["unit"] or "?")


def observed_total_display(row, window, eur_fx, chf_fx):
    """Presentation only; never yields an adoptable hypothesis."""
    if row["kind"] != "preliminary_stay_total":
        return None
    if (row["checkin"], row["checkout"]) != (window["checkin"], window["checkout"]):
        return "Outra janela · não extrapolar"
    from decimal import Decimal, ROUND_HALF_UP
    fx = {"EUR": eur_fx, "CHF": chf_fx, "BRL": 1}[row["currency"]]
    value = (Decimal(str(row["amount"])) * Decimal(str(fx))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return money_brl(value) + " (observado)"


def observed_eur_display(value):
    """Round descriptive prices consistently with the financial audit, without mutating them."""
    from decimal import Decimal, ROUND_HALF_UP
    return format(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), ".2f")


def housing_option_label(row):
    price = ("Preço não informado" if row["amount"] is None else
             f'{row["currency"]} {row["amount"]:,.2f} / {housing_display_unit(row)}')
    period = (f'{row["checkin"]} a {row["checkout"]}' if row["checkin"] else "Período não informado")
    return f'{row["name"]} · {price} · {period} · {LABELS[row["kind"]]}'


def render_housing_catalog(rows, research, names, scope, window, eur_fx, chf_fx):
    """Present the same validated observations in both read-only and edit modes."""
    from housing_finance_model import seasonal_housing_context, planning_housing_groups, dated_stay_context
    from data26a_housing_evidence_model import project_housing_evidence
    from stay_financial_projection import housing_planning_summary
    evidence=project_housing_evidence(research=research)
    st.caption(f"Câmbio das referências: R$ {eur_fx:g}/€ · R$ {chf_fx:g}/CHF. "
               "Hipóteses manuais ou adotadas podem preservar outro câmbio.")
    summary=[]
    for city in sorted(scope):
        ref=housing_planning_summary(city,window,rows,evidence,eur_fx,chf_fx)
        if not ref:
            summary.append({"Cidade":names[city],"Provável":"A pesquisar","Confiança":"Sem referência qualificada"})
            continue
        band=ref["band_brl"] or {}
        def money(v):
            return money_brl(v) if v is not None else "A pesquisar"
        summary.append({"Cidade":names[city],"Econômica":money(band.get("economy")),
                        "Provável":money(ref["expense_brl"]),"Conservadora":money(band.get("conservative")),
                        "Caução conservadora (fora da despesa)":money(ref["conservative_deposit_brl"]),
                        "Confiança":ref["basis"]})
    if summary:
        st.markdown("**Quanto reservar para hospedagem?**")
        st.caption("Referência pública automática, sem hipóteses manuais. O provável usa o mesmo produtor do orçamento; "
                   "econômica e conservadora são alternativas de planejamento, não despesas adicionais. "
                   "Valores brutos de moradia antes da alocação da taxa turística histórica. Encargos não comprovados ainda podem variar.")
        st.dataframe(summary,hide_index=True,width="stretch")
    observed = dated_stay_context(scope, window, rows, eur_fx=eur_fx)
    if observed:
        st.markdown("**Totais publicados para estas datas · referência de pesquisa**")
        st.caption("Imóveis individuais com layout revisado, mesmo canal e casal. "
                   "Encargos agregados publicados incluídos; preço final, disponibilidade, caução "
                   "e condições de trabalho remoto pendentes. Amostra limitada, não faixa recomendada "
                   "nem valor adotável. Não somar ao orçamento acima.")
        st.dataframe([{"Cidade": names[r["base_id"]], "Imóveis": r["count"],
                       "Menor (EUR)": observed_eur_display(r["eur"]["min"]),
                       "Mediana (EUR)": observed_eur_display(r["eur"]["median"]),
                       "Maior (EUR)": observed_eur_display(r["eur"]["max"]),
                       "Menor (R$)": money_brl(r["brl"]["min"]),
                       "Mediana (R$)": money_brl(r["brl"]["median"]),
                       "Maior (R$)": money_brl(r["brl"]["max"]),
                       "Sensibilidade da mediana": ("Amostra única" if r["leave_one_out_max_fraction"] is None
                           else f'{r["leave_one_out_max_fraction"]:.1%} ao retirar um imóvel'),
                       "Conflitos excluídos": r["conflicts_excluded"]}
                      for r in observed], hide_index=True, width="stretch")
    groups=planning_housing_groups(scope,window,rows,evidence)
    seasonal = seasonal_housing_context(scope, window, eur_fx=eur_fx, chf_fx=chf_fx)
    if groups or seasonal:
        with st.expander("Faixas comparáveis e tarifas sazonais"):
            if groups:
                st.markdown("**Faixas de aluguel — amostras comparáveis**")
                st.caption("Somente aluguel/encargos anunciados, sem taxas adicionais ou caução. "
                           "Mensalidade inteira arredondada para cima é uma hipótese. Faixas não são previsões de mercado; "
                           "o aluguel central pode integrar a estimativa automática; não somar alternativas.")
                st.dataframe([{"Cidade":names[g["base_id"]],"Quartos":g["bedrooms"],
                               "Amostras":g["count"],"Contas incluídas":", ".join(g["utilities_included"]),
                               "Plataforma":g["platform"],"Cobrança":str(g["billing_months"])+" mês(es)" if g["billing_months"] else "por 30 noites",
                               "Menor (EUR)":str(g["min_eur"]) if g["count"]>=2 else None,
                               "Referência central (EUR)":str(g["central_eur"]),
                               "Maior (EUR)":str(g["max_eur"]) if g["count"]>=2 else None,
                               "Limitação":"Amostra única" if g["count"]==1 else "Amostra pequena" if g["count"]<5 else "Amostra documental",
                               "Limpeza por alternativa (EUR)":"; ".join(f'{s["name"]}: '+("?" if s["cleaning_eur"] is None else str(s["cleaning_eur"])) for s in g["samples"]),
                               "Caução por alternativa (EUR)":"; ".join(f'{s["name"]}: '+("?" if s["deposit_eur"] is None else str(s["deposit_eur"])) for s in g["samples"]),
                               "Fontes":"; ".join(s["source_url"] for s in g["samples"])}
                              for g in groups],hide_index=True,width="stretch")
            if any(g["platform"]=="morningcroissant" for g in groups):
                st.caption("MorningCroissant: [taxa de serviço anunciada](https://www.morningcroissant.fr/page/frais-de-service) "
                           "entre €149 e um mês de aluguel; valor individual a confirmar. Caução não é despesa.")
            if seasonal:
                st.markdown("**Tarifas sazonais publicadas — cenário ilustrativo**")
                st.caption("Subtotal hipotético para a janela, não cotação nem adoção. "
                           "Cauções fora da despesa; taxas e condições incompletas. O aluguel pode integrar a estimativa automática; não somar novamente.")
                st.dataframe([{"Cidade": names[r["base_id"]], "Imóvel": r["name"],
                               "Tarifas publicadas": r["tariffs"],
                               "Subtotal parcial (EUR)": str(r["partial_expense_eur"]) if r["partial_expense_eur"] is not None else "Pendente",
                               "Subtotal parcial (R$)": money_brl(r["partial_expense_brl"]) if r["partial_expense_brl"] is not None else "Pendente",
                               "Caução (EUR)": str(r["deposit_eur"]) if r["deposit_eur"] is not None else "Desconhecida",
                               "Condições": r["reason"], "Fonte": r["source_url"], "Consulta": r["checked_at"]}
                              for r in seasonal], hide_index=True, width="stretch")
    visible=[x for x in rows if x["base_id"] in scope]
    if not visible:
        st.info("Nenhuma referência documental para estas cidades. Isso não significa custo zero.")
        return []
    table=[]
    visible=sorted(visible, key=lambda r:(r["base_id"],r.get("property_key") or r["id"],r["kind"]))
    for row in visible:
        h=housing_finance_hypothesis(row,window,eur_fx=eur_fx,chf_fx=chf_fx) if row["applicable"] else None
        table.append({"Cidade":names[row["base_id"]],"Imóvel":row["name"],
                      "Identidade do imóvel":row.get("property_key"),
                      "Evidência":LABELS[row["kind"]],
                      "Preço original":("Não informado" if row["amount"] is None else
                        f'{row["currency"]} {row["amount"]:,.2f} / ' + housing_display_unit(row)),
                      "Datas da referência": (f'{row["checkin"]} a {row["checkout"]}' if row["checkin"] else None),
                      "Valor conhecido (R$)":money_brl(h["known_expense_brl"]) if h else observed_total_display(row,window,eur_fx,chf_fx),
                      "Escopo":("Total inclusivo declarado/documental" if h and h["complete_expense"] else
                               "Hipótese parcial · "+("mensalidades informadas" if row["unit"]=="month" and row["quantity"]>1 else
                               "pró-rata de 30 noites" if row["unit"] in ("month","30_nights") else "por noite" if row["unit"]=="night" else "estadia") if h else "Mensal anunciado · não é total" if row["kind"]=="preliminary_monthly" else
                               "Total observado · encargos publicados incluídos" if row["kind"]=="preliminary_stay_total" else "Não aplicável"),
                      "Compatibilidade":"A confirmar" if row["requires_confirmation"] and h else "Hipótese aplicável" if h else "Contexto · não adotável" if row["kind"]=="preliminary_stay_total" else "Não aplicável à hipótese",
                      "Fonte": safe_housing_source(row.get("source_url")),
                      "Consulta": row.get("checked_at"),
                      "Limitações": " · ".join(row.get("limitations") or ()),
                      "Condições": row.get("contract_terms"),
                      "Cancelamento": row.get("cancellation_terms")})
    observations = list(zip(visible, table))
    current, other = split_other_stay_windows(observations,window)
    priced, unpriced = split_housing_observations(current)
    st.markdown("**Imóveis com pelo menos um preço informado**")
    st.caption("Preços observados, não cotações finais. Não some observações nem compare totais parciais como equivalentes.")
    if priced:
        st.markdown(housing_reference_markup(priced),unsafe_allow_html=True)
    else:
        st.caption("Nenhuma referência com preço informado.")
    if unpriced:
        with st.expander("Imóveis e referências sem preço informado"):
            st.markdown(housing_reference_markup(unpriced),unsafe_allow_html=True)
    if other:
        with st.expander(f"Outras datas · {len(other)} totais publicados (não extrapolar)"):
            st.markdown(housing_reference_markup(other),unsafe_allow_html=True)
    with st.expander("Tabela completa de evidências e identidades"):
        st.dataframe(table,hide_index=True,width="stretch",
                     column_config={"Fonte": st.column_config.LinkColumn("Fonte")})
        st.caption("Observações com a mesma identidade são do mesmo imóvel, não alternativas independentes.")

    return visible


def render_housing_consultation(plan, base_id, window, eur_fx, chf_fx, *, custom=False, focus=False):
    """Read-only public catalog; retain only scoped presentation filters."""
    from financial_quote_handoff import open_financial_quotes
    context = "alternative" if custom else "official"
    open_key = "ux145_housing_consult_"+context
    compare_key = "ux145_housing_compare_"+context
    memory_key = "ux145_housing_filters_"+context
    scope = (st.session_state.get("rec03a_identity"), plan["plan_id"], base_id,
             window["checkin"], window["checkout"], window["nights"], window["travelers"])
    memory = st.session_state.get(memory_key)
    if not isinstance(memory, dict) or memory.get("scope") != scope:
        # Keep an explicit focus request on first entry; discard stale filters.
        if memory is not None:
            st.session_state.pop(open_key,None)
            st.session_state.pop(compare_key,None)
        memory = {"scope":scope,"open":False,"cities":[]}
    if focus:
        st.session_state[open_key] = True
    else:
        st.session_state.setdefault(open_key,memory["open"])
    st.button("Consultar todas as cotações", key="ux145_housing_quotes_"+context,
              on_click=open_financial_quotes,args=(st.session_state,context))
    opened = st.checkbox("Comparar referências de moradia",key=open_key)
    memory = {**memory,"open":opened}
    st.session_state[memory_key] = memory
    if not opened:
        return
    try:
        research, rows = load_housing_references(window, plan["plan_id"])
        names = {x["id"]: x["name"] for x in research["cities"]}
        if base_id not in names:
            st.info("Cidade ainda sem cadastro na pesquisa de moradia.")
            return
        st.session_state[compare_key] = [city for city in st.session_state.get(compare_key,memory["cities"])
                                         if city in names]
        compare = st.multiselect("Outras cidades para comparar", list(names),
                                 format_func=lambda x: names[x], key=compare_key,
                                 placeholder="Selecione as cidades para comparar")
        st.session_state[memory_key] = {**memory,"cities":list(compare)}
        render_housing_catalog(rows,research,names,set(compare)|{base_id},window,eur_fx,chf_fx)
    except (ValueError, KeyError, TypeError, OSError):
        st.warning("Referências indisponíveis; consulte Cotações. O orçamento não foi alterado.")


def render_housing_evidence(plan, base_id, window, eur_fx, chf_fx, tax_provision, *, disabled=False, rent_reference=None, scenario_id=None, allow_current_adoption=False, focus_housing=False, catalog_fx=None):
    """Simulation confirmation is temporary; explicit adoption can be saved privately."""
    if disabled:
        st.session_state.pop(ACTIVE,None)
        return None
    context=(plan["plan_id"],st.session_state.get("rec03a_identity"),base_id)
    ns=editor_namespace(plan,context[1],base_id,window)
    quote_ctx=active_reference(st.session_state,plan,base_id,window) if ACTIVE in st.session_state else None
    # Save only widgets actually rendered in the active editor. Restore a
    # draft only after the underlying source and scope have been revalidated.
    draft = quote_ctx.get("draft", {}) if quote_ctx else {}
    rendered = {}
    def tracked(widget, *args, **kwargs):
        widget_key = kwargs.get("key")
        if quote_ctx and widget_key:
            if widget_key not in st.session_state and widget_key in draft:
                st.session_state[widget_key] = draft[widget_key]
            value = widget(*args, **kwargs)
            rendered[widget_key] = value
            if st.session_state.get(ACTIVE) is not None:
                quote_ctx["draft"] = dict(rendered)
                st.session_state[ACTIVE] = quote_ctx
            return value
        return widget(*args, **kwargs)
    handoff=comparison_housing_reference(st.session_state.get("rec08_hypotheses",{}).get(base_id),
        window,plan_id=context[0],identity=context[1],scope=st.session_state.get("rec03a_scope"))
    if focus_housing:
        st.session_state[ns+"open"] = True
    with st.expander("Pesquisar e utilizar referências de hospedagem", expanded=bool(quote_ctx) or focus_housing):
        if quote_ctx:
            st.caption("Referência encaminhada de Cotações. Revise as condições e confirme explicitamente.")
            st.button("Voltar às cotações",key=ns+"return_quotes",on_click=select_public_task,
                      args=(st.session_state,"Orçamento","Cotações"))
        if quote_ctx and quote_ctx.get("fresh"):
            st.session_state[ns+"open"] = True
            st.session_state[ns+"simple"] = quote_ctx["kind"] == "simple"
            st.session_state[ns+"market"] = quote_ctx["kind"] == "assisted"
        if not tracked(st.checkbox,"Consultar evidências de moradia",key=ns+"open"):
            # Turning off the editor must revoke a previously saved approval.
            if quote_ctx:
                for stale in list(st.session_state):
                    if isinstance(stale,str) and stale.startswith(ns) and stale.endswith("_apply"):
                        st.session_state.pop(stale,None)
            return None
        research=load_research(include_candidates=True)
        names={x["id"]:x["name"] for x in research["cities"]}
        if base_id not in names:
            st.session_state.pop(ACTIVE,None)
            st.info("Cidade ainda sem cadastro na pesquisa de moradia.")
            return None
        st.caption(f'{window["checkin"]} a {window["checkout"]} · {window["nights"]} noites · dois adultos. '
                   'Anúncios históricos não comprovam preço de 2027; alternativas não são somadas.')
        market=[]
        if tracked(st.checkbox,"Incluir minhas pesquisas assistidas",value=bool(handoff and handoff["id"].startswith("assisted:")),key=ns+"market"):
            from housing_assisted_ui import market_inputs
            market=market_inputs(plan)["market_observations"]
        simple=[]
        if tracked(st.checkbox,"Consultar minhas cotações privadas",key=ns+"simple"):
            from quote_research_ui import private_quote_collection
            _,collection=private_quote_collection(key=ns+"refresh_quotes",auto_load=not bool(quote_ctx))
            if collection is not None:
                simple=collection["quotes"]
        try:
            _,rows=load_housing_references(window,plan["plan_id"],market=market,simple=simple,research=research)
        except (ValueError,KeyError,TypeError,OSError) as exc:
            st.warning("Evidências de hospedagem indisponíveis; mantenha a provisão ou informe hipótese manual.")
            return None
        compare=st.multiselect("Outras cidades para comparar",list(names),default=[],
                               format_func=lambda x:names[x],key=ns+"compare",
                               placeholder="Selecione as cidades para comparar")
        scope=set(compare)|{base_id}
        catalog_eur, catalog_chf = catalog_fx if catalog_fx is not None else (eur_fx,chf_fx)
        visible=render_housing_catalog(rows,research,names,scope,window,catalog_eur,catalog_chf)
        if not visible:
            st.session_state.pop(ACTIVE,None)
            return None
        st.caption("Apenas a cidade selecionada na simulação pode fornecer uma hipótese de substituição.")
        applicable={x["id"]:x for x in visible if x["base_id"]==base_id and x["applicable"]
                    and private_allowed(st.session_state,plan,x["kind"])}
        if st.session_state.get(ns+"selected") not in applicable:
            st.session_state.pop(ns+"selected",None)
        if quote_ctx and quote_ctx.get("id") is not None:
            candidate=matching_reference(quote_ctx,list(applicable.values()),window)
            if candidate is None:
                st.warning("A referência encaminhada mudou ou não está mais disponível. Selecione novamente; nada foi aplicado.")
                for stale in list(st.session_state):
                    if isinstance(stale,str) and stale.startswith(ns) and stale not in (
                            ns+"open",ns+"simple",ns+"market",ns+"compare",ns+"refresh_quotes"):
                        st.session_state.pop(stale,None)
                quote_ctx=switch_editor_reference(st.session_state,quote_ctx,None,window,rendered)
                draft={}
            elif quote_ctx.get("fresh"):
                st.session_state[ns+"selected"]=candidate["id"]
                quote_ctx["fresh"]=False
            elif ns+"selected" not in st.session_state:
                st.session_state[ns+"selected"]=draft.get(ns+"selected",candidate["id"])
        if handoff and handoff["id"] in applicable:
            candidate=applicable[handoff["id"]]
            if candidate["source_url"]==handoff["source_url"]:
                st.caption("Referência adotada anteriormente no comparador: "+candidate["name"]+
                    ". Hipótese anterior de moradia em euros: "+str(handoff["previous_amount_eur"])+
                    ". Revise os valores atuais e confirme a aplicação; ajustes manuais do comparador não são importados automaticamente.")
                st.button("Reutilizar imóvel do comparador",key=ns+"handoff",on_click=lambda: st.session_state.update({ns+"selected":handoff["id"]}))
        labels = {ref_id: housing_option_label(row) for ref_id, row in applicable.items()}
        counts = {}
        for label in labels.values():
            counts[label] = counts.get(label, 0) + 1
        selected=tracked(st.selectbox,"Referência para a cidade simulada",[None,*applicable],
                              format_func=lambda x:"Manter provisão / informar manualmente" if x is None else
                              labels[x]+(f" · observação {x}" if counts[labels[x]]>1 else ""),key=ns+"selected")
        if quote_ctx and selected != quote_ctx["id"]:
            # The selector is already mounted; clear only the previous detail
            # widgets, before any new detail control is created.
            for stale in list(st.session_state):
                if isinstance(stale,str) and stale.startswith(ns) and stale not in (
                        ns+"open",ns+"simple",ns+"market",ns+"compare",ns+"refresh_quotes",ns+"selected"):
                    st.session_state.pop(stale,None)
            quote_ctx=switch_editor_reference(st.session_state,quote_ctx,
                                               applicable.get(selected),window,rendered)
            draft={}
        if selected is None or selected not in applicable:
            return None
        row=applicable[selected]
        # Restore only original inputs for an explicit, matching handoff.
        # Never restore approval checkboxes or another property's values.
        prior=None
        if quote_ctx and quote_ctx.get("id")==selected:
            from financial_adoption_model import decisions
            from financial_adoption_archive import housing_inputs
            original=decisions(st.session_state,plan).get("housing",{}).get("inputs")
            if original and original["scenario_id"]==scenario_id and original["window"]==window and original["row"]["id"]==selected:
                if housing_inputs({**original,"row":row})==original:
                    prior=original
                else:
                    st.warning("A referência anterior mudou. Revise as condições; os complementos anteriores não serão reaplicados.")
        if prior:
            eur_fx=tracked(st.number_input,"Câmbio da hipótese de moradia (R$/€)",min_value=0.01,max_value=1000.,value=float(prior["eur_fx"]),step=0.05,key=ns+"review_eur")
            chf_fx=tracked(st.number_input,"Câmbio da hipótese de moradia (R$/CHF)",min_value=0.01,max_value=1000.,value=float(prior["chf_fx"]),step=0.05,key=ns+"review_chf")
            st.caption("Câmbio próprio da hipótese de moradia, independente das demais despesas.")
        st.caption(f"Câmbio desta hipótese: R$ {eur_fx:g}/€ · R$ {chf_fx:g}/CHF. "
                   "Pode diferir do câmbio das referências automáticas.")
        token=evidence_token({k:v for k,v in row.items() if k!="related_observations"},
                             window,[context,eur_fx,chf_fx,tax_provision,scenario_id])[:24]
        key=ns+token+"_"
        if prior and not st.session_state.get(key+"review_seeded"):
            defaults={key+"billing":"Meses inteiros cobrados" if prior["charged_months"] is not None else "Proporcional a 30 noites",
                      key+"tax_mode":"Substituir parcela identificada" if prior["included_fee_brl"] else "Manter provisão de taxas (conservador)",
                      key+"covered":float(prior["included_fee_brl"])}
            if prior["charged_months"] is not None:
                defaults[key+"months"]=prior["charged_months"]
            for field,value in prior["supplements"].items():
                if value is not None:
                    defaults[key+field+"_enabled"]=True
                    defaults[key+field]=float(value)
            for name,value in defaults.items():
                if name not in st.session_state:
                    st.session_state[name]=value
            st.session_state[key+"review_seeded"]=True
        st.caption("Fonte consultada em "+str(row["checked_at"] or "data desconhecida"))
        if safe_housing_source(row["source_url"]):
            st.link_button("Abrir fonte",row["source_url"])
        for note in row["limitations"]:
            st.caption(note)
        if row["contract_terms"]:
            st.write("Condições: "+row["contract_terms"])
        if row["cancellation_terms"]:
            st.write("Cancelamento: "+row["cancellation_terms"])
        if row["components"]:
            st.write("Componentes originais ("+row["currency"]+")")
            st.dataframe([{"Componente":COMPONENTS[k],"Valor":f"{v:,.2f}" if v is not None else "Desconhecido"}
                          for k,v in row["components"].items()],hide_index=True,width="stretch")
        if row["requires_confirmation"] and not tracked(st.checkbox,"Confirmo que a referência é adequada a dois adultos e à duração; ainda é uma hipótese",key=key+"scope_ack"):
            return None
        months=None
        if row["unit"]=="month" and row["quantity"]>1:
            months=row["quantity"]
            st.caption(f"{months} mensalidades já informadas na cotação; não serão prorateadas.")
        elif row["unit"]=="month":
            billing=tracked(st.radio,"Hipótese de cobrança",("Proporcional a 30 noites","Meses inteiros cobrados"),
                             key=key+"billing")
            if billing=="Meses inteiros cobrados":
                months=tracked(st.number_input,"Quantidade de mensalidades da referência",1,12,
                                       max(1,(window["nights"]+29)//30),1,key=key+"months")
        supplements={}
        allowed=missing_supplement_fields(row)
        if allowed:
            st.caption("Complementos opcionais para a estadia inteira, na moeda original. Informe exclusivamente despesas ainda não incluídas. Vazio permanece desconhecido; zero é explícito.")
            for field in allowed:
                if tracked(st.checkbox,"Informar "+COMPONENTS[field].lower()+" não incluída / desconhecida ("+row["currency"]+")",key=key+field+"_enabled"):
                    supplements[field]=tracked(st.number_input,COMPONENTS[field]+" adicional / conhecida ("+row["currency"]+")",0.,100000.,0.,50.,key=key+field)
        h=housing_finance_hypothesis(row,window,eur_fx=eur_fx,chf_fx=chf_fx,charged_months=months,supplements=supplements)
        st.write("Despesa conhecida da estadia: "+money_brl(h["known_expense_brl"]))
        st.caption("Caução separada: "+(money_brl(h["deposit_brl"]) if h["deposit_brl"] is not None else "desconhecida"))
        if h["housing_resources_brl"] is not None:
            st.caption("Despesa conhecida + caução: "+money_brl(h["housing_resources_brl"])+"; não é cronograma de pagamento.")
        if not h["complete_expense"]:
            st.warning("Hipótese parcial: contas, taxas ou outras despesas desconhecidas podem elevar o valor necessário.")
        covered=0.
        choice=tracked(st.radio,"Conciliação com taxas já previstas",("Manter provisão de taxas (conservador)",
                    "Substituir parcela identificada"),key=key+"tax_mode")
        if choice=="Substituir parcela identificada":
            if tax_provision is None or tax_provision<=0:
                st.warning("Não há provisão identificada que permita dedução.")
                return None
            # Only a total including fees or a separate known fee justifies reconciliation.
            if h["reconcilable_fee_brl"]<=0:
                st.warning("Esta referência não identifica taxas incluídas; não há dedução segura.")
                return None
            max_covered=housing_reconciliation_limit(h,tax_provision)
            covered_key=key+"covered"
            if st.session_state.get(covered_key,draft.get(covered_key,0))>max_covered:
                st.session_state[covered_key]=0.
            covered=tracked(st.number_input,"Parcela de limpeza, serviço ou tributos já provisionada (R$)",0.,max_covered,0.,50.,
                                    key=covered_key)
            if covered<=0:
                return None
        else:
            st.caption("A provisão histórica fica intacta; pode haver sobreposição ainda não reconciliada.")
        if rent_reference is not None:
            delta=money_delta(h["known_expense_brl"])-money_delta(covered)-money_delta(rent_reference)
            st.caption("Referência de moradia considerada nesta simulação: "+money_brl(rent_reference)+
                       " · hipótese conhecida: "+money_brl(h["known_expense_brl"])+
                       " · dedução de taxas já previstas: "+money_brl(covered))
            st.write("Diferença das parcelas consideradas: "+money_brl(delta))
            st.caption("Comparação com a provisão sem hipótese de imóvel, não economia confirmada. "
                       "Caução separada; despesas desconhecidas não foram somadas.")
        previous=quote_ctx.get("previous_housing") if quote_ctx else None
        if (previous and previous.get("basis")==[scenario_id,eur_fx,chf_fx,tax_provision]
                and previous.get("base_id")==base_id and previous.get("window")==window
                and previous.get("net_brl") is not None):
            before=money_delta(previous["net_brl"])
            after=money_delta(h["known_expense_brl"])-money_delta(covered)
            summary=("Moradia considerada anteriormente (líquida): "+money_brl(before)+
                     " · nova parcela conhecida líquida: "+money_brl(after))
            if (previous.get("conditions_pending") is False and h.get("complete_expense")
                    and all(previous["coverage"][k]=="complete" for k in ("rent","housing_fees","utilities"))):
                summary+=" · diferença: "+money_brl(after-before)+". Não inclui mudanças de outras despesas."
            else:
                summary+=". Cobertura ou condições parciais; não interpretar como economia."
            st.caption(summary)
        confirmation=key+sha256(repr((months,covered,choice,supplements)).encode()).hexdigest()[:12]+"_apply"
        if not tracked(st.checkbox,"Usar esta hipótese para substituir a moradia nesta simulação",key=confirmation):
            return None
        if allow_current_adoption:
            from financial_adoption_model import adopt_housing
            if row["kind"] in ("structured", "monthly_data47b", "assisted"):
                st.caption("A adoção atualiza o orçamento da viagem nesta sessão, não constitui reserva e mantém as condições a revisar.")
                if st.button("Adotar moradia no orçamento da viagem", key="fin06b_" + confirmation):
                    try:
                        adopt_housing(st.session_state, plan, {
                            "row": row, "window": window, "scenario_id": scenario_id,
                            "eur_fx": eur_fx, "chf_fx": chf_fx, "charged_months": months,
                            "supplements": supplements, "included_fee_brl": covered,
                        }, tax_provision)
                    except ValueError as exc:
                        st.warning(str(exc))
                    else:
                        st.success("Moradia adotada no orçamento atual; não é uma reserva. Parcela líquida considerada: "
                                   +money_brl(h["known_expense_brl"]-covered)+". Caução fora da despesa.")
            else:
                st.caption("Para adoção no orçamento, selecione uma referência com imóvel inteiro e capacidade documentados.")
        return {**h,"included_fee_brl":covered,"name":row["name"],"kind":row["kind"],
                "source_url":row["source_url"],"checked_at":row["checked_at"],"currency":row["currency"],
                "unit":row["unit"],"charged_months":months,"review_eur_fx":eur_fx,"review_chf_fx":chf_fx}
