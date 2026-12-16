"""Compact, read-only BASE04B research section in the existing comparison."""
import logging
import streamlit as st

from base04b_candidate_evidence_model import DATES, BANDS, sample_mode
from base04b_research_comparison_model import CANDIDATES, research_catalog, project_research_comparison
from destination_identity import canonical_destination_id
from rail_reference_projection_model import format_minutes

_LOG=logging.getLogger(__name__)
DAY_LABELS=dict(zip(DATES,("Sábado · 19/12/2026","Domingo · 20/12/2026","Terça · 22/12/2026")))


def _minutes(sample):
    return format_minutes((sample["duration_seconds"]+59)//60) if sample else "Sem amostra"


MODE_LABELS={"rail":"trem","mixed_rail_nonrail":"trem + trecho não ferroviário",
             "nonrail_unspecified":"não ferroviário (modalidade não discriminada)","unknown":"modalidade indeterminada"}
FLAG_LABELS={"same_stop_transfer_hypothesis":"troca na mesma parada, hipótese",
    "station_interchange_hypothesis":"troca de estação/plataforma, hipótese",
    "published_transfer_not_operational_guarantee":"transferência publicada, sem garantia operacional",
    "physical_interchange_not_published_rule":"ligação física sem regra de transferência publicada"}


def direction_notes(direction,day):
    """Supplement statuses cover the research scope, not necessarily this date."""
    notes=[]
    if direction["status"]=="preliminary_terminal_only" or direction.get("swiss_long_chain_status")=="preliminary_terminal_only":
        notes.append("Última milha pendente — estação de acesso, não atração")
    if direction.get("daytime_return_status")=="preliminary_multiday_only":
        notes.append("Retorno diurno encontrado fora da janela padrão; considerar pernoite")
    if direction.get("swiss_long_chain_status")=="preliminary_multiday_only":
        notes.append("Percurso longo em janela ampliada; não é bate-volta padrão")
    if direction.get("documentary_supplement_status")=="documentary_only_not_qualified":
        notes.append("Alternativa documental, sem percurso datado integral qualificado")
    if direction["status"]=="conflicting":
        notes.append("Evidência conflitante, excluída da contagem")
    if not direction["days"].get(day) and not notes:
        notes.append("Sem amostra limpa nesta data e janela; ausência de serviço não demonstrada")
    return notes


def _clock_label(seconds):
    day,hour=divmod(seconds,86400)
    h,minute=divmod(hour//60,60)
    return f"{h:02}:{minute:02}"+(f" (+{day}d)" if day else "")


def _band_row(name,kind,band,denominator):
    return {"Cidade":name,"Evidência":kind,"Destinos":f'{band["count"]}/{denominator}',
            **{f"≤{m} min":band["at_most_minutes"][str(m)] for m in BANDS}}


def _render_bands(rows):
    # Native text wraps on small screens. Avoid a canvas/dataframe with
    # seven columns that becomes unreadable in the narrow Streamlit layout.
    st.caption("Faixas acumuladas por trecho: 30 · 60 · 90 · 120 · 180 minutos.")
    for row in rows:
        values=" · ".join(f'≤{m}: **{row[f"≤{m} min"]}**' for m in BANDS)
        st.markdown(f'**{row["Cidade"]}** · {row["Evidência"]} · {row["Destinos"]} destinos  \n{values}')


def render_candidate_housing_references(catalog, picked, names):
    """Read-only DATA26A evidence in the opt-in research scope only."""
    from data26a_housing_evidence_model import project_housing_evidence
    evidence = project_housing_evidence(research=catalog)["candidates"]["by_base"]
    st.markdown("**Moradia nas candidatas · referências de pesquisa**")
    st.caption("Preços mensais anunciados ou tarifas documentais, não cotação integral. "
               "Sem adoção no orçamento, promoção de cidade ou garantia de disponibilidade.")
    from fin16_housing_context_model import load_fin16_context, shortlisted_references
    try:
        context = load_fin16_context()
    except (OSError, ValueError, KeyError, TypeError):
        _LOG.exception("FIN16 documentary summary unavailable")
        context = {}
        st.caption("Resumo FIN16 indisponível; referências anteriores preservadas.")
    if context:
        st.caption("FIN16 · pesquisa de 16/12/2026 · 23/09–11/11/2027, 49 noites, casal. "
                   "Meta: menos de €1.000 por 30 noites; teto de interesse €1.400. "
                   "Registros incluem aliases, exclusões e fontes históricas; não são imóveis distintos. "
                   "Nenhuma nova cotação integral qualificada; economia não comprovada.")
    show_fin16 = bool(context) and st.checkbox("Ver imóveis e tarifas anunciadas (FIN16)", key="fin16_show_housing_leads")
    for base in picked:
        if base not in CANDIDATES:
            continue
        st.markdown("**" + names[base] + "**")
        if base in context:
            summary = context[base]
            st.caption(
                f'{summary["documentary_records"]} registros documentais · '
                f'{summary["wifi_and_explicit_workspace"]} com Wi-Fi e espaço de trabalho anunciados · '
                f'{summary["qualified"]} novas cotações integrais qualificadas.'
            )
            if summary["wifi_and_dining_table_needing_adequacy_confirmation"]:
                st.caption(f'{summary["wifi_and_dining_table_needing_adequacy_confirmation"]} adicionais com Wi-Fi e mesa de refeições; adequação pendente.')
            st.caption("Lavadora, adequação para duas pessoas, disponibilidade e preço integral exigem confirmação por imóvel.")
        records = evidence.get(base, [])
        # Explicitly reconciled historical identity; do not deduplicate
        # other properties by a similar name alone.
        rechecks = {}
        if show_fin16 and base in context:
            for ident, name, url, _, description in shortlisted_references(base):
                if (base == "rouffach" and ident == "tourism-253001921"
                        and any(row["name"] == name for row in records)):
                    rechecks[name] = (url, description)
                    continue
                st.markdown(f"[{name}]({url})")
                st.caption(description)
            st.caption("Pistas selecionadas para investigação, não classificação de preço ou disponibilidade.")
        if not records:
            st.caption("Sem imóvel individual registrado neste recorte.")
        for row in records:
            st.markdown(f'[{row["name"]}]({row["source_url"]})')
            for obs in row.get("planning_observations", []):
                if obs["unit"] == "displayed_monthly":
                    st.caption(f'€ {obs["amount"]:,.2f} por mês exibido · '
                               f'{obs["checkin"]} a {obs["checkout"]} · dois adultos. '
                               "Imposto publicado incluído; total integral desconhecido.")
            st.caption(row["amenities"])
            st.caption(row["advertised_internet"])
            if row["name"] in rechecks:
                url, description = rechecks[row["name"]]
                st.markdown(f"[Rechecagem FIN16 · mesmo imóvel]({url})")
                st.caption(description)


def render_candidate_research(interests,scope,*,discovery,research,selected=(),fixed_selection=False):
    title = ("Amostras e fontes das candidatas selecionadas" if fixed_selection
             else "Novas candidatas da Alsácia · pesquisa logística")
    with st.expander(title,expanded=not fixed_selection):
        st.caption("Compare as cinco candidatas com as cidades atuais usando os mesmos destinos. "
                   "Consulta de pesquisa: não altera a seleção do roteiro, os custos nem as sugestões automáticas.")
        try:
            catalog=research_catalog(research)
            names={c["id"]:c["name"] for c in catalog["cities"]}
            from rec04_candidate_capabilities import candidate_capabilities
            caps=candidate_capabilities(research=research,include_base04b_research=True)
            options=[b for b in names if caps.get(b,{}).get("comparable")]
            if fixed_selection:
                picked = list(selected)
                if any(base not in options for base in picked):
                    raise ValueError("Seleção de pesquisa inválida")
            else:
                picked=st.session_state.get("base04b_research_bases")
                if picked is not None and (not isinstance(picked,list) or len(picked)>5 or any(not isinstance(x,str) or x not in options for x in picked) or len(set(picked))!=len(picked)):
                    st.session_state.pop("base04b_research_bases",None)
                picked=st.multiselect("Cidades da consulta logística (2–5)",options,
                    default=[b for b in selected if b in options][:4],
                    format_func=lambda b:names[b]+(" · candidata" if b in CANDIDATES else ""),
                    max_selections=5,placeholder="Selecione as cidades",key="base04b_research_bases")
            if len(picked)<2 or not set(picked)&set(CANDIDATES):
                st.info("Selecione duas a cinco cidades, incluindo ao menos uma candidata.")
                return
            if st.session_state.get("base04b_sample_date") not in DATES:
                st.session_state.pop("base04b_sample_date",None)
            day=st.selectbox("Data da amostra",DATES,format_func=DAY_LABELS.get,key="base04b_sample_date")
            projection=project_research_comparison(interests,scope,picked,discovery=discovery,research=research)
            total=len(projection["destinations"])
            st.caption(f"{total} destinos no mesmo escopo confirmado. Sem ordenação por desempenho.")
            st.markdown("**Referências selecionadas pelo modelo atual**")
            rows=[]
            for b in picked:
                data=projection["bases"][b]
                for key,label in (("minimum_reference","Mínimo publicado · estações nomeadas"),
                                  ("indicative_reference","Referência indicativa · escopo não reconciliado"),
                                  ("dated_or_option","Serviço datado / composição de ida"),
                                  ("integral_nonrail","Opção integral não ferroviária")):
                    band=data["references"][key]
                    if band["count"]:
                        rows.append(_band_row(names[b],label,band,total))
                st.caption(f'{names[b]} · {data["references"]["local"]["count"]} locais · '
                           f'{data["references"]["pending"]["count"]} sem referência · '
                           f'{data["references"]["disputed"]["count"]} inconclusivos/conflitantes')
            if rows:
                _render_bands(rows)
            else:
                st.info("Nenhuma referência selecionada para este recorte.")
            st.markdown("**Serviços diretos corroborados na data selecionada**")
            rows=[]
            for b in picked:
                for role,label in (("outbound","Ida"),("inbound","Volta")):
                    groups=projection["bases"][b]["by_date"][day]["direct"][role]
                    for relation,quality in (("shared_operator_feed","mesmo operador (B)"),("independent","independente (A)")):
                        d=groups[relation]
                        if relation=="independent" and not d["destinations"]:
                            continue
                        rows.append(_band_row(names[b],f"{label} · {quality}",{"count":d["destinations"],
                            "at_most_minutes":d["at_most_minutes"]},total))
            _render_bands(rows)
            st.caption("Serviços datados na mesma janela; A = fonte independente, B = publicações do mesmo operador. Cobertura desigual entre cidades. "
                       "Zero amostras não significa ausência de transporte ou frequência zero.")
            st.markdown("**Amostras preliminares das candidatas**")
            rows=[]
            for b in picked:
                if b not in CANDIDATES:
                    continue
                d=projection["bases"][b]["by_date"][day]
                for role,label in (("outbound","Ida"),("inbound","Volta")):
                    v=d["preliminary"][role]
                    modes=", ".join(f"{MODE_LABELS[k]}: {n}" for k,n in sorted(v["mode_counts"].items()))
                    rows.append(_band_row(names[b],label+(f" · {modes}" if modes else ""),{"count":v["sampled"],
                        "at_most_minutes":v["at_most_minutes"]},total))
            _render_bands(rows)
            st.caption("Amostras com hipóteses de conexão; não são mínimos publicados, frequência ou retorno confirmado. "
                       "Não entram no ranking existente.")
            st.markdown("**Bate-voltas e Paris**")
            st.caption("As quatro horas são o intervalo no terminal do destino; acesso à atração e tempo efetivamente livre não confirmados.")
            for b in picked:
                d=projection["bases"][b]
                if b not in CANDIDATES:
                    continue
                sample=d["by_date"][day]
                paris=d["paris"]["days"][day]
                a,z=(paris[k] for k in ("outbound_seconds","inbound_seconds"))
                f=lambda v:format_minutes((v+59)//60) if v is not None else "sem amostra"
                paris_label={"within_sampled_limit":"dentro do limite amostrado",
                    "sampled_over_limit":"acima do limite amostrado",
                    "insufficient_sample":"amostra insuficiente"}[paris["status"]]
                st.caption(f'{names[b]} · {sample["paired_four_hours"]} bate-voltas com ≥4h no destino '
                           f'({sample["paired_both_legs_at_most_minutes"]["90"]} até 90 min por trecho) · '
                           f'Paris {f(a)} / {f(z)} · {paris_label}; elegibilidade não certificada.')
            render_candidate_housing_references(catalog, picked, names)
            ids={r["id"]:r["name"] for r in projection["destinations"]}
            if not ids:
                st.info("Nenhum destino ativo no recorte.")
                return
            if st.session_state.get("base04b_detail_destination") not in ids:
                st.session_state.pop("base04b_detail_destination",None)
            detail=st.selectbox("Destino para consultar evidências",list(ids),format_func=ids.get,key="base04b_detail_destination")
            dest=canonical_destination_id(detail)
            for b in picked:
                cell=projection["bases"][b]["cells"][dest]
                st.markdown("**"+names[b]+"**")
                st.caption(cell["label"])
                selected_duration=cell.get("selected_duration")
                if selected_duration:
                    st.caption(f'Escopo da referência: {selected_duration.get("origin_station") or "origem não reconciliada"} → '
                               f'{selected_duration.get("destination_station") or "chegada não reconciliada"}; '
                               f'{selected_duration.get("service_date") or "sem data de serviço"}; acesso porta a porta não confirmado.')
                    if selected_duration.get("source_url"):
                        st.markdown(f'[Fonte selecionada]({selected_duration["source_url"]})')
                samples=cell.get("candidate_samples")
                if samples is not None:
                    a=samples["directions"]["outbound"]["days"][day]
                    z=samples["directions"]["inbound"]["days"][day]
                    st.caption(f"Pesquisa preliminar · janela padrão · ida {_minutes(a)} · volta {_minutes(z)}")
                    for role,label,o in (("outbound","Ida",a),("inbound","Volta",z)):
                        if o:
                            st.caption(f'{label}: {_clock_label(o["departure_seconds"])}–{_clock_label(o["arrival_seconds"])} · '
                                       f'{MODE_LABELS[sample_mode(o)]} · {o["transfers"]} trocas · '
                                       f'{o["origin_stop_id"]} → {o["destination_stop_id"]} · '
                                       f'[artefato {o["artifact_id"]}](https://github.com/clevertondecker/europe-trip/actions/artifacts/{o["artifact_id"]})')
                            if o["flags"]:
                                st.caption("; ".join(FLAG_LABELS.get(f,f) for f in o["flags"]))
                        for note in direction_notes(samples["directions"][role],day):
                            st.caption(f"{label} · {note}. Estado da pesquisa, não horário confirmado para a data selecionada.")
                elif b in CANDIDATES:
                    st.caption("Destino fora do recorte original BASE04A; permanece no denominador.")
        except (ValueError,KeyError,TypeError,ImportError,OSError):
            _LOG.exception("BASE04B research comparison unavailable")
            st.warning("Não foi possível consultar as novas candidatas. A comparação principal e o roteiro permanecem intactos.")
