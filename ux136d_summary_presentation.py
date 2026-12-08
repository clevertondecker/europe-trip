"""UX136D static decision presentation; values come from existing projections."""
from formatting import html_safe as safe, eur
from comparison_cost_presentation import equivalent_amounts, scope_label, housing_range_text, housing_track_html
from practical_trip_comparison_ui import distribution, DISTRIBUTION, mandatory_pending, overnight_candidates, ROLE, SEMANTICS
from rail_reference_projection_model import format_minutes
from ux44_finance_comparison_model import CATEGORIES, LABELS

STYLE="""<style>
.ux136d-summary,.ux136d-tradeoffs,.ux136d-pending{color:inherit;font-size:.9rem;line-height:1.38;overflow-wrap:anywhere}
.ux136d-summary{container-type:inline-size}
.ux136d-summary .ux136d-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.ux136d-summary .ux136d-city{border:1px solid rgba(128,140,151,.38);border-radius:12px;padding:14px;min-width:0;display:flex;flex-direction:column;gap:9px}
.ux136d-summary .ux136d-name{font-weight:700;font-size:1.2rem;line-height:1.25}
.ux136d-summary .ux136d-near{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.ux136d-summary .ux136d-number{font-size:1.8rem;line-height:1.1;font-weight:700;font-variant-numeric:tabular-nums}
.ux136d-summary .ux136d-muted,.ux136d-tradeoffs small,.ux136d-pending small{font-size:.82rem;line-height:1.4;opacity:.9}
.ux136d-summary .ux136d-kpis{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
.ux136d-summary .ux136d-kpis strong{display:block;font-size:1.12rem;font-variant-numeric:tabular-nums}
.ux136d-summary .ux136d-section{border-top:1px solid rgba(128,140,151,.25);padding-top:8px}
.ux136d-summary .ux136d-money{font-size:1.15rem;font-weight:650;font-variant-numeric:tabular-nums;line-height:1.3}
.ux136d-summary .ux136d-work{margin-top:auto}
.ux136d-summary .ux136d-legend{display:flex;flex-wrap:wrap;gap:5px 14px;margin:8px 0 3px;font-size:.82rem}
.ux136d-summary .ux136d-common{margin:5px 0 0;font-size:.82rem;line-height:1.4}
.ux136d-tradeoffs .ux136d-line,.ux136d-pending .ux136d-line{display:grid;grid-template-columns:minmax(96px,0.9fr) minmax(0,4fr);gap:10px;padding:8px 0;border-bottom:1px solid rgba(128,140,151,.25)}
.ux136d-tradeoffs .ux136d-evidence{margin-top:6px;padding:6px 9px;border-left:2px solid #8796a7;background:rgba(135,150,167,.08);border-radius:0 5px 5px 0}
.ux136d-tradeoffs .ux136d-evidence div+div{margin-top:4px}
@container (max-width:680px){.ux136d-summary .ux136d-grid{grid-template-columns:minmax(0,1fr)}}
@media(max-width:760px){.ux136d-summary .ux136d-grid{grid-template-columns:minmax(0,1fr)}.ux136d-tradeoffs .ux136d-line,.ux136d-pending .ux136d-line{grid-template-columns:minmax(0,1fr);gap:3px}}
</style>"""


def _field(key,value,tag="span",css=""):
    return f'<{tag} data-field="{key}" class="{css}">{safe(value)}</{tag}>'


def logistics_facts(row):
    if row is None:
        return None
    counts=distribution(row)
    return {**counts,"n":row["coverage"]["nonlocal"],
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
        subtitle=_field("near",f'{f["near"]}/{n}',"strong")+" não locais até 1h30 de ida"
    else:
        title=_field("near_pct","Não se aplica","strong","ux136d-money")
        subtitle=_field("near","Somente destinos locais" if f["local"] else "Sem destinos no escopo")
    parts=[f'<div class="ux136d-near">{title}<span>{subtitle}</span></div>']
    counts=" · ".join(f"{name}: {f[key]}" for key,name,_ in DISTRIBUTION if key!="local")
    if n:
        bars="".join(f'<span data-segment="{key}" title="{safe(name)}: {f[key]}" style="flex:{f[key]};background:{color};min-width:0"></span>'
                     for key,name,color in DISTRIBUTION if key!="local" and f[key])
        parts.append(f'<div role="img" aria-label="{safe(counts)}" style="height:9px;display:flex;overflow:hidden;border-radius:4px">{bars}</div>')
    parts.append(_field("distribution",counts,"div","ux136d-muted"))
    ret=f'{f["ret"]}/{n}' if n else "Não se aplica"
    parts.append('<div class="ux136d-kpis"><div>'+_field("overnight",f["overnight"],"strong")+
        '<span class="ux136d-muted">Destinos a considerar pernoite</span></div><div>'+_field("returns",ret,"strong")+
        '<span class="ux136d-muted">Retornos classificáveis</span></div></div>')
    parts.append('<div class="ux136d-muted">'+_field("local",f'{f["local"]} locais')+" · "+
                 _field("mandatory",f'Imperdíveis pendentes: ida {f["ida"]} · retorno {f["return_pending"]}')+'</div>')
    return "".join(parts)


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
            '<div class="ux136d-section"><div class="ux136d-muted">Moradia pesquisada · período completo</div>'+
            _field("housing_range",housing,"div","ux136d-money")+track+sample_count+selected+'</div>'+
            '<div class="ux136d-section"><div class="ux136d-muted">'+safe(label)+'</div>'+
            _field("subtotal",eur(amounts.get(base),missing="Pendente"),"div","ux136d-money")+'</div>'+
            '<div class="ux136d-section ux136d-work"><strong>Trabalho remoto</strong>'+
            (_field("coworking",cowork["name"],"div","ux136d-muted") if cowork else "")+
            _field("work_status",status,"div","ux136d-muted")+'</div></article>')
    legend="".join(f'<span><span aria-hidden="true" style="display:inline-block;width:9px;height:9px;background:{color};border-radius:2px"></span> {safe(name)}</span>'
                   for key,name,color in DISTRIBUTION if key!="local")
    axis=(f'Escala comum de moradia: € 0 – {eur(upper,missing="Pendente")}. ' if upper else
          "Faixa pontual de € 0. " if any((ranges or {}).get(b,{}).get("stay_range_eur") for b in bases) else "")
    return (STYLE+'<section class="ux136d-summary"><div class="ux136d-common">'+safe(label)+
        ' · comparação das cidades selecionadas</div><div class="ux136d-grid">'+''.join(cards)+
        '</div><div class="ux136d-legend">'+legend+'</div>'+
        _field("financial_scope",_scope_text(preview,bases),"div","ux136d-common")+
        _field("housing_scope",axis+"Amostras de aluguel, pró-rata de 30 noites; não cotação nem preço de mercado em 2027. Não somar à cesta.","div","ux136d-common")+
        '<div class="ux136d-common">Proximidade e referências de retorno não confirmam bate-volta; candidatos a pernoite não são noites programadas.</div></section>')


def _line(label,html):
    return '<div class="ux136d-line"><strong>'+safe(label)+'</strong><div>'+html+'</div></div>'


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
            lines.append('<div><strong>'+safe(namestr)+'</strong> · '+safe(ROLE[d["role"]])+
                ' · <strong>'+safe(names[d["favored"]]+" · "+format_minutes(abs(d["delta_minutes"]))+" a menos")+
                '</strong> <small>('+safe(SEMANTICS[d["semantics"]])+(" · por destino, não somada" if len(claims)>1 else "")+')</small></div>')
        parts.append('<div class="ux136d-evidence">'+''.join(lines)+'</div>')
    if neutral is not None:
        d=neutral
        dest=dests[d["destination_id"]]
        title=("★ " if dest["priority"]=="must_visit" else "")+dest["name"]+" · "+ROLE[d["role"]]
        values=" · ".join(names[d[side]]+" "+format_minutes(d[side+"_minutes"])+" ("+SEMANTICS[d[kind]]+")"
                          for side,kind in (("left","semantics"),("right","right_semantics")))
        parts.append('<div class="ux136d-evidence"><strong>'+safe(title)+'</strong><div>'+safe(values)+
                     '</div><small>Comparabilidade limitada; sem diferença quantitativa validada.</small></div>')
    return "".join(parts)


def pair_summary_html(pair,names,facts,preview,samples,work,chosen,neutral,dests,*,work_available=True):
    a,b=pair["base_ids"]
    x,y=facts.get(a),facts.get(b)
    if x is not None and y is not None:
        def logistics(base,f):
            near=f'{f["near"]}/{f["n"]} próximos' if f["n"] else "proximidade não se aplica"
            return f'{names[base]}: {near}, {f["overnight"]} candidatos a pernoite, {f["ret"]}/{f["n"]} retornos classificáveis' if f["n"] else f'{names[base]}: {near}'
        log=logistics(a,x)+" · "+logistics(b,y)+"."
        if x["scope_ids"]==y["scope_ids"] and x["n"] and y["n"] and x["near"]!=y["near"]:
            more=a if x["near"]>y["near"] else b
            log+=" "+names[more]+f': {abs(x["near"]-y["near"])} destino(s) não local(is) próximo(s) a mais nas referências atuais.'
        log+=" Menos candidatos observados não comprovam menor esforço; retornos e lacunas precisam ser considerados."
    else:
        log="Comparação logística indisponível para o par."
    highlights=_highlights_html(chosen,neutral,names,dests)
    ranges=samples if samples is not None else (preview or {}).get("housing_sensitivity")
    left,right=((ranges or {}).get(z) for z in (a,b))
    if left is None or right is None:
        housing="Faixas indisponíveis em uma ou ambas as cidades."
    elif not left["stay_range_eur"] or not right["stay_range_eur"]:
        missing=[names[z] for z,v in ((a,left),(b,right)) if not v["stay_range_eur"]]
        housing="Sem amostra qualificada: "+", ".join(missing)+". Não há conclusão de preço."
    else:
        l,r=left["stay_range_eur"],right["stay_range_eur"]
        overlap=max(l[0],r[0])<=min(l[1],r[1])
        housing=(("Faixas amostrais sobrepostas" if overlap else "Faixas amostrais disjuntas")+
                 f' ({left["count"]} e {right["count"]} anúncios, respectivamente). Não demonstram qual cidade será mais barata.')
    financial=next((p for p in (preview or {}).get("pairs",[]) if set(p["base_ids"])=={a,b}),None)
    if financial:
        d=financial["difference_eur"]
        first,second=financial["base_ids"]
        low,high=(first,second) if d<0 else (second,first)
        economy=(names[low]+" · "+eur(abs(d),missing="Pendente")+" a menos que "+names[high] if d else "Mesmo subtotal")
        economy+=" nas rubricas equivalentes do par."
        if set(financial["shared_categories"])!=set(preview["shared_categories"]):
            amounts=financial["shared_subtotals_eur"]
            economy+=(" Escopo do par: "+", ".join(LABELS[k] for k in financial["shared_categories"])+
                      "; fora: "+(", ".join(LABELS[k] for k in financial["omitted_categories"]) or "nenhuma")+". "+
                      " · ".join(names[z]+" "+eur(amounts[z],missing="Pendente") for z in (a,b))+".")
        if financial["unmodeled_difference_can_reverse"]:
            economy+=" Despesas omitidas podem inverter a diferença."
        else:
            economy+=" Cesta hipotética, não preço garantido."
    else:
        economy="Sem subtotal equivalente para este par." if preview is not None else "Estimativas indisponíveis."
    wa,wb=(work_status(work.get(z),work_available) for z in (a,b))
    routine=("Ambas: "+wa if wa==wb else names[a]+": "+wa+" · "+names[b]+": "+wb)+"."
    return ('<section class="ux136d-tradeoffs">'+_line("Logística",safe(log)+highlights)+
        _line("Moradia",safe(housing))+_line("Economia",safe(economy))+_line("Trabalho remoto",safe(routine))+'</section>')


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
            issues.append(_line("Despesas",safe("Completar: "+"; ".join(
                ", ".join(cities)+" — "+", ".join(LABELS[k] for k in categories)
                for categories,cities in groups.items())+".")))
        if preview.get("excluded_non_equivalent"):
            issues.append(_line("Comparabilidade","Verificar condições e inclusões de moradia/contas antes de comparar."))
    # General 2027 checks are not a claim that a model field is missing.
    issues.append(_line("Confirmar em 2027","Horários e última milha; condições do imóvel, internet, dois espaços de trabalho e acesso ao coworking."))
    return '<section class="ux136d-pending">'+''.join(issues)+'</section>'
