"""Compact, read-only BASE04B research section in the existing comparison."""
import logging
import streamlit as st

from base04b_candidate_evidence_model import DATES, BANDS
from base04b_research_comparison_model import CANDIDATES, research_catalog, project_research_comparison
from destination_identity import canonical_destination_id
from rail_reference_projection_model import format_minutes

_LOG=logging.getLogger(__name__)
DAY_LABELS=dict(zip(DATES,("Sábado · 19/12/2026","Domingo · 20/12/2026","Terça · 22/12/2026")))


def _minutes(sample):
    return format_minutes((sample["duration_seconds"]+59)//60) if sample else "Sem amostra"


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


def render_candidate_research(interests,scope,*,discovery,research,selected=()):
    with st.expander("Novas candidatas da Alsácia · pesquisa logística",expanded=True):
        st.caption("Compare as cinco candidatas com as cidades atuais usando os mesmos destinos. "
                   "Consulta de pesquisa: não altera a seleção do roteiro, os custos nem as sugestões automáticas.")
        try:
            catalog=research_catalog(research)
            names={c["id"]:c["name"] for c in catalog["cities"]}
            from rec04_candidate_capabilities import candidate_capabilities
            caps=candidate_capabilities(research=research,include_base04b_research=True)
            options=[b for b in names if caps.get(b,{}).get("comparable")]
            picked=st.session_state.get("base04b_research_bases")
            if picked is not None and (not isinstance(picked,list) or len(picked)>5 or any(x not in names for x in picked)):
                st.session_state.pop("base04b_research_bases",None)
            picked=st.multiselect("Cidades da consulta logística (2–5)",options,
                default=[b for b in selected if b in names][:4],
                format_func=lambda b:names[b]+(" · candidata" if b in CANDIDATES else ""),
                max_selections=5,placeholder="Selecione as cidades",key="base04b_research_bases")
            if len(picked)<2 or not set(picked)&set(CANDIDATES):
                st.info("Selecione duas a cinco cidades, incluindo ao menos uma candidata.")
                return
            day=st.selectbox("Data da amostra",DATES,format_func=DAY_LABELS.get,key="base04b_sample_date")
            projection=project_research_comparison(interests,scope,picked,discovery=discovery,research=research)
            total=len(projection["destinations"])
            st.caption(f"{total} destinos no mesmo escopo confirmado. Sem ordenação por desempenho.")
            st.markdown("**Referências selecionadas pelo modelo atual**")
            rows=[]
            for b in picked:
                data=projection["bases"][b]
                for key,label in (("minimum_reference","Mínimo de ida"),
                                  ("dated_or_option","Serviço datado / opção de ida"),
                                  ("integral_nonrail","Opção integral não ferroviária")):
                    band=data["references"][key]
                    if band["count"]:
                        rows.append(_band_row(names[b],label,band,total))
                st.caption(f'{names[b]} · {data["references"]["local"]["count"]} locais · '
                           f'{data["references"]["pending"]["count"]} sem referência qualificada')
            if rows:
                _render_bands(rows)
            else:
                st.info("Nenhuma referência selecionada para este recorte.")
            st.markdown("**Serviços diretos corroborados na data selecionada**")
            rows=[]
            for b in picked:
                for role,label in (("outbound","Ida"),("inbound","Volta")):
                    d=projection["bases"][b]["by_date"][day]["direct"][role]
                    rows.append(_band_row(names[b],label,{"count":d["destinations"],
                        "at_most_minutes":d["at_most_minutes"]},total))
            _render_bands(rows)
            st.caption("Somente serviços datados de mesma qualidade e janela; a cobertura de pesquisa difere entre cidades. "
                       "Zero amostras não significa ausência de transporte ou frequência zero.")
            st.markdown("**Amostras preliminares das candidatas**")
            rows=[]
            for b in picked:
                if b not in CANDIDATES:
                    continue
                d=projection["bases"][b]["by_date"][day]
                for role,label in (("outbound","Ida"),("inbound","Volta")):
                    v=d["preliminary"][role]
                    rows.append(_band_row(names[b],label,{"count":v["sampled"],
                        "at_most_minutes":v["at_most_minutes"]},total))
            _render_bands(rows)
            st.caption("Amostras com hipóteses de conexão; não são mínimos publicados, frequência ou retorno confirmado. "
                       "Não entram no ranking existente.")
            st.markdown("**Bate-voltas e Paris**")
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
            ids={r["id"]:r["name"] for r in projection["destinations"]}
            detail=st.selectbox("Destino para consultar evidências",list(ids),format_func=ids.get,key="base04b_detail_destination")
            dest=canonical_destination_id(detail)
            for b in picked:
                cell=projection["bases"][b]["cells"][dest]
                st.markdown("**"+names[b]+"**")
                st.caption(cell["label"])
                selected_duration=cell.get("selected_duration")
                if selected_duration and selected_duration.get("source_url"):
                    st.markdown(f'[Fonte selecionada]({selected_duration["source_url"]})')
                samples=cell.get("candidate_samples")
                if samples is not None:
                    a=samples["directions"]["outbound"]["days"][day]
                    z=samples["directions"]["inbound"]["days"][day]
                    st.caption(f"Pesquisa preliminar · ida {_minutes(a)} · volta {_minutes(z)}")
                    for label,o in (("Ida",a),("Volta",z)):
                        if o:
                            st.caption(f'{label}: {o["origin_stop_id"]} → {o["destination_stop_id"]} · '
                                       f'{o["transfers"]} trocas · [artefato {o["artifact_id"]}]'
                                       f'(https://github.com/clevertondecker/europe-trip/actions/artifacts/{o["artifact_id"]})')
                elif b in CANDIDATES:
                    st.caption("Destino fora do recorte original BASE04A; permanece no denominador.")
        except (ValueError,KeyError,TypeError,ImportError,OSError):
            _LOG.exception("BASE04B research comparison unavailable")
            st.warning("Não foi possível consultar as novas candidatas. A comparação principal e o roteiro permanecem intactos.")
