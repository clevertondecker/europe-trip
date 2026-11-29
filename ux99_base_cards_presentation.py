"""Escaped, read-only UI fragments for REC03A's city cards."""
from __future__ import annotations

from formatting import html_safe as _safe
from collections.abc import Mapping


def scope_chips(destination_ids: list[str], names: Mapping[str, str]) -> str:
    chips = "".join(
        f'<span class="ux99-destination-chip">{_safe(names.get(k, k))}</span>'
        for k in destination_ids
    )
    return ('<div class="ux99-scope-strip" role="group" aria-label="Destinos confirmados para pesquisa">'
            '<div class="ux99-scope-label"><strong>Seus destinos</strong>'
            '<span>Escopo confirmado para pesquisa, não para o roteiro</span></div>'
            f'<div class="ux99-destination-chips">{chips}</div></div>')


def insight_panels(insights: Mapping) -> str:
    """Static HTML; native Streamlit owns every selection and action."""
    def panel(kind: str, heading: str, items: list[dict]) -> str:
        lines = "".join(f'<li>{_safe(item["text"])}</li>' for item in items[:2])
        return (f'<section class="ux99-insight ux99-insight--{kind}">'
                f'<h4>{_safe(heading)}</h4><ul>{lines}</ul></section>')
    return ('<div class="ux99-insights" aria-label="Vantagens e pontos de atenção documentais">'
            + (panel("pros", "Vantagens comparativas", insights["advantages"])
               if insights["advantages"] else "")
            + (panel("neutral", "O que já foi pesquisado", insights.get("documented", []))
               if insights.get("documented") else "")
            + (panel("neutral", "Evidências ainda insuficientes", insights.get("neutral", []))
               if insights.get("neutral") else "")
            + panel("cons", "Pontos de atenção", insights["cautions"])
            + '</div>')


def logistics_distribution(facts: Mapping) -> str:
    """Accessible compact horizontal counts; every bar uses the same scope.

    Numeric labels and category text remain available even without CSS/color.
    Only empty local/other/unknown buckets are omitted; four rail bands always
    appear to keep the distribution readable across neighboring cards.
    """
    total = facts["scope_count"]
    rows = []
    for band in facts["bands"]:
        count = band["count"]
        key = band["key"]
        if not count and key in ("local", "nonrail", "inconclusive", "unknown", "disputed", "partial"):
            continue
        width = 100 * count / total if total else 0
        color = "#7893a3" if key in ("inconclusive", "unknown", "disputed", "partial") else "#32887e"
        rows.append(
            '<div style="display:grid;grid-template-columns:minmax(0,1.4fr) '
            'minmax(0,1fr) 2ch;gap:.5rem;align-items:center;margin:.28rem 0;'
            'font-size:.86rem;line-height:1.25">'
            f'<span>{_safe(band["label"])}</span>'
            '<span aria-hidden="true" style="height:.45rem;border-radius:1rem;'
            'background:rgba(120,140,150,.20);overflow:hidden">'
            f'<span style="display:block;height:100%;width:{width:.4f}%;'
            f'background:{color};border-radius:1rem"></span></span>'
            f'<strong style="text-align:right">{count}</strong></div>'
        )
    return ('<div role="group" aria-label="Distribuição dos destinos por tempo de ida" '
            'style="margin:.35rem 0 .55rem">'
            + "".join(rows) + '</div>')
