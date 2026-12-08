"""Small presentation helpers shared by Resumo and Custos (UX136BC)."""
import streamlit as st
from formatting import eur
from ux44_finance_comparison_model import CATEGORIES, LABELS
from math import isfinite


def equivalent_amounts(summary,bases):
    if not summary or not summary.get("shared_categories") or set(summary.get("rows",{}))!=set(bases):
        return {}
    amounts={b:summary["rows"][b].get("shared_eur") for b in bases}
    return amounts if all(type(v) in (int,float) and isfinite(v) and v>=0 for v in amounts.values()) else {}


def scope_label(summary,bases):
    if not equivalent_amounts(summary,bases):
        return "Sem subtotal equivalente"
    if (summary.get("all_baskets_complete") and set(summary["shared_categories"])==set(CATEGORIES)
            and not summary.get("excluded_non_equivalent")):
        return "Cesta hipotética equivalente"
    return "Subtotal equivalente parcial"


def render_scope(summary,bases):
    if summary is None:
        st.caption("Prévia DATA47E indisponível. Não há conclusão sobre custos.")
        return
    included=summary["shared_categories"]
    omitted=[k for k in CATEGORIES if k not in included]
    st.caption("Incluídas: "+(", ".join(LABELS[k] for k in included) or "nenhuma")
               +" · Fora do subtotal: "+(", ".join(LABELS[k] for k in omitted) or "nenhuma")+".")
    if scope_label(summary,bases)!="Cesta hipotética equivalente":
        st.caption("Comparação parcial: despesas ausentes ou não equivalentes podem inverter a diferença. Não é custo completo.")
    if summary.get("excluded_non_equivalent"):
        st.caption("Moradia/contas não equivalentes: inclusões diferentes ou desconhecidas; valores individuais permanecem separados.")
    st.caption("Prévia DATA47E · "+summary["label"]+f' · {summary["dinners"]} jantares do casal. Não altera o orçamento oficial.')


def housing_range_text(sample):
    bounds=(sample or {}).get("stay_range_eur")
    if not bounds:
        return "Sem faixa pesquisada"
    low,high=bounds
    return eur(low,missing="Pendente") if low==high else eur(low,missing="Pendente")+" – "+eur(high,missing="Pendente")


def render_housing_value(summary,base,origins=None,*,samples=None):
    if summary is None and samples is None:
        st.caption("Faixa de moradia indisponível nesta prévia.")
        return
    sample=(samples if samples is not None else summary["housing_sensitivity"]).get(base,{})
    st.markdown("**"+housing_range_text(sample)+"**")
    st.caption(f'{sample.get("count",0)} anúncio(s) qualificado(s) · aluguel para o período')
    value=(summary or {}).get("rows",{}).get(base,{}).get("housing_eur")
    if value is not None:
        basis=(origins or {}).get(base)
        label="manual" if basis=="manual_hypothesis" else "anúncio selecionado" if basis=="planning_estimate" else "selecionada"
        st.caption("Hipótese DATA47E · "+label+": "+eur(value,missing="Pendente"))


def housing_track_html(bounds,scale):
    """Shared track; caller supplies the common positive display scale."""
    if bounds:
        low,high=bounds
        left=100*low/scale
        width=100*(high-low)/scale
        mark=(f'<span style="position:absolute;left:{left:.6f}%;width:{width:.6f}%;height:100%;background:#647f9c;border-radius:4px"></span>'
              if high>low else f'<span style="position:absolute;left:{left:.6f}%;height:100%;width:3px;background:#647f9c;transform:translateX(-50%)"></span>')
        track=f'<div aria-hidden="true" style="height:10px;position:relative;background:rgba(135,150,167,.18);border-radius:4px;margin:6px 2px">{mark}</div>'
    else:
        track='<div style="height:10px;margin:6px 2px;border-bottom:1px dashed rgba(135,150,167,.45)"></div>'
    return track


def housing_ranges_html(summary,names,bases):
    """Zero-based common scale, true endpoints; a single price is a point."""
    from formatting import html_safe as safe
    samples=summary["housing_sensitivity"]
    upper=max((samples[b]["stay_range_eur"][1] for b in bases if samples[b]["stay_range_eur"]),default=0)
    scale=max(upper,1)
    parts=[]
    for base in bases:
        sample=samples[base]
        bounds=sample["stay_range_eur"]
        name=safe(names[base])
        label=safe(housing_range_text(sample))
        count=sample["count"]
        heading=f'<div style="display:flex;flex-wrap:wrap;justify-content:space-between;gap:4px"><strong>{name}</strong><span>{label} · {count} anúncio(s)</span></div>'
        track=housing_track_html(bounds,scale)
        parts.append(f'<div data-base="{safe(base)}" style="margin:10px 0">'+heading+track+'</div>')
    axis=f'<div style="display:flex;justify-content:space-between;font-size:.75rem;opacity:.8"><span>€ 0</span><span>{safe(eur(upper,missing="Pendente"))}</span></div>' if any(samples[b]["stay_range_eur"] for b in bases) else ""
    return '<div class="ux136bc-housing-ranges">'+"".join(parts)+axis+"</div>"


def render_housing_ranges(samples,names,bases,nights):
    st.markdown("**Quanto a moradia pode mudar o custo**")
    st.markdown(housing_ranges_html({"housing_sensitivity":samples},names,bases),unsafe_allow_html=True)
    st.caption(f"{nights} noites · amostras de aluguel anunciado com pró-rata de 30 noites. "
               "Não representam o mercado nem disponibilidade em 2027; imóveis, condições, contas e taxas podem diferir. "
               "Não some a faixa ao subtotal.")
