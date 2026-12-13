"""DATA51C3 presentation of the live selected logistics scope."""
import streamlit as st
from formatting import html_safe as safe
from rail_reference_projection_model import format_minutes
from evidence_validation import is_https_url
from ux97_comparison_visual_ui import destination_country_label

EFFORT = {"low":"Baixo esforço","moderate":"Moderado","high":"Elevado",
          "consider_overnight":"Considerar pernoite"}
SEMANTICS = {"minimum":"mínimo","sample":"amostra","option":"opção publicada","unknown":"semântica incerta"}
SHORT_SEMANTICS = {"minimum":"mín.","sample":"amostra","option":"opção","unknown":"tipo incerto"}
ROLE = {"outbound":"Ida","inbound":"Retorno","roundtrip":"Ida + retorno"}
COLORS = {"low":"#16803d","moderate":"#827213","high":"#a65c08","consider_overnight":"#a44c30"}
OMISSIONS = {"local_access":"acesso local em alguma base","missing_direction":"sentido ausente",
             "not_quantitatively_comparable":"referências não equivalentes",
             "mixed_semantics":"semânticas diferentes","internal_roundtrip_incompatible":"ida/retorno incompatíveis",
             "different_semantic_stratum":"outro tipo de referência"}


def _direction_label(d):
    if d["state"]!="classified":
        return "Contexto insuficiente" if d["state"]=="context_insufficient" else "Sem tempo pesquisado"
    label = f'{format_minutes(d["minutes"])} · {SEMANTICS[d["semantics"]]}'
    return label


def _note(label,marker="ⓘ"):
    detail=safe(label)
    return (f'<span title="{detail}" aria-hidden="true">{marker}</span>'
            f'<span class="ux97-sr-only">{detail}</span>')


def _direction_html(d,role):
    """One compact line per sense; explicit text alternative for each caveat."""
    prefix=ROLE[role]
    if d["state"]!="classified":
        label="Contexto insuficiente" if d["state"]=="context_insufficient" else "Sem referência"
        return f'<div style="display:flex;gap:6px;align-items:baseline"><small>{prefix}</small><small>{label}</small></div>'
    effort=d["effort"]
    caveats=[]
    if "material_context_divergence" in d["alerts"]:
        caveats.append("Referências divergentes")
    if d["semantics"]=="unknown":
        caveats.append("Tipo de referência não identificado")
    if "morning_return_sample" in d["alerts"]:
        caveats.append("Amostra de retorno pela manhã; não após um dia completo de passeio")
    if "kandersteg_station_not_lake" in d["alerts"]:
        caveats.append("Estação Kandersteg; não inclui acesso ao lago")
    detail=_direction_label(d)
    note=_note(" · ".join([detail,*caveats]),"⚠" if "material_context_divergence" in d["alerts"] else "ⓘ")
    # Essential semantics and material divergence stay visible on touch
    # devices; the tooltip is supplementary, not the only explanation.
    kind=SHORT_SEMANTICS[d["semantics"]]
    divergent=" · divergente" if "material_context_divergence" in d["alerts"] else ""
    visible_caveats=[]
    if "morning_return_sample" in d["alerts"]:
        visible_caveats.append("Saída "+d["details"]["sample_departure"]+" · amostra matinal")
    if "kandersteg_station_not_lake" in d["alerts"]:
        visible_caveats.append("Até/desde a estação · não o lago")
    caveat_html="".join(f'<small style="display:block">{safe(x)}</small>' for x in visible_caveats)
    return (f'<div style="padding:2px 0"><div style="display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 6px">'
            f'<small>{prefix}</small><strong style="font-size:1.02rem">{safe(format_minutes(d["minutes"]))}</strong>'
            f'<small>{safe(kind+divergent)}</small>{note}</div>'
            f'<small class="ux138a-effort" data-effort="{safe(effort)}" style="color:{COLORS[effort]}">{safe(EFFORT[effort])}</small>{caveat_html}</div>')


def practical_matrix_html(projection,names,*,only_must=False,show_return=True):
    bases=projection["base_ids"]
    cells={(r["base_id"],c["destination_id"]):c for r in projection["rows"] for c in r["destinations"]}
    expected={(b,d["id"]) for b in bases for d in projection["destinations"]}
    if set(cells)!=expected:
        raise ValueError("Matriz prática incompleta")
    headers="".join(f'<th scope="col">{safe(names[b])}</th>' for b in bases)
    body=[]
    for dest in projection["destinations"]:
        if only_must and dest["priority"]!="must_visit":
            continue
        star=('<span class="ux97-star" aria-label="Imperdível">★ </span>'
              if dest["priority"]=="must_visit" else "")
        label=destination_country_label(dest["name"],dest.get("country"))
        columns=[]
        for base in bases:
            c=cells[base,dest["id"]]
            if c["state"]=="local":
                content="Acesso local pendente"
            else:
                content=_direction_html(c["outbound"],"outbound")
                if show_return:
                    content+=_direction_html(c["inbound"],"inbound")
                if show_return and c["state"]=="two_directions_incompatible":
                    content+='<small>Ida/volta distintas '+_note('Sentidos não equivalentes')+'</small>'
                elif show_return and c["state"]=="bilateral_approximate" and c["effort"] is None:
                    content+='<small>Não somáveis '+_note('Classe conjunta indeterminada; referências não somáveis')+'</small>'
            columns.append(f'<td><div class="ux97-cell" style="display:flex;flex-direction:column;align-items:flex-start;gap:5px">{content}</div></td>')
        body.append(f'<tr><th scope="row" class="ux97-destination">{star}{safe(label)}</th>'+''.join(columns)+'</tr>')
    if not body:
        body.append(f'<tr><td colspan="{len(bases)+1}">Nenhum destino imperdível neste escopo.</td></tr>')
    return ('<div class="ux97-panel ux137c-logistics-matrix"><div class="ux97-section-title">Esforço por destino</div>'
            '<p class="ux97-subtle">Deslize a tabela horizontalmente para consultar todas as cidades. '
            'No teclado, foque a tabela e use as setas.</p>'
            '<div class="ux97-scroll" role="region" tabindex="0" aria-label="Matriz de esforço por sentido">'
            f'<table class="ux97-table data51c3-table" style="min-width:{max(520,160+190*len(bases))}px">'
            '<thead><tr><th scope="col">Destino</th>'+headers+'</tr></thead><tbody>'+''.join(body)+
            '</tbody></table></div><p class="ux97-footnote">★ Imperdível · referências por sentido, não horários reais. '
            'Pernoite a considerar não significa obrigatório. Ausência de tempo não significa inviabilidade.</p></div>')


def distribution(row):
    """Partition every selected destination, without ranking or local-as-zero."""
    counts=dict.fromkeys(("near","far","divergent","unknown","local"),0)
    for c in row["destinations"]:
        if c["state"]=="local":
            key="local"
        else:
            d=c["outbound"]
            if d["state"]!="classified":
                key="unknown"
            elif "material_context_divergence" in d["alerts"]:
                key="divergent"
            else:
                key="near" if d["effort"]=="low" else "far"
        counts[key]+=1
    return counts


PROXIMITY_LIMITS = (60,90,120,180)
PROXIMITY_LABELS = ("1h","1h30","2h","3h")


def cumulative_counts(minutes):
    """Inclusive counts, never a score or a sum of directions."""
    values=tuple(minutes)
    return tuple(sum(m<=limit for m in values) for limit in PROXIMITY_LIMITS)


def proximity_counts(row):
    """Documentary counts over the same live scope as distribution().

    Local is not zero. Missing and divergent references are separate from
    long journeys. Two classified directions need not be equivalent.
    """
    from practical_trip_comparison_model import context_crosses_limit
    buckets={role:{"minutes":[],"classified_minutes":[],"unknown":0,"divergent":0,
                   "with_caveats":[0]*len(PROXIMITY_LIMITS),
                   "outside_limit_disputed":[0]*len(PROXIMITY_LIMITS)}
             for role in ("outbound","both")}
    caveats=[]
    local=0
    for cell in row["destinations"]:
        if cell["state"]=="local":
            local+=1
            continue
        for role,required in (("outbound",("outbound",)),("both",("outbound","inbound"))):
            d=[cell[r] for r in required]
            target=buckets[role]
            if any(x["state"]!="classified" or type(x.get("minutes")) is not int for x in d):
                target["unknown"]+=1
                continue
            maximum=max(x["minutes"] for x in d)
            target["classified_minutes"].append(maximum)
            if any("material_context_divergence" in x["alerts"] for x in d):
                target["divergent"]+=1
                continue
            target["minutes"].append(maximum)
            direction_uncertain=any(any(a in x["alerts"] for a in (
                "station_identity_incomplete","scope_unresolved","duration_semantics_unresolved"))
                or (x.get("reference") or {}).get("scope")=="city_level_ambiguous"
                for x in d)
            equivalence_uncertain=(role=="both" and (
                cell["state"]!="bilateral_approximate" or cell.get("effort") is None
                or cell.get("strict_semantic_blockers") or direction_uncertain))
            if equivalence_uncertain:
                caveats.append(maximum)
            for i,limit in enumerate(PROXIMITY_LIMITS):
                crosses=any(context_crosses_limit(x,limit) for x in d)
                if maximum<=limit:
                    # Count a destination at most once, even with multiple caveats.
                    if direction_uncertain or equivalence_uncertain or crosses:
                        target["with_caveats"][i]+=1
                elif crosses:
                    # A selected direction lies above the limit. The context
                    # may change its classification, not necessarily both.
                    target["outside_limit_disputed"][i]+=1
    total=len(row["destinations"])
    return {"total":total,"local":local,"nonlocal":total-local,
            "both_with_caveats":cumulative_counts(caveats),
            **{role:{"counts":cumulative_counts(b["minutes"]),
                     "classified_counts":cumulative_counts(b["classified_minutes"]),
                     "unknown":b["unknown"],"divergent":b["divergent"],
                     "with_caveats":tuple(b["with_caveats"]),
                     "outside_limit_disputed":tuple(b["outside_limit_disputed"]),
                     "over_180":sum(m>180 for m in b["minutes"])}
               for role,b in buckets.items()}}


def proximity_html(facts):
    """Small responsive table in the existing logistics distribution."""
    if not facts["nonlocal"]:
        return ""
    headers="".join(f'<th scope="col" style="text-align:right;padding:2px 3px">Até {label}</th>'
                    for label in PROXIMITY_LABELS)
    rows=[]
    outside=[]
    for role,label in (("outbound","Ida"),("both","Ida e retorno")):
        data=facts[role]
        cells=[]
        for limit,value,caveats in zip(PROXIMITY_LIMITS,data["counts"],data["with_caveats"]):
            note=f' <small>({caveats})</small>' if caveats else ""
            cells.append(f'<td style="text-align:right;padding:2px 3px">'
                         f'<span data-field="proximity_{role}_{limit}">{value}</span>{note}</td>')
        rows.append(f'<tr><th scope="row" style="text-align:left;padding:2px 3px">{label}</th>'
                    +''.join(cells)+'</tr>')
        if any(data["outside_limit_disputed"]):
            counts=" · ".join(f"{name}: {count}" for name,count in
                              zip(PROXIMITY_LABELS,data["outside_limit_disputed"]) if count)
            outside.append(label+": "+counts)
    both=facts["both"]
    outside_note=('<div>Fora da contagem, com algum sentido em disputa no limite: '
                  +safe(" · ".join(outside))+'.</div>') if outside else ""
    return ('<div class="rec14b-proximity" style="font-size:.82rem;line-height:1.35;margin:4px 0">'
            f'<div>Destinos acumulados · {facts["nonlocal"]} não locais de {facts["total"]} ({facts["local"]} locais)</div>'
            '<table aria-label="Contagem documental cumulativa por tempo e sentido" '
            'style="width:100%;table-layout:auto;font-size:inherit;font-variant-numeric:tabular-nums">'
            '<thead><tr><th scope="col">Sentido</th>'+headers+'</tr></thead><tbody>'+''.join(rows)+'</tbody></table>'
            '<div>Entre parênteses: dos contados, quantos têm ressalvas de estações, '
            'escopo, equivalência de referências ou divergência no limite.</div>'
            f'<div>Ida e retorno: {both["unknown"]} sem referência em algum sentido · '
            f'{both["divergent"]} divergentes excluídos por faixa de esforço · '
            f'{both["over_180"]} acima de 3h em pelo menos um sentido.</div>'
            +outside_note+
            '<div>Referências por sentido, não bate-volta confirmado.</div></div>')


def contrast_rows(projection):
    """One claim per actual pair, destination and direction; no mirrored cards."""
    priorities={d["id"]:d["priority"] for d in projection["destinations"]}
    rows={}
    for c in projection["comparisons"]:
        for side,other in (("left","right"),("right","left")):
            for d in c[side+"_advantages"]:
                key=(c["left"],c["right"],d["destination_id"],d["role"])
                rows[key]={**d,"left":c["left"],"right":c["right"],"favored":c[side],"peer":c[other],
                           "mandatory":priorities[d["destination_id"]]=="must_visit"}
    return sorted(rows.values(),key=lambda d:(not d["mandatory"],-abs(d["delta_minutes"]),
                  d["destination_id"],d["role"],d["favored"],d["peer"]))


def overnight_candidates(row):
    return [c["destination_id"] for c in row["destinations"]
            if c["state"]!="local" and any(c[r]["effort"]=="consider_overnight"
               and "material_context_divergence" not in c[r]["alerts"] for r in ("outbound","inbound"))]


def _profile(row,names,dest_names):
    n=row["coverage"]["nonlocal"]
    counts=distribution(row)
    inbound=sum(c["state"]!="local" and c["inbound"]["state"]=="classified" for c in row["destinations"])
    long=overnight_candidates(row)
    local=[dest_names[c["destination_id"]] for c in row["destinations"] if c["state"]=="local"]
    missing=mandatory_pending(row)
    with st.container(border=True):
        st.markdown("**"+names[row["base_id"]]+"**")
        st.markdown(f'**{counts["near"]} de {n}** destinos não locais até 1h30 de ida')
        st.markdown(distribution_html([row],names,include_names=False),unsafe_allow_html=True)
        st.markdown(proximity_html(proximity_counts(row)),unsafe_allow_html=True)
        st.caption(f"{inbound}/{n} retornos com referência · {len(long)} destinos a considerar pernoite")
        if local:
            st.caption("Local: "+", ".join(local))
        if missing:
            noun="imperdível" if len(missing)==1 else "imperdíveis"
            st.caption(f"{len(missing)} {noun} com retorno pendente")


DISTRIBUTION = (("near","Até 1h30","#39846b"),("far","Mais distantes","#8796a7"),
                ("divergent","Divergentes","#bb8b38"),("unknown","Sem referência","#d1d5db"),
                ("local","Local","#3973a8"))


def mandatory_pending(row):
    return [c["destination_id"] for c in row["destinations"] if c["mandatory"]
            and c["state"]!="local" and c["inbound"]["state"]!="classified"]


def distribution_html(rows,names,*,include_names=True):
    parts=[]
    for row in rows:
        values=distribution(row)
        total=sum(values.values())
        label=" · ".join(f"{name}: {values[key]}" for key,name,_ in DISTRIBUTION)
        segments="".join(f'<span title="{safe(name)}: {values[key]}" style="flex:{values[key]};background:{color};min-width:0"></span>'
                         for key,name,color in DISTRIBUTION if values[key])
        heading=f'<strong>{safe(names[row["base_id"]])}</strong>' if include_names else ""
        parts.append(f'<div style="margin:7px 0">{heading}'
                     f'<div role="img" aria-label="{safe(label)}" style="height:12px;display:flex;gap:2px;border-radius:4px;overflow:hidden">{segments}</div>'
                     f'<small>{safe(label)} · {total} destinos</small></div>')
    return '<div class="ux136-distribution">'+''.join(parts)+'</div>'


def grouped_contrasts(rows):
    groups={}
    jungfrau={"interlaken","wengen","lauterbrunnen"}
    for d in rows:
        key=(d["favored"],d["peer"],d["role"],abs(d["delta_minutes"]),d["semantics"],
             "jungfrau" if d["destination_id"] in jungfrau else d["destination_id"],d["mandatory"])
        groups.setdefault(key,[]).append(d)
    return list(groups.values())


def balanced_groups(groups,limit=3):
    """Editorial selection, not a score: show distinct favored cities first."""
    selected=[]
    seen=set()
    # Respect the user's mandatory destinations before filling space with
    # optional destinations just to achieve cosmetic symmetry.
    for mandatory in (True,False):
        candidates=[g for g in groups if g[0]["mandatory"]==mandatory]
        for group in candidates:
            base=group[0]["favored"]
            if base not in seen and len(selected)<limit:
                selected.append(group)
                seen.add(base)
        for group in candidates:
            if len(selected)>=limit:
                break
            if group not in selected:
                selected.append(group)
                seen.add(group[0]["favored"])
    return selected


def _indicative_candidates(projection):
    """Reuse C2A compatibility gates; never compute a nonquantitative delta."""
    from itertools import combinations
    from practical_trip_comparison_model import comparison
    options=[]
    for a,b in combinations(projection["rows"],2):
        compared=comparison(a,b)
        for c in compared["common"]:
            if not c["mandatory"]:
                continue
            for d in c["directions"]:
                if d["level"] not in ("qualitative","descriptive_only") or d["left_effort"]==d["right_effort"]:
                    continue
                options.append({**d,"destination_id":c["destination_id"],
                                "left":compared["left"],"right":compared["right"]})
    # Prefer qualitative over descriptive, then deterministic destination order.
    options.sort(key=lambda d:(d["level"]!="qualitative",d["destination_id"],
                               d["role"]!="outbound",d["left"],d["right"]))
    return options


def indicative_examples(projection,*,limit=2):
    """Retain the existing compact, one-example-per-destination contract."""
    result=[]
    seen=set()
    for d in _indicative_candidates(projection):
        if d["destination_id"] not in seen and len(result)<limit:
            result.append(d)
            seen.add(d["destination_id"])
    return result


JUNGFRAU = frozenset(("interlaken","wengen","lauterbrunnen"))


def _claim_key(d):
    return (frozenset((d["left"],d["right"])),d["destination_id"],d["role"])


def _regional_key(d):
    return (d["favored"],d["peer"],d["role"],d["semantics"],abs(d["delta_minutes"]))


def highlight_cards(projection,*,limit=4):
    """Select compact destination cards, preserving each comparison's level.

    Regional grouping is independent of which direction is encountered first.
    Only identical material advantages support a regional statement.
    """
    if not 1<=limit<=4:
        raise ValueError("Limite de destaques inválido")
    rows=contrast_rows(projection)
    # More candidates than display slots: avoid losing a standalone contrast
    # merely because an earlier candidate belongs inside a quantitative card.
    indicative=_indicative_candidates(projection)
    priorities={d["id"]:d["priority"] for d in projection["destinations"]}
    indicative=[{**d,"mandatory":priorities[d["destination_id"]]=="must_visit"} for d in indicative]
    cards=[]
    consumed=set()
    standalone_target=min(2,len({d["destination_id"] for d in indicative}),max(0,limit-1) if rows else limit)
    quantitative_limit=limit-standalone_target
    for group in balanced_groups(grouped_contrasts(rows),limit=len(rows)):
        seed=next((d for d in group if _claim_key(d) not in consumed),None)
        if seed is None or len(cards)>=quantitative_limit:
            continue
        pair=frozenset((seed["left"],seed["right"]))
        # Discover a regional group through ANY direction of the seed.
        # Otherwise an earlier return could split identical outbound claims.
        regional=[]
        if seed["destination_id"] in JUNGFRAU:
            candidates=[d for d in rows if d["destination_id"]==seed["destination_id"]
                        and frozenset((d["left"],d["right"]))==pair and _claim_key(d) not in consumed]
            for candidate in candidates:
                matches=[d for d in rows if d["destination_id"] in JUNGFRAU
                         and _regional_key(d)==_regional_key(candidate) and _claim_key(d) not in consumed]
                if len({d["destination_id"] for d in matches})>1 and len(matches)>len(regional):
                    regional=matches
        is_region=bool(regional)
        destinations={d["destination_id"] for d in regional} if is_region else {seed["destination_id"]}
        related=[d for d in rows if frozenset((d["left"],d["right"]))==pair
                 and d["destination_id"] in destinations and _claim_key(d) not in consumed]
        # Attach eligible limited directions to the same pair/destination.
        # Their bars remain neutral and no delta is shown.
        related.extend(d for d in indicative if frozenset((d["left"],d["right"]))==pair
                       and d["destination_id"] in destinations and _claim_key(d) not in consumed)
        related.sort(key=lambda d:(not d["mandatory"],d["destination_id"],d["role"]!="outbound"))
        consumed.update(_claim_key(d) for d in related)
        cards.append({"kind":"quantitative","rows":related,"region":is_region,
                      "shared":regional if is_region else []})
    # Prefer different destinations in standalone cards. Pair-specific
    # directions can be presented together, without any cross-pair comparison.
    shown_destinations={d["destination_id"] for card in cards for d in card["rows"]}
    for d in indicative:
        if len(cards)>=limit or sum(c["kind"]=="indicative" for c in cards)>=standalone_target:
            break
        if _claim_key(d) in consumed or d["destination_id"] in shown_destinations:
            continue
        pair=frozenset((d["left"],d["right"]))
        related=[x for x in indicative if frozenset((x["left"],x["right"]))==pair
                 and x["destination_id"]==d["destination_id"] and _claim_key(x) not in consumed]
        related.sort(key=lambda x:x["role"]!="outbound")
        cards.append({"kind":"indicative","rows":related,"region":False,"shared":[]})
        consumed.update(_claim_key(x) for x in related)
        shown_destinations.add(d["destination_id"])
    # Keep the editorial selection deliberately small. Supplement its display
    # only AFTER selection; neither new pairs nor new destinations can enter.
    return _complete_highlight_directions(cards, projection)


def _complete_highlight_directions(cards, projection):
    """Complete selected pair slots from the same live, classified projection.

    Keep rows/shared as the editorial claims. Display rows cannot promote an
    unqualified reference, infer a reverse direction, or change selection.
    """
    from practical_trip_comparison_model import comparison_level
    cells={(row["base_id"], c["destination_id"]):c
           for row in projection["rows"] for c in row["destinations"]}
    claims={_claim_key(d):d for card in cards for d in card["rows"]}
    result=[]
    for card in cards:
        display=[]
        # Deduplicate even if presentation claims happen to reverse a pair.
        pairs={(d["destination_id"],frozenset((d["left"],d["right"]))):
               (d["destination_id"],d["left"],d["right"]) for d in card["rows"]}
        for dest,left,right in pairs.values():
            for role in ("outbound","inbound"):
                a,b=(cells[base,dest][role] for base in (left,right))
                sides={base:direction for base,direction in ((left,a),(right,b))}
                key=(frozenset((left,right)),dest,role)
                existing=claims.get(key)
                if existing is not None:
                    display.append({**existing,"display_details":sides})
                    continue
                available=[d["state"]=="classified" for d in (a,b)]
                level=comparison_level(a,b,role)
                delta=a["minutes"]-b["minutes"] if level=="quantitative" else None
                material=delta is not None and abs(delta)>=30
                if level=="quantitative" and not material:
                    level="small_difference"
                if level is None:
                    level="incompatible" if all(available) else "partial" if any(available) else "unavailable"
                entry={"destination_id":dest,"left":left,"right":right,"role":role,
                       "level":level,"left_minutes":a["minutes"] if available[0] else None,
                       "right_minutes":b["minutes"] if available[1] else None,
                       "semantics":a["semantics"],"right_semantics":b["semantics"],
                       "delta_minutes":delta,"display_details":sides}
                if material:
                    entry["favored"],entry["peer"]=(left,right) if delta<0 else (right,left)
                display.append(entry)
        result.append({**card,"display_rows":display})
    return result


def _duration_bars(d,names,scale,*,quantitative,base_order=None):
    # One shared scale for all displayed directions, including neutral cards.
    # Equal visual treatment for non-equivalent references is intentional.
    parts=[]
    sides=("left","right")
    if base_order is not None:
        sides=tuple(sorted(sides,key=lambda side:base_order.index(d[side])))
    for side in sides:
        semantics=d["semantics"] if side=="left" else d["right_semantics"]
        base=d[side]
        minutes=d[side+"_minutes"]
        detail=d.get("display_details",{}).get(base,{})
        if minutes is None:
            label="Contexto insuficiente" if detail.get("state")=="context_insufficient" else "Sem referência pesquisada"
            parts.append(f'<div class="ux138b-not-displayed" data-missing-base="{safe(base)}">'
                         f'{safe(names[base])} · {safe(label)}</div>')
            continue
        favored=quantitative and base==d["favored"]
        color="#39846b" if favored else "#8796a7"
        amount=safe(format_minutes(minutes))
        name=safe(names[base])
        kind=safe(SHORT_SEMANTICS[semantics])
        width=min(100,100*minutes/scale)
        parts.append(
            f'<div class="ux138a-duration" data-base="{safe(base)}" data-minutes="{minutes}" data-semantics="{safe(semantics)}">'
            f'<span class="ux138b-base-name">{name}</span>'
            f'<div class="ux138b-track" aria-hidden="true">'
            f'<div style="height:100%;width:{width:.2f}%;border-radius:4px;background:{color}"></div></div>'
            f'<span class="ux138b-time"><strong>{amount}</strong>'
            f'<small title="{safe(SEMANTICS[semantics])}">{kind}</small></span></div>')
        alerts=detail.get("alerts",())
        notes=[]
        if "morning_return_sample" in alerts:
            notes.append("Saída "+detail["details"]["sample_departure"]+" · amostra matinal")
        if "kandersteg_station_not_lake" in alerts:
            notes.append("Estação Kandersteg · não o lago")
        if "material_context_divergence" in alerts:
            notes.append("Referências divergentes")
        if notes:
            parts.append(f'<small class="ux138b-direction-status">{safe(names[base]+": "+" · ".join(notes))}</small>')
    return "".join(parts)


def highlights_html(cards,names,destinations):
    """One destination row, with independent pair and direction identities."""
    if not cards:
        return ""
    dests={d["id"]:d for d in destinations}
    scale=max((d[side+"_minutes"] for card in cards for d in card.get("display_rows",card["rows"])
               for side in ("left","right") if d[side+"_minutes"] is not None),default=0)
    if scale<=0:
        raise ValueError("Duração de destaque inválida")

    # Keep the editorial selection unchanged. Merge only its visual occurrences
    # by destination and unordered pair, preferring regional placement.
    grouped={}
    regional_destinations=set()
    shared_claims=set()
    headers=[]
    base_rank={base:index for index,base in enumerate(names)}
    for card in cards:
        for d in card.get("display_rows",card["rows"]):
            dest=d["destination_id"]
            pair=tuple(sorted((d["left"],d["right"]),key=base_rank.__getitem__))
            grouped.setdefault(dest,{}).setdefault(pair,{})[d["role"]]=d
            if card["region"]:
                regional_destinations.add(dest)
        if card["region"] and card["shared"]:
            shared=card["shared"]
            shared_claims.update(_claim_key(d) for d in shared)
            group=shared[0]
            labels=", ".join(dests[dest]["name"] for dest in dict.fromkeys(d["destination_id"] for d in shared))
            headers.append(
                f'<div class="ux138a-shared-delta">{safe(ROLE[group["role"]])}: '
                f'{safe(names[group["favored"]])} · '
                f'{safe(format_minutes(abs(group["delta_minutes"])))} a menos por destino</div>'
                f'<small>{safe(labels)} · {safe(names[group["favored"]])} × {safe(names[group["peer"]])}. '
                'Diferenças individuais, não somadas.</small>')

    def render_destination(dest,pairs):
        item=dests[dest]
        star='<span aria-label="Imperdível" title="Imperdível">★ </span>' if item["priority"]=="must_visit" else ""
        title=star+safe(destination_country_label(item["name"],item.get("country")))
        parts=[f'<article class="ux138b-destination-card" data-destination="{safe(dest)}">',
               f'<div class="ux138b-destination-title">{title}</div>']
        for pair,directions in pairs.items():
            levels={d["level"] for d in directions.values()}
            comparable_levels={"quantitative","small_difference"}
            status=("Referências comparáveis" if levels and levels<=comparable_levels else
                    "Referências por sentido" if levels & comparable_levels else
                    "Comparabilidade limitada · sem delta validado")
            pair_label=" × ".join(names[base] for base in pair)
            parts.append(f'<div class="ux138b-pair" data-base-first="{safe(pair[0])}" data-base-second="{safe(pair[1])}">'
                         f'<div class="ux138b-pair-label">{safe(pair_label)}</div>'
                         f'<div class="ux138a-status">{safe(status)}</div>'
                         '<div class="ux138b-directions">')
            for role in ("outbound","inbound"):
                d=directions.get(role)
                level=d["level"] if d is not None else "not_displayed"
                label=ROLE[role]+(" · comparação limitada" if level in
                    ("qualitative","descriptive_only","indicative","incompatible") else "")
                parts.append(f'<div class="ux138a-direction" data-destination="{safe(dest)}" data-role="{role}" data-level="{safe(level)}">'
                             f'<small class="ux138a-direction-label">{safe(label)}</small>')
                if d is None:
                    # Legacy/synthetic callers without a complete projection.
                    parts.append('<div class="ux138b-not-displayed">Sem informação neste card</div>')
                else:
                    qualified=level=="quantitative"
                    parts.append('<div class="ux138a-duration-pair">'+
                                 _duration_bars(d,names,scale,quantitative=qualified,base_order=pair)+'</div>')
                    if level=="small_difference":
                        delta=abs(d["delta_minutes"])
                        note="Tempos iguais nesta referência" if delta==0 else f"Diferença de {format_minutes(delta)} · abaixo de 30 min"
                        parts.append(f'<div class="ux138b-direction-status">{safe(note)}</div>')
                    elif level=="partial":
                        parts.append('<div class="ux138b-direction-status">Referência disponível para apenas uma base</div>')
                    elif level=="unavailable":
                        parts.append('<div class="ux138b-direction-status">Sem referência utilizável para comparar</div>')
                    elif not qualified:
                        parts.append('<div class="ux138b-direction-status">Comparabilidade limitada · sem delta validado</div>')
                    elif _claim_key(d) not in shared_claims:
                        parts.append(f'<div class="ux138a-delta">{safe(names[d["favored"]])} · '
                                     f'{safe(format_minutes(abs(d["delta_minutes"])))} a menos</div>')
                    else:
                        parts.append('<div class="ux138b-direction-status">Vantagem indicada no resumo regional</div>')
                parts.append("</div>")
            parts.append("</div></div>")
        return "".join(parts)+"</article>"

    regional=[render_destination(dest,pairs) for dest,pairs in grouped.items() if dest in regional_destinations]
    standalone=[render_destination(dest,pairs) for dest,pairs in grouped.items() if dest not in regional_destinations]
    sections=[]
    if regional:
        sections.append('<section class="ux136a-highlight" data-region="true">'
                        '<div class="ux138b-region-header"><div class="ux138a-highlight-title">🇨🇭 Região de Jungfrau</div>'+
                        "".join(headers)+'</div>'+"".join(regional)+'</section>')
    if standalone:
        sections.append('<section class="ux136a-highlight" data-region="false">'+"".join(standalone)+'</section>')
    return ('<div class="ux136a-highlights" data-scale-minutes="'+str(scale)+'">'
            +"".join(sections)+'</div><p class="ux138b-legend">'
            '★ Imperdível · escala comum dos tempos exibidos · verde apenas para diferenças comparáveis de pelo menos 30 min. '
            'Referências indicativas, não horários confirmados de 2027.</p>')


def _render_contrasts(projection,names,dest_names):
    rows=contrast_rows(projection)
    st.markdown("**Principais diferenças**")
    cards=highlight_cards(projection)
    if cards:
        st.markdown(highlights_html(cards,names,projection["destinations"]),unsafe_allow_html=True)
    else:
        st.caption("Ainda não há diferenças materiais ou contrastes indicativos suficientes neste escopo. Consulte os destinos abaixo.")
    if rows:
        with st.expander("Todas as diferenças comparáveis",expanded=False):
            for d in rows:
                st.write(f'{dest_names[d["destination_id"]]} · {ROLE[d["role"]].lower()}: '
                         f'{names[d["favored"]]} tem referência {format_minutes(abs(d["delta_minutes"]))} menor '
                         f'que {names[d["peer"]]} ({SEMANTICS[d["semantics"]]}).')


def _render_basket(projection,names,dest_names):
    st.markdown("#### Esforço acumulado em destinos equivalentes")
    eligible=[b for b in projection["baskets"] if b["display_total"]]
    if not eligible:
        st.caption("Sem conjunto comum suficiente para somar deslocamentos. Compare cada destino individualmente.")
        return
    # Prefer a bilateral basket when one exists; otherwise only outbound.
    preferred="roundtrip" if any(b["role"]=="roundtrip" for b in eligible) else "outbound"
    candidates=[b for b in eligible if b["role"]==preferred]
    basket=max(candidates,key=lambda b:len(b["destination_ids"]))
    label=SEMANTICS[basket["semantics"]]
    st.caption(f'{ROLE[basket["role"]]} · soma indicativa de referências ({label}) · '
               f'{len(basket["destination_ids"])}/{basket["scope_count"]} destinos comuns. Não é tempo típico nem duração da temporada.')
    st.write("Incluídos: "+", ".join(dest_names[d] for d in basket["destination_ids"]))
    maximum=max(basket["totals"].values())
    for base,minutes in basket["totals"].items():
        st.progress(minutes/maximum,text=f'{names[base]} · {format_minutes(minutes)}')
    if basket["mandatory_omitted"]:
        st.caption("Imperdíveis fora da soma: "+", ".join(dest_names[d] for d in basket["mandatory_omitted"]))
    if basket["omitted"]:
        with st.expander("Por que outros destinos não entram na soma?",expanded=False):
            for d,reason in basket["omitted"].items():
                st.write(dest_names[d]+": "+OMISSIONS[reason])
    if len(eligible)>1:
        with st.expander("Outras cestas homogêneas disponíveis",expanded=False):
            for b in eligible:
                if b is basket:
                    continue
                st.caption(ROLE[b["role"]]+" · "+SEMANTICS[b["semantics"]]+f' · {len(b["destination_ids"])}/{b["scope_count"]} destinos · '+
                           ", ".join(dest_names[d] for d in b["destination_ids"]))
                if b["mandatory_omitted"]:
                    st.caption("Imperdíveis fora desta soma: "+", ".join(dest_names[d] for d in b["mandatory_omitted"]))
                st.write(" · ".join(names[k]+": "+format_minutes(v) for k,v in b["totals"].items()))
    st.caption("Cada destino representa uma visita independente. Não inclui última milha, combinações de passeios ou horários futuros.")


def _render_multimodal_composition(detail, label_prefix, seen):
    """Display retained legs, exact elapsed seconds and non-guaranteed waits."""
    if not detail:
        return
    st.caption("Composição documental · conexão não garantida · sem confirmação para 2027.")
    for index, leg in enumerate(detail["legs"]):
        st.caption(f'{leg["departure"]} → {leg["arrival"]} · {leg["service"]} · '
                   f'{leg["origin_station"]} → {leg["destination_station"]}')
        url = leg["source_url"]
        if is_https_url(url) and url not in seen:
            st.link_button(label_prefix + " · trecho " + str(index + 1), url)
            seen.add(url)
        if index < len(detail["connections"]):
            wait = detail["connections"][index]["wait_seconds"]
            st.caption(f'Espera: {wait // 60}min {wait % 60:02d}s · margem editorial, não mínimo publicado.')
    seconds = detail["duration_seconds"]
    st.caption(f'Total documental: {seconds // 60}min {seconds % 60:02d}s (exibição arredondada para cima).')


def _render_rail_composition(detail, label_prefix, seen):
    """Show actual reviewed sample legs, not a guaranteed booking."""
    if not detail:
        return
    st.caption("Amostra ferroviária documental · conexão não garantida · sem confirmação para 2027.")
    for index, leg in enumerate(detail["legs"]):
        st.caption(f'{leg["departure"]} → {leg["arrival"]} · {leg["service"]} · {leg["from"]} → {leg["to"]}')
        url=leg["source_url"]
        if is_https_url(url) and url not in seen:
            st.link_button(label_prefix+" · trecho "+str(index+1),url)
            seen.add(url)
        if index < len(detail["connections"]):
            wait=detail["connections"][index]["wait_min"]
            st.caption(f"Espera: {wait} min · margem editorial; conexão não garantida.")


def _render_sources(projection,names,dest_names,*,grouped=False):
    with (st.container() if grouped else st.expander("Fontes de ida e retorno, contrastes e incerteza",expanded=False)):
        st.markdown("**Fontes de ida e retorno · DATA51C3**")
        for row in projection["rows"]:
            missing=mandatory_pending(row)
            if missing:
                st.caption(names[row["base_id"]]+" · Imperdíveis com retorno pendente: "+", ".join(dest_names[d] for d in missing))
            overnight=overnight_candidates(row)
            if overnight:
                st.caption(names[row["base_id"]]+" · Considerar pernoite: "+", ".join(dest_names[d] for d in overnight))
        # No new persistent selection; Streamlit reconciles this widget on
        # scope change through its identity.
        chosen=st.selectbox("Destino para consultar esforço",list(dest_names),
                            format_func=dest_names.__getitem__)
        for row in projection["rows"]:
            c=next(x for x in row["destinations"] if x["destination_id"]==chosen)
            st.markdown("**"+names[row["base_id"]]+"**")
            if c["state"]=="local":
                st.caption("Acesso urbano a verificar.")
                continue
            for role in ("outbound","inbound"):
                d=c[role]
                ref=d["reference"]
                st.write(ROLE[role]+": "+_direction_label(d))
                stations=[ref.get("origin_station"),ref.get("destination_station")]
                if all(stations):
                    st.caption(" → ".join(stations))
                for label,value in (("Modalidade",ref.get("mode")),("Data do serviço",ref.get("service_date")),
                                    ("Consulta",ref.get("checked_at")),("Baldeações",d["details"].get("transfers"))):
                    if value is not None:
                        st.caption(label+": "+str(value))
                if d["details"].get("notes"):
                    st.caption(d["details"]["notes"])
                if "material_context_divergence" in d["alerts"]:
                    st.caption("Referências divergentes: não usar como uma duração típica.")
                if "crosscheck_pending" in d["alerts"]:
                    st.caption("Confirmação cruzada pendente.")
                if "shared_feed_not_independent" in d["alerts"]:
                    st.caption("Fontes com feed compartilhado não são confirmações independentes.")
                if "weekday_sample_not_weekend_proof" in d["alerts"]:
                    st.caption("Amostra de dia útil; serviço de fim de semana não confirmado.")
                if "integral_option_check_last_mile" in d["alerts"]:
                    st.caption("Opção integral; verificar acesso local.")
                if "station_identity_incomplete" in d["alerts"] or "scope_unresolved" in d["alerts"]:
                    st.caption("Escopo/estações não completamente documentados.")
                label_prefix=names[row["base_id"]]+" · "+ROLE[role].lower()
                seen=set()
                if is_https_url(ref.get("source_url")):
                    st.link_button(label_prefix+" · fonte selecionada",ref["source_url"])
                    seen.add(ref["source_url"])
                _render_multimodal_composition(d["details"].get("multimodal_composition"), label_prefix, seen)
                _render_rail_composition(d["details"].get("rail_composition"), label_prefix, seen)
                for observation in d["context"]:
                    x=observation["observation"]
                    st.caption("Contexto não selecionado: "+format_minutes(x["duration_min"])+" · "+str(x.get("notes") or observation["reason"]))
                    url=x.get("source_url")
                    if is_https_url(url) and url not in seen:
                        st.link_button(label_prefix+" · contexto "+str(len(seen)+1),url)
                        seen.add(url)
                for url in ref.get("documentary_sources",[]):
                    if url not in seen and is_https_url(url):
                        st.link_button(label_prefix+" · documento "+str(len(seen)+1),url)
                        seen.add(url)
        contrasts=[]
        for c in projection["comparisons"]:
            for d in c["qualitative_contrasts"]:
                if d["destination_id"]==chosen:
                    contrasts.append(names[c["left"]]+" × "+names[c["right"]]+" · "+ROLE[d["role"]]+": "+
                                     EFFORT[d["left_effort"]]+" / "+EFFORT[d["right_effort"]])
        if contrasts:
            st.caption("Contrastes qualitativos (sem diferença numérica comparável):")
            for line in contrasts:
                st.write(line)
        comparisons=[x for x in projection["comparisons"] if x["common_directions"]]
        st.caption("Comparações por ocorrência e sentido: "+
                   f'{sum(x["quantitative_directions"] for x in comparisons)} quantitativas · '
                   f'{sum(x["qualitative_directions"] for x in comparisons)} qualitativas · '
                   f'{sum(x["descriptive_directions"] for x in comparisons)} apenas descritivas.')
        total=sum(len(c["stable_duration_advantages"]) for c in projection["stability"])
        bilateral=sum(len(c["lost_by_scenario"]["bilateral_only"]) for c in projection["stability"])
        samples=sum(len(c["lost_by_scenario"]["without_samples"]) for c in projection["stability"])
        st.caption(f'{total} diferenças materiais sob limites de classe ±30 min; '
                   f'{total-bilateral} mantidas no filtro bilateral e {total-samples} sem amostras/opções. '
                   'São ocorrências de comparações, não destinos únicos ou ranking.')


def render_practical_sources(projection,names):
    _render_sources(projection,names,{d["id"]:d["name"] for d in projection["destinations"]},grouped=True)


def render_practical_logistics(projection,names,*,include_sources=True):
    dest_names={d["id"]:d["name"] for d in projection["destinations"]}
    st.markdown("#### Onde cada cidade se destaca?")
    st.caption("Tempos indicativos por sentido. Não confirmam horários ou bate-volta em 2027.")
    for index in range(0,len(projection["rows"]),3):
        group=projection["rows"][index:index+3]
        for column,row in zip(st.columns(len(group)),group):
            with column:
                _profile(row,names,dest_names)
    _render_contrasts(projection,names,dest_names)
    # Widget identity includes the real scope and priorities. Filters never
    # alter the underlying projections, summaries, basket or official plan.
    import hashlib
    token=hashlib.sha256(repr((projection["base_ids"],
        [(d["id"],d["priority"]) for d in projection["destinations"]])).encode()).hexdigest()[:16]
    left,right=st.columns(2)
    only_must=left.checkbox("Somente imperdíveis",key="ux136_must_"+token)
    show_return=right.checkbox("Mostrar retorno",value=True,key="ux136_return_"+token)
    st.markdown(practical_matrix_html(projection,names,only_must=only_must,
                                     show_return=show_return),unsafe_allow_html=True)
    st.caption("● Até 1h30: baixo esforço · até 2h30: moderado · até 3h30: elevado · acima: considerar pernoite. Mín. = mínimo publicado/histórico, amostra = serviço observado, opção = duração publicada. ⓘ Detalhes · ⚠ referências divergentes.")
    _render_basket(projection,names,dest_names)
    if include_sources:
        _render_sources(projection,names,dest_names)
