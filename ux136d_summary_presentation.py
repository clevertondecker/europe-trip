"""UX136E visual refinement of UX136D; existing projection contracts are preserved."""
from formatting import html_safe as safe, eur
from comparison_cost_presentation import equivalent_amounts, scope_label, housing_range_text, housing_track_html
from practical_trip_comparison_ui import distribution, DISTRIBUTION, mandatory_pending, overnight_candidates, ROLE, SEMANTICS, proximity_counts, proximity_html
from rail_reference_projection_model import format_minutes
from ux44_finance_comparison_model import CATEGORIES, LABELS

STYLE="""<style>
.ux136d-summary,.ux136d-tradeoffs,.ux136d-pending{color:inherit;font-size:.9rem;line-height:1.38;overflow-wrap:anywhere}
/* The legacy global stylesheet forces light surfaces. On the summary only,
   let the actual Streamlit theme supply the background and foreground. */
[data-testid="stAppViewContainer"]:has(.ux136d-summary){background:transparent!important}
[data-testid="stAppViewContainer"]:has(.ux136d-summary) [data-testid="stSidebar"]{background:transparent!important;border-color:color-mix(in srgb,currentColor 18%,transparent)!important}
[data-testid="stAppViewContainer"]:has(.ux136d-summary) [data-testid="stSidebar"] .sidebar-brand strong,
[data-testid="stAppViewContainer"]:has(.ux136d-summary) [data-testid="stSidebar"] .sidebar-brand span{color:inherit}
[data-testid="stAppViewContainer"]:has(.ux136d-summary) [data-testid="stMain"] [data-testid="stExpander"]{background:transparent;border-color:color-mix(in srgb,currentColor 22%,transparent)}
[data-testid="stAppViewContainer"]:has(.ux136d-summary) [data-testid="stMain"] [data-baseweb="select"]{color:inherit!important}
[data-testid="stAppViewContainer"]:has(.ux136d-summary) [data-testid="stMain"] h4{color:inherit!important}
.st-key-ux136e_actions button[kind="primary"]{background:#163a4d;color:#fff;border-color:#163a4d}
.st-key-ux136e_actions button[kind="primary"]:hover{background:#23536a;color:#fff;border-color:#23536a}
.ux136d-summary,.ux136d-tradeoffs{container-type:inline-size}
.ux136d-summary .ux136d-grid,.ux136d-tradeoffs .ux136e-secondary{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.ux136d-summary .ux136d-city,.ux136d-tradeoffs .ux136e-panel,.ux136d-pending{border:1px solid rgba(128,140,151,.38);border-radius:12px;padding:14px;min-width:0;background:rgba(128,140,151,.035)}
.ux136d-summary .ux136d-city{display:flex;flex-direction:column;gap:6px;container-type:inline-size}
.ux136d-summary .ux136d-name{font-weight:750;font-size:1.22rem;line-height:1.25;margin-bottom:2px}
.ux136d-summary .ux136d-near{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.ux136d-summary .ux136d-number{font-size:2rem;line-height:1.08;font-weight:750;font-variant-numeric:tabular-nums}
.ux136d-summary .ux136d-muted,.ux136d-tradeoffs .ux136e-muted,.ux136d-tradeoffs small,.ux136d-pending small{font-size:.84rem;line-height:1.38}
.ux136d-summary .ux136d-kpis,.ux136d-summary .ux136e-cost-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;border-top:1px solid rgba(128,140,151,.25);padding-top:8px;margin-top:2px}
.ux136d-summary .ux136d-kpis strong{display:block;font-size:1.2rem;font-variant-numeric:tabular-nums}
.ux136d-summary .ux136d-money{font-size:1.06rem;font-weight:700;font-variant-numeric:tabular-nums;line-height:1.3}
.ux136d-summary .ux136d-work{border-top:1px solid rgba(128,140,151,.25);padding-top:7px;margin-top:auto;font-size:.84rem}
.ux136d-summary .ux136d-work strong,.ux136d-summary .ux136d-work .ux136d-muted{display:inline}
.ux136d-summary .ux136d-legend{display:flex;flex-wrap:wrap;gap:4px 14px;margin:8px 0 3px;font-size:.82rem}
.ux136d-summary .ux136d-common{margin:4px 0;font-size:.84rem;line-height:1.42}
.ux136d-tradeoffs{display:grid;gap:8px}
.ux136d-tradeoffs .ux136e-panel{padding:10px 12px}
.ux136d-tradeoffs .ux136e-rail{padding:10px 12px}
.ux136d-tradeoffs .ux136e-panel-title{display:block;font-size:.94rem;font-weight:700;margin-bottom:3px}
.ux136d-tradeoffs .ux136e-rail{border-left:4px solid #328b80}
.ux136d-tradeoffs .ux136e-claims{display:grid;gap:5px;margin:4px 0}
.ux136d-tradeoffs .ux136e-claims.ux136e-split{grid-template-columns:repeat(2,minmax(0,1fr))}
.ux136d-tradeoffs .ux136e-neutral{border-top:1px solid rgba(128,140,151,.25);padding-top:9px}
.ux136d-tradeoffs .ux136e-pair-facts{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin:6px 0}
.ux136d-tradeoffs .ux136e-pair-facts strong{display:block}
.ux136d-tradeoffs .ux136d-evidence{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;border-top:1px solid rgba(128,140,151,.25);padding:5px 0 1px}
.ux136d-tradeoffs .ux136d-evidence:has(> :only-child){grid-template-columns:minmax(0,1fr)}
.ux136d-tradeoffs .ux136e-delta{display:block;font-size:1.18rem;line-height:1.2;font-weight:750;font-variant-numeric:tabular-nums;margin-bottom:2px}
.ux136d-tradeoffs .ux136e-favored{display:inline;font-size:.84rem;font-weight:650}
.ux136d-tradeoffs .ux136d-evidence .ux136e-delta{display:inline;margin-right:6px}
.ux136d-tradeoffs .ux136d-evidence small{display:inline}
.ux136d-tradeoffs .ux136e-evidence-meta{line-height:1.35;margin-top:2px}
.ux136d-tradeoffs .ux136e-qualifier{font-size:.84rem;margin-top:3px}
.ux136d-tradeoffs .ux136e-work-row{display:flex;gap:12px;flex-wrap:wrap;padding:2px 2px;align-items:baseline}
.ux136d-pending{padding:4px 12px}
.ux136d-pending .ux136d-line{display:grid;grid-template-columns:minmax(100px,.9fr) minmax(0,4fr);gap:12px;padding:8px 0;border-bottom:1px solid rgba(128,140,151,.25)}
.ux136d-pending .ux136d-line:last-child{border-bottom:0}
@container (max-width:680px){.ux136d-summary .ux136d-grid,.ux136d-tradeoffs .ux136e-secondary{grid-template-columns:minmax(0,1fr)}}
@container (max-width:400px){.ux136d-tradeoffs .ux136d-evidence,.ux136d-tradeoffs .ux136e-claims.ux136e-split,.ux136d-tradeoffs .ux136e-pair-facts{grid-template-columns:minmax(0,1fr)}}
@media(max-width:760px){.ux136d-summary .ux136d-grid,.ux136d-tradeoffs .ux136e-secondary,.ux136d-tradeoffs .ux136d-evidence,.ux136d-tradeoffs .ux136e-claims.ux136e-split,.ux136d-tradeoffs .ux136e-pair-facts,.ux136d-pending .ux136d-line{grid-template-columns:minmax(0,1fr);gap:6px}}
@container (max-width:340px){.ux136d-summary .ux136e-cost-grid{grid-template-columns:minmax(0,1fr);gap:6px}}
@media(max-width:390px){.ux136d-summary .ux136e-cost-grid{grid-template-columns:minmax(0,1fr)}}
/* Native planning actions: keep widget identity and avoid global overrides. */
.st-key-ux136e_actions [data-testid="stVerticalBlock"]{gap:.45rem}
.st-key-ux136e_actions [data-testid="stHorizontalBlock"]{gap:.75rem}
.st-key-ux136e_actions [data-testid="stCaptionContainer"]{line-height:1.35}
.st-key-ux136e_actions [data-testid="stButton"] button{white-space:normal;text-align:center}
.st-key-ux136e_actions [data-testid="stColumn"]{min-width:0}
/* UX138A: equal-width, wrapping city cards, without orphan columns. */
.ux136d-summary .ux136d-grid{display:flex;flex-wrap:wrap;gap:12px}
.ux136d-summary .ux136d-city{flex:1 1 calc(50% - 12px);min-width:min(100%,340px);padding:16px;gap:9px}
.ux136d-summary .ux136d-city .ux136d-muted{overflow-wrap:break-word}
.ux136d-summary .ux136d-city .ux136d-money{overflow-wrap:normal;word-break:normal}
.ux136d-summary .ux136d-cost-grid,.ux136d-summary .ux136e-cost-grid{gap:14px}
.ux136d-summary .ux138a-method{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin-top:12px;border-top:1px solid rgba(128,140,151,.25);padding-top:10px}
.ux138a-method>div{min-width:0}
.ux138a-method strong{font-size:.9rem}
.ux136d-summary .ux138a-method .ux136d-common{font-size:.86rem;line-height:1.5;margin:4px 0 0;overflow-wrap:break-word}
.ux136d-tradeoffs{gap:12px}
.ux136d-tradeoffs .ux136e-panel{padding:14px 16px}
.ux136d-tradeoffs .ux136e-secondary{align-items:stretch;gap:12px}
.ux136d-tradeoffs .ux136e-delta{line-height:1.35;overflow-wrap:normal}
.ux136d-tradeoffs .ux138a-pair-caution{border-left:2px solid currentColor;padding-left:9px;margin-top:8px;line-height:1.5}
.ux138a-pair-amounts{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin:10px 0}
.ux138a-pair-amounts strong{display:block;font-variant-numeric:tabular-nums;overflow-wrap:normal}
.ux138a-scope-list{margin:8px 0 0;font-size:.86rem;line-height:1.45}
.ux138a-scope-list>div{padding:6px 0;border-top:1px solid rgba(128,140,151,.25)}
.ux138a-scope-list dt{font-weight:650}
.ux138a-scope-list dd{margin:3px 0 0}
.ux136d-tradeoffs .ux136e-qualifier{line-height:1.5;margin-top:8px}
.ux136d-tradeoffs .ux136e-work-row{border:1px solid rgba(128,140,151,.38);border-radius:12px;padding:10px 16px}
.ux136d-pending{padding:4px 16px}
.ux136d-pending .ux136d-line{grid-template-columns:minmax(125px,1fr) minmax(0,4fr);gap:14px;padding:12px 0;align-items:start}
.ux138a-pending-content{line-height:1.5}
.ux138a-pending-list{margin:4px 0;padding-left:1.15rem}
.ux138a-pending-list li+li{margin-top:6px}
.ux138a-pending-list li>span{display:block}
/* Keep three comparable cities in one row when there is genuinely room.
   Two and four cities retain the two-column layout; five wrap 3+2. */
@container (min-width:900px){
 .ux136d-summary .ux136d-grid:has(> :nth-child(3):last-child) .ux136d-city,
 .ux136d-summary .ux136d-grid:has(> :nth-child(5):last-child) .ux136d-city{flex-basis:calc(33.333% - 12px);min-width:0}
}
.ux136d-summary .ux138a-essential-limits{font-size:.85rem;line-height:1.45;margin:8px 0}
.ux138a-method-disclosure{border:1px solid rgba(128,140,151,.35);border-radius:9px;padding:9px 12px;margin-top:6px}
.ux138a-method-disclosure>summary{cursor:pointer;font-weight:650;font-size:.9rem;line-height:1.4}
.ux138a-method-disclosure>summary:focus-visible{outline:2px solid currentColor;outline-offset:4px;border-radius:2px}
.ux136d-summary .ux138a-method{margin-top:8px}
.ux136d-summary .ux136d-city .ux136d-money{font-size:clamp(.98rem,1.8cqi,1.12rem)}
.ux136d-tradeoffs .ux136e-secondary{align-items:start}
.ux136d-tradeoffs .ux136e-panel-title{margin-bottom:7px}
.ux136d-tradeoffs .ux138a-pair-caution{border-left:0;padding-left:0}
.ux138a-pair-amounts>div{padding:6px 0;border-top:1px solid rgba(128,140,151,.25)}
.ux138a-pair-amounts span{font-size:.83rem}
@container (max-width:370px){.ux136d-summary .ux136e-cost-grid{grid-template-columns:minmax(0,1fr);gap:8px}}

@container (max-width:680px){.ux136d-summary .ux136d-city{flex-basis:100%;min-width:0}.ux136d-summary .ux138a-method{grid-template-columns:minmax(0,1fr);gap:8px}}
@media(max-width:760px){.ux136d-summary .ux136d-city{padding:10px 12px;gap:5px;flex-basis:100%;min-width:0}.ux136d-summary .ux136d-kpis,.ux136d-summary .ux136e-cost-grid{gap:7px;padding-top:6px;margin-top:0}.ux136d-summary .ux136d-work{padding-top:5px}.ux136d-summary .ux136d-number{font-size:1.8rem}.ux136d-summary .ux136d-name{font-size:1.16rem}.ux136d-tradeoffs .ux136e-panel{padding:10px 12px}.ux136d-pending .ux136d-line{padding:8px 0}.ux136d-tradeoffs .ux136e-panel{padding:12px}.ux136d-pending .ux136d-line{grid-template-columns:minmax(0,1fr);gap:4px}.ux136d-summary .ux138a-method{grid-template-columns:minmax(0,1fr)}}
/* UX139A: card-width responsive distribution; labels remain readable in both themes. */
.ux136d-summary .ux139a-distribution{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px 10px}
.ux136d-summary .ux139a-indicator{display:flex;flex-direction:column;gap:3px;min-width:0}
.ux136d-summary .ux139a-indicator-value{display:flex;align-items:center;gap:6px;font-size:1.14rem;line-height:1.2;font-variant-numeric:tabular-nums}
.ux136d-summary .ux139a-indicator-value strong{font-weight:750}
.ux136d-summary .ux139a-indicator[data-zero="true"] .ux139a-indicator-value strong{font-weight:400;font-size:1rem}
.ux136d-summary .ux139a-swatch{width:9px;height:9px;flex:0 0 9px;border-radius:2px;outline:1px solid color-mix(in srgb,currentColor 25%,transparent)}
.ux136d-summary .ux139a-indicator-label{font-size:.79rem;line-height:1.35;overflow-wrap:break-word}
@container (max-width:420px){.ux136d-summary .ux139a-distribution{grid-template-columns:repeat(2,minmax(0,1fr))}}
/* UX152: more compact decision cards; detailed proximity remains on demand. */
.ux136d-summary .ux152-city-proximity{margin-top:2px;border-top:1px solid color-mix(in srgb,currentColor 20%,transparent);padding-top:6px;font-size:.84rem}
.ux136d-summary .ux152-city-proximity>summary{cursor:pointer;font-weight:650;line-height:1.4}
.ux136d-summary .ux152-city-proximity>summary:focus-visible{outline:2px solid currentColor;outline-offset:3px;border-radius:2px}
.ux136d-summary .ux136d-name{border-bottom:2px solid color-mix(in srgb,currentColor 22%,transparent);padding-bottom:6px}
.ux136d-summary .ux136e-cost-grid{background:color-mix(in srgb,currentColor 4%,transparent);border:1px solid color-mix(in srgb,currentColor 14%,transparent);border-radius:8px;padding:10px;margin-top:2px}
.ux136d-summary .ux136d-city .ux136d-work{margin-top:0}
/* UX152: primary criterion-first comparison, with local keyboard-accessible scroll. */
.ux136d-summary .ux152-matrix-region{overflow-x:auto;max-width:100%;border:1px solid color-mix(in srgb,currentColor 20%,transparent);border-radius:10px;margin-top:8px;overscroll-behavior-inline:contain}
.ux136d-summary .ux152-matrix-region:focus-visible,.ux136d-summary .ux152-city-details>summary:focus-visible{outline:2px solid currentColor;outline-offset:3px}
.ux136d-summary .ux152-matrix{border-collapse:separate;border-spacing:0;width:100%;min-width:calc(140px + var(--ux152-cities) * 130px);table-layout:fixed;font-size:.86rem;font-variant-numeric:tabular-nums}
.ux136d-summary .ux152-matrix th,.ux136d-summary .ux152-matrix td{padding:9px 10px;text-align:left;vertical-align:top;border-bottom:1px solid color-mix(in srgb,currentColor 14%,transparent);overflow-wrap:anywhere}
.ux136d-summary .ux152-matrix thead th{background:color-mix(in srgb,currentColor 9%,transparent);font-weight:750}
.ux136d-summary .ux152-matrix th:first-child{width:140px}
.ux136d-summary .ux152-matrix tbody th{font-weight:600}
/* Keep the criterion readable while moving across the selected cities.
   Use an opaque surface so scrolling values never bleed through. */
.ux136d-summary .ux152-matrix thead th:first-child,.ux136d-summary .ux152-matrix tr[data-criterion]>th{position:sticky;left:0;z-index:1;background:var(--background-color,#f8f6f1);box-shadow:1px 0 0 color-mix(in srgb,currentColor 25%,transparent)}
@media(prefers-color-scheme:dark){.ux136d-summary .ux152-matrix thead th:first-child,.ux136d-summary .ux152-matrix tr[data-criterion]>th{background:var(--background-color,#101820)}}
.ux136d-summary .ux152-matrix th small{font-weight:400}
.ux136d-summary .ux152-matrix td strong{font-weight:650}
.ux136d-summary .ux152-matrix .ux152-group th{background:color-mix(in srgb,currentColor 6%,transparent);font-weight:750;padding:7px 10px}
.ux136d-summary .ux152-matrix .ux152-best{box-shadow:inset 0 0 0 1px #328b80;background:rgba(50,139,128,.13)}
.ux136d-summary .ux152-matrix small{display:block;font-size:.78rem;line-height:1.4;margin-top:3px}
.ux136d-summary .ux152-city-details{border:1px solid color-mix(in srgb,currentColor 20%,transparent);border-radius:9px;padding:9px 12px;margin:8px 0}
.ux136d-summary .ux152-city-details>summary{cursor:pointer;font-weight:650}
.ux136d-summary .ux152-city-details[open]>.ux136d-grid{margin-top:10px}
.ux136d-summary .ux152-scroll-hint{font-size:.8rem;margin:4px 0}
@media(max-width:760px){.ux136d-summary .ux152-matrix th,.ux136d-summary .ux152-matrix td{padding:8px;font-size:.83rem}.ux136d-summary .ux152-matrix th:first-child{width:120px}.ux136d-summary .ux152-matrix{min-width:calc(120px + var(--ux152-cities) * 130px)}}
</style>"""


def _field(key,value,tag="span",css=""):
    return f'<{tag} data-field="{key}" class="{css}">{safe(value)}</{tag}>'


def logistics_facts(row):
    if row is None:
        return None
    counts=distribution(row)
    return {**counts,"n":row["coverage"]["nonlocal"],"proximity":proximity_counts(row),
            "scope_ids":frozenset(c["destination_id"] for c in row["destinations"]),
            "ret":sum(c["state"]!="local" and c["inbound"]["state"]=="classified" for c in row["destinations"]),
            "overnight":len(overnight_candidates(row)),
            "ida":sum(c["mandatory"] and c["state"]!="local" and c["outbound"]["state"]!="classified" for c in row["destinations"]),
            "return_pending":len(mandatory_pending(row))}


def work_status(work,available=True):
    from ux113_comparison_panorama_ui import coworking_night_status
    return coworking_night_status(work) if available or work else "Informação indisponível"


def financial_label(preview,bases):
    if preview is None:
        return "Estimativas indisponíveis"
    label=scope_label(preview,bases)
    if label!="Subtotal equivalente parcial":
        return label
    return ("Despesas comparáveis, incluindo moradia" if "housing" in preview["shared_categories"]
            else "Despesas comparáveis, sem moradia")


def _scope_text(preview,bases):
    if preview is None:
        return "Estimativas indisponíveis. Não há conclusão sobre custos."
    included=preview["shared_categories"]
    omitted=[k for k in CATEGORIES if k not in included]
    text="Inclui: "+(", ".join(LABELS[k] for k in included) or "nenhuma rubrica")+" · Fora: "+(", ".join(LABELS[k] for k in omitted) or "nenhuma")+"."
    if scope_label(preview,bases)!="Cesta hipotética equivalente":
        text+=" Comparação parcial; omissões podem inverter a diferença."
    if preview.get("excluded_non_equivalent"):
        text+=" Moradia/contas com inclusões diferentes ou desconhecidas não são equivalentes."
    return text+f' {preview["label"]} · {preview["dinners"]} jantares do casal. Não altera o orçamento oficial.'


def _logistics_html(f):
    if f is None:
        return _field("logistics_state","Indicadores logísticos indisponíveis","div","ux136d-muted")
    n=f["n"]
    if n:
        title=_field("near_pct",f'{round(100*f["near"]/n)}%',"strong","ux136d-number")
        subtitle=_field("near",f'{f["near"]}/{n}',"strong")+" destinos não locais a até 1h30 de ida"
    else:
        title=_field("near_pct","Não se aplica","strong","ux136d-money")
        subtitle=_field("near","Somente destinos locais" if f["local"] else "Sem destinos no escopo")
    parts=[f'<div class="ux136d-near">{title}<span>{subtitle}</span></div>']
    counts=" · ".join(f"{name}: {f[key]}" for key,name,_ in DISTRIBUTION if key!="local")
    if n:
        bars="".join(f'<span data-segment="{key}" title="{safe(name)}: {f[key]}" style="flex:{f[key]};background:{color};min-width:0"></span>'
                     for key,name,color in DISTRIBUTION if key!="local" and f[key])
        parts.append(f'<div role="img" aria-label="{safe(counts)}" style="height:9px;display:flex;overflow:hidden;border-radius:4px">{bars}</div>')
    indicators = []
    for key,name,color in DISTRIBUTION:
        if key == "local":
            continue
        value = f[key]
        indicators.append(f'<div class="ux139a-indicator" data-category="{key}" data-zero="{str(value == 0).lower()}">'
            f'<div class="ux139a-indicator-value"><span class="ux139a-swatch" aria-hidden="true" style="background:{color}"></span>'
            +_field("distribution_"+key,value,"strong")+'</div>'
            +f'<span class="ux139a-indicator-label">{safe(name)}</span></div>')
    parts.append('<div class="ux139a-distribution" aria-label="Distribuição dos destinos não locais por ida">'
                 +''.join(indicators)+'</div>')
    ret=f'{f["ret"]}/{n}' if n else "Não se aplica"
    parts.append('<div class="ux136d-kpis"><div>'+_field("overnight",f["overnight"],"strong")+
        '<span class="ux136d-muted">Destinos a considerar pernoite</span></div><div>'+_field("returns",ret,"strong")+
        '<span class="ux136d-muted">Retornos classificáveis</span></div></div>')
    parts.append('<div class="ux136d-muted">'+_field("local",f'{f["local"]} locais')+" · "+
                 _field("mandatory",f'Imperdíveis pendentes: ida {f["ida"]} · retorno {f["return_pending"]}')+'</div>')
    return "".join(parts)


def criterion_matrix_html(bases,names,facts,preview,samples,origins,work,*,work_available=True):
    """Read-only criterion-first view of the very same summary inputs.

    No ranking on coverage, observed housing ranges or incomparable costs.
    Only an entirely equivalent hypothetical basket permits a price highlight.
    """
    amounts=equivalent_amounts(preview,bases)
    complete=scope_label(preview,bases)=="Cesta hipotética equivalente"
    best=min(amounts.values()) if complete and len(amounts)==len(bases) and amounts else None
    # Equal rounded display values are neutral unless the underlying values tie.
    if best is not None:
        display=eur(best,missing="Pendente")
        if any(v!=best and eur(v,missing="Pendente")==display for v in amounts.values()):
            best=None
    ranges=samples if samples is not None else (preview or {}).get("housing_sensitivity")
    def cell(base,value,note="",highlight=False):
        return (f'<td data-city="{safe(base)}"'+(' class="ux152-best"' if highlight else '')+
                '><strong>'+safe(value)+'</strong>'+
                ('<small>'+safe(note)+'</small>' if note else '')+'</td>')
    def row(key,label,cells,note=""):
        return ('<tr data-criterion="'+key+'"><th scope="row">'+safe(label)+
                ('<small>'+safe(note)+'</small>' if note else '')+'</th>'+''.join(cells)+'</tr>')
    def group(label):
        return f'<tr class="ux152-group"><th scope="rowgroup" colspan="{len(bases)+1}">{safe(label)}</th></tr>'
    def log_row(key,label,format_value,note=""):
        return row(key,label,[cell(b,*format_value(facts[b])) if facts.get(b) is not None
                              else cell(b,"Indisponível") for b in bases],note)
    def near(f):
        return (f'{f["near"]}/{f["n"]}' if f["n"] else "Não se aplica",
                f'{f["local"]} locais · {f["unknown"]} sem referência · {f["divergent"]} divergentes')
    def housing(b):
        sample=(ranges or {}).get(b)
        note=(f'{sample["count"]} anúncio(s)' if sample is not None else "Sem pesquisa disponível")
        return cell(b,housing_range_text(sample) if sample is not None else "Faixa indisponível",note)
    def subtotal(b):
        v=amounts.get(b)
        preferred=best is not None and v==best
        note=("Menor cesta hipotética · empate" if preferred and sum(x==best for x in amounts.values())>1
              else "Menor cesta hipotética" if preferred else "")
        return cell(b,eur(v,missing="Pendente"),note,preferred)
    def pending(f):
        return (f'Ida {f["ida"]} · retorno {f["return_pending"]}',)
    subtotal_note=("Cesta hipotética; não preço garantido" if complete
                   else "Parcial; não é custo total" if amounts else "Sem valores equivalentes disponíveis")
    finance=(group("Financeiro · mesmo período")+
             row("housing","Moradia pesquisada",[housing(b) for b in bases],"Amostras, não cotação")+
             row("subtotal",financial_label(preview,bases),[subtotal(b) for b in bases],subtotal_note))
    logistics=(group("Logística · referências documentais")+
               log_row("near","Até 1h30 de ida",near,"Destinos não locais")+
               log_row("returns","Retornos classificáveis",lambda f:(f'{f["ret"]}/{f["n"]}' if f["n"] else "Não se aplica",),"Não confirma bate-volta")+
               log_row("overnight","Considerar pernoite",lambda f:(str(f["overnight"]),),"Candidatos, não noites programadas")+
               log_row("mandatory","Imperdíveis pendentes",pending,"Sem referência por sentido"))
    routine=group("Rotina")+row("coworking","Trabalho remoto",[cell(b,work_status(work.get(b),work_available),(work.get(b) or {}).get("name","")) for b in bases])
    header='<thead><tr><th scope="col">Indicador</th>'+''.join('<th scope="col" data-city="'+safe(b)+'">'+safe(names[b])+'</th>' for b in bases)+'</tr></thead>'
    return ('<div class="ux152-scroll-hint">Compare por indicador. Deslize nas telas estreitas; os critérios ficam visíveis.</div>'
            '<div class="ux152-matrix-region" role="region" aria-label="Comparação por indicador" tabindex="0">'
            f'<table class="ux152-matrix" aria-label="Comparação das cidades por indicador" style="--ux152-cities:{len(bases)}">'+header+
            '<tbody>'+finance+'</tbody><tbody>'+logistics+'</tbody><tbody>'+routine+'</tbody></table></div>')


def summary_cards_html(bases,names,facts,preview,samples,origins,work,*,work_available=True):
    """One responsive panel; every visible value belongs to an explicit city."""
    amounts=equivalent_amounts(preview,bases)
    label=financial_label(preview,bases)
    ranges=samples if samples is not None else (preview or {}).get("housing_sensitivity")
    upper=max((item["stay_range_eur"][1] for b,item in (ranges or {}).items()
               if b in bases and item.get("stay_range_eur")),default=0)
    scale=max(upper,1)
    cards=[]
    for base in bases:
        sample=(ranges or {}).get(base)
        housing="Faixa indisponível" if sample is None else housing_range_text(sample)
        bounds=(sample or {}).get("stay_range_eur")
        rent=(preview or {}).get("rows",{}).get(base,{}).get("housing_eur")
        kind=(origins or {}).get(base)
        origin={"manual_hypothesis":"manual","planning_estimate":"anúncio selecionado"}.get(kind,"selecionada")
        selected=(_field("housing_selected","Hipótese da comparação · "+origin+": "+eur(rent,missing="Pendente"),"div","ux136d-muted")
                  if rent is not None else "")
        track=housing_track_html(bounds,scale) if sample is not None else ""
        sample_count=(_field("sample_count",f'{sample["count"]} anúncio(s) qualificado(s)',"div","ux136d-muted")
                      if sample is not None else "")
        cowork=work.get(base)
        status=work_status(cowork,work_available)
        cards.append(f'<article class="ux136d-city" data-base="{safe(base)}">'+
            _field("name",names[base],"div","ux136d-name")+
            _logistics_html(facts.get(base))+
            '<div class="ux136e-cost-grid"><div><div class="ux136d-muted">Moradia pesquisada · período completo</div>'+
            _field("housing_range",housing,"div","ux136d-money")+track+sample_count+selected+'</div>'+
            '<div><div class="ux136d-muted">'+safe(label)+'</div>'+
            _field("subtotal",eur(amounts.get(base),missing="Pendente"),"div","ux136d-money")+'</div></div>'+
            '<div class="ux136d-work"><strong>Trabalho remoto</strong> · '+
            (_field("coworking",cowork["name"],"span","ux136d-muted")+" · " if cowork else "")+
            _field("work_status",status,"span","ux136d-muted")+'</div>'+
            ('<details class="ux152-city-proximity"><summary>Faixas de tempo · ida e retorno</summary>'+
             proximity_html(facts[base]["proximity"])+'</details>'
             if facts.get(base) is not None and (facts[base].get("proximity") or {}).get("nonlocal") else "")+
            '</article>')
    legend="".join(f'<span><span aria-hidden="true" style="display:inline-block;width:9px;height:9px;background:{color};border-radius:2px"></span> {safe(name)}</span>'
                   for key,name,color in DISTRIBUTION if key!="local")
    axis=(f'Escala comum de moradia: € 0 – {eur(upper,missing="Pendente")}. ' if upper else
          "Faixa pontual de € 0. " if any((ranges or {}).get(b,{}).get("stay_range_eur") for b in bases) else "")
    # Keep interpretation-critical limits visible; only the full scope,
    # scale and methodology are progressively disclosed.
    partial=preview is not None and scope_label(preview,bases)!="Cesta hipotética equivalente"
    limits=("Despesas parciais; omissões podem inverter a diferença. " if partial else
            "Estimativas indisponíveis; sem conclusão sobre custos. " if preview is None else
            "Cesta hipotética, não preço garantido. ")
    limits+="Moradia: amostras, não cotação. Proximidade e retorno não confirmam bate-volta; pernoites não programados."
    return (STYLE+'<section class="ux136d-summary"><div class="ux136d-common">'+safe(label)+
        ' · comparação das cidades selecionadas</div>'+
        '<p class="ux138a-essential-limits">'+safe(limits)+'</p>'+
        criterion_matrix_html(bases,names,facts,preview,samples,origins,work,work_available=work_available)+
        '<details class="ux152-city-details"><summary>Detalhes por cidade · distribuição, faixas e hipóteses</summary><div class="ux136d-grid">'+''.join(cards)+
        '</div><div class="ux136d-legend">'+legend+'</div></details>'+
        '<details class="ux138a-method-disclosure"><summary>Escopo, metodologia e limitações</summary><div class="ux138a-method">'+
        '<div><strong>Despesas · escopo e limites</strong>'+
        _field("financial_scope",_scope_text(preview,bases),"div","ux136d-common")+'</div>'+
        '<div><strong>Moradia · amostras</strong>'+
        _field("housing_scope",axis+"Amostras de aluguel, pró-rata de 30 noites; não cotação nem preço de mercado em 2027. Não somar à cesta.","div","ux136d-common")+'</div>'+
        '<div><strong>Logística · limites</strong><div class="ux136d-common">Proximidade e referências de retorno não confirmam bate-volta; candidatos a pernoite não são noites programadas.</div></div></div></details></section>')


def _line(label,html):
    return '<div class="ux136d-line"><strong>'+safe(label)+'</strong><div class="ux138a-pending-content">'+html+'</div></div>'


def _highlights_html(chosen,neutral,names,dests):
    # Only group the already selected claims, never fill a released slot.
    groups=[]
    for claims in chosen:
        ids={d["destination_id"] for d in claims}
        target=next((g for g in groups if ids & {d["destination_id"] for part in g for d in part}),None)
        if target is None:
            groups.append([claims])
        else:
            target.append(claims)
    parts=[]
    for group in groups:
        lines=[]
        for claims in group:
            d=claims[0]
            namestr=", ".join(("★ " if x["mandatory"] else "")+dests[x["destination_id"]]["name"] for x in claims)
            lines.append('<div><strong class="ux136e-delta">'+safe(format_minutes(abs(d["delta_minutes"]))+" a menos")+
                '</strong> <span class="ux136e-favored">'+safe(names[d["favored"]])+'</span>'+
                '<div class="ux136e-evidence-meta"><strong>'+safe(namestr)+'</strong> · '+safe(ROLE[d["role"]])+
                ' <small>('+safe(SEMANTICS[d["semantics"]])+(" · por destino, não somada" if len(claims)>1 else "")+')</small></div></div>')
        parts.append('<div class="ux136d-evidence">'+''.join(lines)+'</div>')
    if neutral is not None:
        d=neutral
        dest=dests[d["destination_id"]]
        title=("★ " if dest["priority"]=="must_visit" else "")+dest["name"]+" · "+ROLE[d["role"]]
        values=" · ".join(names[d[side]]+" "+format_minutes(d[side+"_minutes"])+" ("+SEMANTICS[d[kind]]+")"
                          for side,kind in (("left","semantics"),("right","right_semantics")))
        parts.append('<div class="ux136e-neutral"><strong>'+safe(title)+'</strong><div>'+safe(values)+
                     '</div><small>Comparabilidade limitada; sem diferença quantitativa validada.</small></div>')
    if not parts:
        return '<p class="ux136e-muted">Sem destaque logístico material comparável.</p>'
    # Independent single claims can share a row. A region with multiple
    # claims retains its own group, and an indicative reference stays distinct.
    split=neutral is None and len(groups)==2 and all(len(group)==1 for group in groups)
    css="ux136e-claims ux136e-split" if split else "ux136e-claims"
    return '<div class="'+css+'">'+''.join(parts)+'</div>'


def pair_summary_html(pair,names,facts,preview,samples,work,chosen,neutral,dests,*,work_available=True):
    a,b=pair["base_ids"]
    x,y=facts.get(a),facts.get(b)
    if x is not None and y is not None:
        # The universe alone does not establish equal nonlocal coverage or
        # equivalent directions. Only canonical contrast_rows supplies advantages.
        log="Contagens de proximidade são descritivas; cobertura e semântica podem diferir. Consulte os indicadores das cidades."
        log+=" Menos candidatos observados não comprovam menor esforço; retornos e lacunas precisam ser considerados."
    else:
        log="Comparação logística indisponível para o par."
    # With 3–5 cities the selected pair may be separated by other cards.
    # Repeat only the compact comparison context, not the entire city cards.
    pair_context=""
    if len(facts)>2:
        def pair_fact(base,f):
            if f is None:
                detail="Indicadores indisponíveis"
            elif not f["n"]:
                detail="Somente destinos locais" if f["local"] else "Sem destinos no escopo"
            else:
                detail=f'{f["near"]}/{f["n"]} próximos · {f["ret"]}/{f["n"]} retornos classificáveis · {f["overnight"]} candidatos a pernoite'
            return '<div><strong>'+safe(names[base])+'</strong><span class="ux136e-muted">'+safe(detail)+'</span></div>'
        pair_context='<div class="ux136e-pair-facts">'+pair_fact(a,x)+pair_fact(b,y)+'</div>'
    highlights=_highlights_html(chosen,neutral,names,dests)
    ranges=samples if samples is not None else (preview or {}).get("housing_sensitivity")
    left,right=((ranges or {}).get(z) for z in (a,b))
    if left is None or right is None:
        housing_title="Faixas indisponíveis"
        housing="Em uma ou ambas as cidades; sem conclusão de preço."
    elif not left["stay_range_eur"] or not right["stay_range_eur"]:
        missing=[names[z] for z,v in ((a,left),(b,right)) if not v["stay_range_eur"]]
        housing_title="Sem amostra qualificada"
        housing=", ".join(missing)+". Não há conclusão de preço."
    else:
        l,r=left["stay_range_eur"],right["stay_range_eur"]
        overlap=max(l[0],r[0])<=min(l[1],r[1])
        housing_title="Faixas amostrais sobrepostas" if overlap else "Faixas amostrais disjuntas"
        housing=f'{left["count"]} e {right["count"]} anúncios, respectivamente ({names[a]} e {names[b]}). Não demonstram qual cidade será mais barata.'
    financial=next((p for p in (preview or {}).get("pairs",[]) if set(p["base_ids"])=={a,b}),None)
    economy_details=""
    if financial:
        d=financial["difference_eur"]
        first,second=financial["base_ids"]
        low,high=(first,second) if d<0 else (second,first)
        economy_title=(names[low]+" · "+eur(abs(d),missing="Pendente")+" a menos que "+names[high] if d else "Mesmo subtotal")
        economy="Nas rubricas equivalentes do par."
        if set(financial["shared_categories"])!=set(preview["shared_categories"]):
            amounts=financial["shared_subtotals_eur"]
            economy_details=('<div class="ux138a-pair-amounts">'+
                "".join('<div><span>'+safe(names[z])+'</span><strong>'+safe(eur(amounts[z],missing="Pendente"))+'</strong></div>' for z in (a,b))+
                '</div><dl class="ux138a-scope-list"><div><dt>Escopo do par:</dt><dd>'+safe(", ".join(LABELS[k] for k in financial["shared_categories"]))+
                '</dd></div><div><dt>Fora do subtotal:</dt><dd>'+safe(", ".join(LABELS[k] for k in financial["omitted_categories"]) or "nenhuma")+'</dd></div></dl>')
        if financial["unmodeled_difference_can_reverse"]:
            economy+=" Despesas omitidas podem inverter a diferença."
        else:
            economy+=" Cesta hipotética, não preço garantido."
    else:
        economy_title="Sem subtotal equivalente para este par." if preview is not None else "Estimativas indisponíveis."
        economy="Não há conclusão sobre custos."
    wa,wb=(work_status(work.get(z),work_available) for z in (a,b))
    routine=("Ambas: "+wa if wa==wb else names[a]+": "+wa+" · "+names[b]+": "+wb)+"."
    return ('<section class="ux136d-tradeoffs">'+
        '<div class="ux136e-panel ux136e-rail"><strong class="ux136e-panel-title">Logística dos passeios</strong>'+
        pair_context+highlights+'<div class="ux136e-qualifier">'+safe(log)+'</div></div>'+
        '<div class="ux136e-secondary">'+
        '<div class="ux136e-panel"><strong class="ux136e-panel-title">Moradia</strong>'+
        '<strong class="ux136e-delta">'+safe(housing_title)+'</strong><div class="ux136e-muted">'+safe(housing)+'</div></div>'+
        '<div class="ux136e-panel"><strong class="ux136e-panel-title">Economia</strong>'+
        '<strong class="ux136e-delta">'+safe(economy_title)+'</strong><div class="ux136e-muted ux138a-pair-caution">'+safe(economy)+'</div>'+economy_details+'</div></div>'+
        '<div class="ux136e-work-row"><strong>Trabalho remoto</strong><span>'+safe(routine)+'</span></div></section>')


def pending_summary_html(bases,names,facts,preview,samples):
    issues=[]
    missing_log=[names[b] for b in bases if facts.get(b) is None]
    pending=[names[b] for b in bases if facts.get(b) is not None and (facts[b]["ida"] or facts[b]["return_pending"])]
    if pending:
        issues.append(_line("Logística",safe("Completar referências dos imperdíveis: "+", ".join(pending)+". Consulte as pendências por sentido.")))
    if missing_log:
        issues.append(_line("Logística",safe("Recuperar indicadores indisponíveis: "+", ".join(missing_log)+".")))
    if samples is None:
        samples=(preview or {}).get("housing_sensitivity")
    if samples is not None:
        missing_samples=[names[b] for b in bases if b in samples and not samples[b]["stay_range_eur"]]
        if missing_samples:
            issues.append(_line("Moradia",safe("Pesquisar amostras qualificadas: "+", ".join(missing_samples)+".")))
    if samples is None:
        issues.append(_line("Moradia","Recuperar as referências de aluguel indisponíveis."))
    if preview is None:
        issues.append(_line("Despesas","Recuperar ou corrigir as estimativas em Custos."))
    else:
        missing={b:preview["rows"][b]["missing_categories"] for b in bases}
        if any(missing.values()):
            # Group identical omissions, not a repeated list per city.
            groups={}
            for base,categories in missing.items():
                if categories:
                    groups.setdefault(tuple(categories),[]).append(names[base])
            issues.append(_line("Despesas",'<span>Completar rubricas pendentes:</span><ul class="ux138a-pending-list">'+
                "".join('<li><strong>'+safe(", ".join(cities))+'</strong><span>'+safe(", ".join(LABELS[k] for k in categories))+'</span></li>'
                        for categories,cities in groups.items())+'</ul>'))
        if preview.get("excluded_non_equivalent"):
            issues.append(_line("Comparabilidade","Verificar condições e inclusões de moradia/contas antes de comparar."))
    # General 2027 checks are not a claim that a model field is missing.
    issues.append(_line("Confirmar em 2027",'<ul class="ux138a-pending-list"><li>Horários e última milha</li><li>Condições do imóvel, internet, dois espaços de trabalho e acesso ao coworking</li></ul>'))
    return '<section class="ux136d-pending">'+''.join(issues)+'</section>'
