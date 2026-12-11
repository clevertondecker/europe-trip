"""UX133A: diagnosis and pending research, with independent semantic scopes."""
import logging
import streamlit as st

from base_research_expanded_model import load_research
from trip01_supplemental_discovery import build_exploration_discovery
from rec06_base_research_model import current_projection_options
from ux_shared_ui_presentation import section_heading
from ux_widget_state import widget_state, navigation_widget_state
from ux132_coverage_shared import search_key
from ux132_research_coverage_model import build_coverage_view
from ux132_research_coverage_ui import render_rail_coverage
from ux132c1_attraction_coverage_model import build_attraction_view
from ux132c1_attraction_coverage_ui import render_attraction_coverage
from ux132c2_living_coverage_model import build_living_view
from ux132c2_living_coverage_ui import render_scoped_city, render_audit_indicators
from ux133a_coverage_model import select_ids, scope_rail, scope_attractions, scope_living, base_rows, pending_rows, living_summary
from rec08_economic_comparison_model import housing_window
from ux502_destination_interests_model import empty_interests, selected_destinations_for_comparison

_LOG = logging.getLogger(__name__)
MODES = ("Diagnóstico", "Pendências")
AREAS = ("Cidades-base", "Transporte", "Atrações")


def _ratio(n, total):
    return f"{n}/{total}" if total else "N/A"


def _choice(label, key, options):
    return st.segmented_control(label, options, **navigation_widget_state(key, options)) or st.session_state[key + "_shadow"]


def _select_scope(label, key, names, options, interest=None):
    scope = st.selectbox(label, options, **widget_state(key, options[0], lambda v: v in options))
    if scope == "Personalizada":
        field = key + "_ids"
        # Reconcile deleted IDs without turning a deliberate empty selection into all.
        stored = st.session_state.get(field + "_shadow", [])
        st.session_state[field + "_shadow"] = select_ids(names, stored if isinstance(stored, list) else [])
        selected = st.multiselect("Selecionar " + label.lower(), list(names),
                                  format_func=names.__getitem__,
                                  placeholder="Selecione uma ou mais opções",
                                  **widget_state(field, [], lambda v: isinstance(v, list) and all(k in names for k in v)))
        return select_ids(names, selected)
    if scope == "De interesse":
        return select_ids(names, interest or [])
    return list(names)


def _load_domain(label, loader):
    try:
        return loader()
    except Exception:
        _LOG.exception("Coverage projection unavailable: %s", label)
        st.warning(label + ": informações indisponíveis nesta consulta, não ausência de pesquisa.")
        return None


def _summary(living, rail, attractions):
    st.markdown("#### Estado da pesquisa")
    a, b = st.columns(2)
    if living is not None:
        m = living["housing_monthly_offers"]
        a.metric("Bases com moradia mensal qualificada", _ratio(m["qualified_covered"], m["total"]))
        a.caption(f'{_ratio(m["covered"], m["total"])} bases com referência documental · {m["qualified"]} anúncios qualificados · {m["preliminary"]} preliminares.')
        c = living["counts"]
        b.metric("Internet residencial confirmada para 2027", _ratio(c["with_residential_internet"], c["bases"]))
        b.caption(f'{c["bases"]} de {m["total"]} bases do recorte auditadas; restantes fora da auditoria histórica.')
    else:
        a.caption("Moradia: indisponível.")
        b.caption("Trabalho remoto: indisponível.")
    c, d = st.columns(2)
    if rail is not None:
        counts = rail["global"]
        c.metric("Conexões com referência de ida", _ratio(counts["timed"], counts["eligible"]))
        qualified = rail["integral_global"]
        c.metric("Conexões de ida utilizáveis", _ratio(qualified["usable"], counts["eligible"]))
        c.caption(f'{qualified["usable_rail"]} ferroviárias · {qualified["usable_integral"]} alternativas integrais · {qualified["inconclusive"]} inconclusivas · {qualified["gap"]} lacunas efetivas.')
        direction = rail["direction_global"]
        c.caption(f'Retorno utilizável na matriz: {_ratio(direction["return_usable"], counts["eligible"])} · ambos os sentidos: {_ratio(direction["bilateral_usable"], counts["eligible"])} · {direction["return_not_assessed"]} retornos fora da matriz inversa.')
        c.caption(f'{counts["historical"]} históricas · {counts["indicative"]} indicativas · {counts["local"]} locais fora do denominador. Não mede viabilidade.')
    else:
        c.caption("Transporte: indisponível.")
    if attractions is not None:
        counts = attractions["counts"]
        d.metric("Destinos com atrações catalogadas", _ratio(counts["destinations_with_attractions"], counts["destinations"]))
        d.caption(f'{counts["attractions"]} atrações únicas · recorte independente de destinos.')
    else:
        d.caption("Atrações: indisponíveis.")


def _render_subject_summary(view, window):
    counts = living_summary(view, window)
    labels = (
        ("Moradia mensal documentada", "monthly_documented"),
        ("Moradia mensal qualificada", "monthly_qualified"),
        ("Três anúncios no mesmo grupo", "monthly_comparable"),
        ("Mercado agregado (histórico)", "market"),
        ("Referência mínima de alimentação", "dining"),
        ("Cotações documentadas na janela", "quoted"),
        ("Três cotações completas na mesma moeda e janela", "three_complete"),
    )
    st.dataframe([{"Indicador": label, "Bases no recorte": _ratio(counts[key], counts["bases"])}
                  for label, key in labels], hide_index=True, width="stretch", key="ux133a_subject_summary")
    st.caption(f'Janela do planejamento: {window["checkin"]} a {window["checkout"]} · '
               "documentação não confirma disponibilidade. Referências históricas e anúncios mensais não são cotações.")


def _render_bases(view, window):
    if st.checkbox("Consultar cobertura consolidada por assunto", **widget_state("ux133a_subject_summary_visible", False, lambda v: isinstance(v, bool))):
        _render_subject_summary(view, window)
    rows = base_rows(view)
    query = st.text_input("Pesquisar cidade-base", **widget_state("ux133a_base_query", "", lambda v: isinstance(v, str)))
    visible = [r for r in rows if search_key(query) in search_key(r["name"])]
    st.caption(f'{len(visible)} de {len(rows)} bases no recorte. Busca e ordenação da tabela não alteram os indicadores.')
    if not visible:
        st.info("Nenhuma cidade corresponde ao recorte ou à busca.")
        return
    st.dataframe([{"Cidade-base": r["name"],
                   "Hospedagem mensal": (f'{r["qualified"]} qualif. · {r["preliminary"]} prelim.'
                                         if r["documented"] else "Sem registro"),
                   "Cotações datadas": r["quotes"],
                   "Alimentação": r["food"],
                   "Coworking": r["coworking"], "Internet 2027": r["internet"], "Clima": r["climate"]}
                  for r in visible], hide_index=True, width="stretch", key="ux133a_city_matrix")
    names = {r["id"]: r["name"] for r in visible}
    ident = st.selectbox("Cidade para detalhar", list(names), format_func=names.__getitem__,
                         **widget_state("ux133a_city", next(iter(names)), lambda v: v in names))
    topics = ("Hospedagem", "Alimentação e custos", "Trabalho remoto", "Clima")
    topic = st.selectbox("Assunto", topics, **widget_state("ux133a_topic", topics[0], lambda v: v in topics))
    render_scoped_city(view, ident, topic)
    work = view.get("coworking_references", {}).get(ident)
    if topic == "Trabalho remoto" and work and work.get("price_basis") == "per_person_month_excluding_vat":
        st.markdown("**Alternativa documental de coworking**")
        st.write(f'{work["name"]} · €{work["price_eur"]:g}/pessoa/mês, sem IVA · {work["schedule"]}')
        st.caption(work["address"] + " · " + work["note"])
        st.caption("Não comprova a internet da moradia, dois postos disponíveis nem custo total em 2027.")
        st.markdown("[Fonte do fornecedor]("+work["source_url"]+")")
    if st.checkbox("Consultar indicadores da auditoria histórica",
                   **widget_state("ux133a_audit_context", False, lambda v: isinstance(v, bool))):
        render_audit_indicators(view["counts"])


def _render_pending(living, rail, attractions, window):
    rows = pending_rows(living, rail, attractions, window=window)
    domains = ("Todos", *AREAS)
    states = ("Todos", *sorted({r["state"] for r in rows}))
    relevance_options = ("Para decidir", "Complementar", "Não classificada")
    a, b = st.columns(2)
    domain = a.selectbox("Domínio", domains, **widget_state("ux133a_pending_domain", domains[0], lambda v: v in domains))
    state = b.selectbox("Estado", states, **widget_state("ux133a_pending_state", states[0], lambda v: v in states))
    topics = ("Todos", *sorted({r["topic"] for r in rows if domain == "Todos" or domain == r["domain"]}))
    topic = st.selectbox("Assunto", topics, **widget_state("ux133a_pending_topic", topics[0], lambda v: v in topics))
    query = st.text_input("Pesquisar cidade ou destino", **widget_state("ux133a_pending_query", "", lambda v: isinstance(v, str)))
    filtered = [r for r in rows if (domain == "Todos" or domain == r["domain"])
                and (state == "Todos" or state == r["state"]) and (topic == "Todos" or topic == r["topic"])
                and search_key(query) in search_key(r["name"])]
    counts = {g: sum(r["relevance"] == g for r in filtered) for g in relevance_options}
    group = st.selectbox("Relevância", relevance_options, format_func=lambda g: f"{g} ({counts[g]})",
                         **widget_state("ux133a_pending_relevance", relevance_options[0], lambda v: v in relevance_options))
    rows = [r for r in filtered if r["relevance"] == group]
    st.caption("Classificação decisória existente na auditoria; outros requisitos não recebem prioridade inventada.")
    if not rows:
        st.info("Nenhuma pendência neste filtro; isso não certifica a pesquisa completa. Consulte os demais grupos.")
        return
    page_size = 30
    pages = list(range((len(rows) - 1) // page_size + 1))
    page = st.selectbox("Página de pendências", pages, format_func=lambda p: f"{p+1} de {len(pages)}",
                        **widget_state("ux133a_pending_page", 0, lambda v: v in pages))
    visible = rows[page*page_size:(page+1)*page_size]
    st.caption(f"{len(visible)} de {len(rows)} pendências neste grupo.")
    st.dataframe([{"Local": r["name"], "Informação": r["information"], "Estado": r["state"],
                   "O que sabemos": r["evidence"], "Próxima confirmação": r["action"], "Fonte": r["source"]}
                  for r in visible], hide_index=True, width="stretch",
                 column_config={"Fonte": st.column_config.LinkColumn("Fonte", display_text="Abrir fonte")},
                 key="ux133a_pending_table")
    index = {(r["domain"], r["id"], r["detail_id"], r["information"]): r for r in visible}
    chosen = st.selectbox("Consultar uma pendência", list(index),
                          format_func=lambda k: index[k]["name"] + " — " + index[k]["information"],
                          **widget_state("ux133a_pending_detail", next(iter(index)), lambda v: v in index))
    item = index[chosen]
    def open_detail():
        st.session_state["ux133a_mode_shadow"] = "Diagnóstico"
        st.session_state["ux133a_area_shadow"] = item["domain"]
        if item["domain"] == "Cidades-base":
            st.session_state["ux133a_city_shadow"] = item["id"]
            st.session_state["ux133a_base_query_shadow"] = ""
            st.session_state["ux133a_topic_shadow"] = item["topic"] if item["topic"] in ("Hospedagem", "Alimentação e custos", "Trabalho remoto", "Clima") else "Trabalho remoto"
        elif item["domain"] == "Transporte":
            st.session_state["ux132_coverage_section_shadow"] = "Cidades-base"
            st.session_state["ux132_search_bases_shadow"] = ""
            st.session_state["ux132_only_gaps_bases_shadow"] = False
            st.session_state["ux139_effective_gaps_bases_shadow"] = False
            st.session_state["ux132_detail_Cidades-base_shadow"] = item["id"]
            st.session_state["ux133a_rail_topic_shadow"] = "Conexões"
            st.session_state["ux132_status_bases_shadow"] = "Todas"
            st.session_state["ux132_connection_bases_city"] = item["id"]
            st.session_state["ux132_connection_bases_shadow"] = item["detail_id"]
            st.session_state["ux133a_pending_rail_target"] = (item["id"], item["detail_id"])
        else:
            st.session_state["ux132c1_search_shadow"] = ""
            st.session_state["ux132c1_only_gaps_shadow"] = False
            st.session_state["ux132c1_gap_shadow"] = "Todas as lacunas"
            st.session_state["ux132c1_destination_shadow"] = item["id"]
            if item["detail_id"]:
                st.session_state["ux132c1_attraction_shadow"] = item["detail_id"]
    st.button("Abrir evidências da pendência", on_click=open_detail, key="ux133a_open_pending")


def render_research_coverage(*, discovery=None, research=None):
    st.markdown(section_heading("COBERTURA DOCUMENTAL", "Cobertura dos dados",
        "O que sabemos e o que ainda precisamos confirmar.", variant="compact"), unsafe_allow_html=True)
    research = load_research(include_candidates=True) if research is None else research
    discovery = build_exploration_discovery() if discovery is None else discovery
    base_names = dict(sorted(((r["id"], r["name"]) for r in research["cities"]), key=lambda p: search_key(p[1])))
    dest_names = dict(sorted(((r["id"], r["name"]) for r in discovery["destinations"]), key=lambda p: search_key(p[1])))
    # The wishlist is explicit interest, not the confirmed itinerary or a base preference.
    try:
        interest = selected_destinations_for_comparison(st.session_state.get("ux502_interests", empty_interests()), discovery)
        dest_options = ("Todos", "De interesse", "Personalizada")
    except (ValueError, KeyError, TypeError):
        interest = []
        dest_options = ("Todos", "Personalizada")
        st.caption("Lista de interesse indisponível; use seleção personalizada de destinos.")
    a, b = st.columns(2)
    with a:
        bases = _select_scope("Cidades-base", "ux133a_base_scope", base_names, ("Todas", "Personalizada"))
    with b:
        destinations = _select_scope("Destinos", "ux133a_destination_scope", dest_names, dest_options, interest)
    st.caption(f'{len(bases)}/{len(base_names)} bases · {len(destinations)}/{len(dest_names)} destinos. '
               "O recorte de bases limita moradia e origens de transporte; atrações usam somente o recorte de destinos.")
    mode = _choice("Consulta", "ux133a_mode", MODES)
    window = housing_window(st.session_state.get("advisor_plan"))
    # One canonical build per domain per rerun; detail consumes the same scoped projection.
    living = _load_domain("Morar e trabalhar", lambda: scope_living(build_living_view(research=research), bases))
    rail = _load_domain("Transporte", lambda: scope_rail(
        build_coverage_view(research=research, discovery=discovery, projection_options=current_projection_options()), bases, destinations,
        all_destinations=st.session_state.get("ux133a_destination_scope_shadow") == "Todos"))
    attractions = _load_domain("Atrações", lambda: scope_attractions(build_attraction_view(discovery=discovery), destinations))
    if mode == "Pendências":
        _render_pending(living, rail, attractions, window)
    else:
        _summary(living, rail, attractions)
        st.divider()
        area = _choice("Explorar evidências", "ux133a_area", AREAS)
        if area == "Cidades-base" and living is not None:
            _render_bases(living, window)
        elif area == "Transporte" and rail is not None:
            render_rail_coverage(view=rail)
        elif area == "Atrações" and attractions is not None:
            render_attraction_coverage(view=attractions)
        else:
            st.info("Detalhamento indisponível nesta consulta.")
    with st.expander("Metodologia e limites"):
        st.write("Documentado não significa qualificado, disponível ou representativo. Cotações datadas são distintas de preços mensais e indicadores agregados.")
        st.caption("As cinco bases de pesquisa aprovadas em 25/11/2026 (Lille, Metz, Mulhouse, Nancy, Strasbourg) são recorte histórico, não finalistas. A auditoria histórica tem população própria.")
        st.caption("Tempos de ida ferroviários não comprovam retorno ou viabilidade; locais não integram o denominador de pares não locais. Atrações têm indicadores por destino e por atração. Nenhuma nota global de qualidade.")
        st.caption("Não auditado, sem registro, desconhecido, evidência negativa e não aplicável têm significados distintos. A tela é somente leitura e não altera o roteiro, orçamento ou recomendações.")
