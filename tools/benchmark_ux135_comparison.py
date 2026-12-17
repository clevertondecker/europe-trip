"""UX135C diagnostic: public comparison AppTest timings, not browser latency.

No production instrumentation, network calls, private inputs or session dumps.
Run from any checkout with --repo PATH to compare identical harnesses.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from contextlib import ExitStack
from functools import wraps
from fractions import Fraction
from copy import deepcopy
import importlib
import importlib.metadata
import hashlib
import json
import math
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from time import perf_counter
from unittest.mock import patch

TARGETS = (
    ("rec03a_suggestions_ui", "recommend_bases"),
    ("ux87_inline_base_comparison_ui", "project_inline_comparison"),
    ("rec08_economic_comparison_model", "load_economic_sources"),
    ("rec08_economic_comparison_model", "project_economics"),
    ("rec08_economic_comparison_model", "scenario_housing_options"),
    ("rec08_economic_comparison_model", "compare_stay_scenarios"),
    ("rec08_economic_comparison_model", "stay_scenario_summary"),
    ("rec09_base_fit_model", "compose_base_decision"),
    ("ux113_comparison_panorama_ui", "project_comparison_panorama"),
    ("log01d_fare_planning_model", "project_fare_planning"),
    ("practical_trip_comparison_model", "project_selected_logistics"),
)
RECOMMENDATION_TARGET = "rec03a_suggestions_ui.recommend_bases"
BINARY_POLICY = "rec10_binary"
GRADUAL_POLICY = "rec12b_gradual"

BASES = ("colmar", "strasbourg", "mulhouse", "lille", "metz")
DESTINATIONS = ("paris", "colmar", "basel", "strasbourg", "obernai")
APP = """
import streamlit as st
from rec03a_suggestions_ui import render_recommendation_activity
from trip01_supplemental_discovery import build_exploration_discovery
from trip_plan_model import new_plan
from ux502_destination_interests_model import empty_interests, set_interest
s = st.session_state
discovery = build_exploration_discovery()
if "advisor_plan" not in s:
    # Scope snapshots include the plan identity. Use the same synthetic
    # identity in every independent process; never strip it from parity.
    s["advisor_plan"] = {**new_plan(), "plan_id": "trip-ux135c-fixture"}
    s["rec03a_identity"] = "ux135c-fixture"
    wishes = empty_interests()
    for dest in DESTINATIONS:
        wishes = set_interest(wishes, dest, "interested", discovery)
    s["ux502_interests"] = wishes
# Frozen evaluation universe for the cross-version traditional comparison
# parity gate. The BASE04D default 39-city path is exercised separately.
from base_research_expanded_model import load_research
render_recommendation_activity(plan=s["advisor_plan"], discovery=discovery,
                               research=load_research(include_candidates=True))
"""


def distribution(values):
    ordered = sorted(values)
    result = {"n": len(ordered), "median": round(median(ordered), 3),
              "min": round(ordered[0], 3), "max": round(ordered[-1], 3)}
    if len(ordered) >= 20:
        result["p95"] = round(ordered[math.ceil(.95 * len(ordered)) - 1], 3)
    return result


class Probe:
    def __init__(self):
        self.calls = defaultdict(list)
        self.active = False
        self.outputs = defaultdict(list)

    def wrap(self, label, fn):
        @wraps(fn)
        def timed(*args, **kwargs):
            if not self.active:
                return fn(*args, **kwargs)
            start = perf_counter()
            try:
                value = fn(*args, **kwargs)
                self.outputs[label].append(value)
                return value
            finally:
                self.calls[label].append((perf_counter() - start) * 1000)
        return timed

    def measure(self, app, action):
        self.calls.clear()
        self.outputs.clear()
        self.active = True
        start = perf_counter()
        try:
            action()
        finally:
            elapsed = (perf_counter() - start) * 1000
            self.active = False
        check(app)
        assert_ux136bc_render_contract(app,self.outputs)
        return {"wall_ms": round(elapsed, 3), "output_fingerprints": {
            name: sorted({fingerprint(value) for value in values})
            for name, values in self.outputs.items()
            if name!="practical_trip_comparison_model.project_selected_logistics"
            or app.segmented_control(key="ux135_area").value=="Logística"
        }, "binary_recommendation_fingerprints": sorted({
            fingerprint(binary_recommendation_projection(value))
            for value in self.outputs.get(RECOMMENDATION_TARGET, [])
        }), "render_fingerprint": render_fingerprint(app,legacy=True),
            "full_render_fingerprint": render_fingerprint(app), "functions": {
            name: {"calls": len(self.calls[name]),
                   "inclusive_ms": round(sum(self.calls[name]), 3)}
            for name in (module + "." + fn for module, fn in TARGETS)
        }}


def canonical(value):
    """Stable representation of pure synthetic projections, including tuple keys."""
    if isinstance(value, dict):
        return {repr(k): canonical(v) for k,v in sorted(value.items(),key=lambda item:repr(item[0]))}
    if isinstance(value, (tuple,list)):
        return [canonical(v) for v in value]
    if isinstance(value, (set,frozenset)):
        return sorted((canonical(v) for v in value),key=repr)
    if value is None or isinstance(value,(str,int,float,bool)):
        return value
    return str(value)


def fingerprint(value):
    return hashlib.sha256(json.dumps(canonical(value),sort_keys=True,ensure_ascii=False).encode()).hexdigest()


LOG02B3_TITLE="#### Chegada e retorno da Europa"
LOG02B3_COLUMNS=("Cidade-base","Aeroportos desde Roma","Aeroportos desde Nápoles",
                 "Retorno direto publicado","Retorno com conexão","Retorno direto anunciado",
                 "Acesso terrestre na chegada","Acesso terrestre no retorno","Retorno · 2 × tarifa individual")


DATA51C3_TITLE = "#### Onde cada cidade se destaca?"
DATA51C3_MATRIX = 'aria-label="Matriz de esforço por sentido"'


def practical_panel_nodes(app):
    """Find the single isolated new panel by its direct title child."""
    def walk(node):
        yield node
        for child in getattr(node, "children", {}).values():
            yield from walk(child)
    if not any(x.value == DATA51C3_TITLE for x in app.markdown):
        return set()
    matches = [node for node in walk(app._tree) if any(
        getattr(child, "type", None) == "markdown" and child.value == DATA51C3_TITLE
        for child in getattr(node, "children", {}).values())]
    if len(matches) > 1:
        raise RuntimeError("Duplicate DATA51C3 panel")
    if not matches:
        raise RuntimeError("DATA51C3 panel title not isolated")
    nodes = list(walk(matches[0]))
    matrices = [x.value for x in nodes if getattr(x, "type", None)=="markdown"
                and DATA51C3_MATRIX in x.value]
    if len(matrices)!=1:
        raise RuntimeError("DATA51C3 panel must render exactly one effort matrix")
    source_title="**Fontes de ida e retorno · DATA51C3**"
    sources=[node for node in walk(app._tree) if any(
        getattr(child,"type",None)=="markdown" and child.value==source_title
        for child in getattr(node,"children",{}).values())]
    if len(sources)>1:
        raise RuntimeError("Duplicate practical source panel")
    if sources:
        nodes.extend(walk(sources[0]))
    return {id(x) for x in nodes}


def normalize_ux136_chrome(markdown,captions):
    """Explicit presentational migration: normalize only changed comparison chrome.

    Do not ignore tables, links, diagnostic alerts or domain content. The new
    controls and exact scope are tested independently in the AppTest fixture.
    """
    import re
    def redundant_heading(value):
        return (value.startswith('<div class="journey-section-title ui-section-heading ')
                and ('<span>MINHA COMPARAÇÃO</span><h2>Comparar minhas cidades</h2>' in value
                     or '<span>SUA COMPARAÇÃO</span><h2>Comparando ' in value))
    markdown=[v for v in markdown if not (redundant_heading(v)
                 or v.startswith('<div class="ux96-selection-strip">')
                 or v in ("#### Comparar minhas cidades","#### Continuar montando meu roteiro","#### Próximo passo"))]
    def redundant_caption(v):
        return (v=="Compare até cinco cidades; a base oficial só muda após uma confirmação explícita."
                or re.fullmatch(r"\d+ vaga\(s\) restantes · pesquisa, não roteiro oficial",v)
                or re.fullmatch(r"\d+ de 5 cidades · seleção não altera o roteiro oficial",v)
                or re.fullmatch(r"\d+ destinos · \d+ imperdíveis · mesma seleção em todas as áreas",v)
                or v in ("ⓘ nas células indica ressalva documental. Fontes e divergências estão disponíveis abaixo.",
                         "ⓘ nas referências documentais indica ressalva. Consulte as fontes se necessário.")
                or (v.startswith("✓ ") and v.endswith((" adicionada à comparação."," removida da comparação."))))
    return markdown,[v for v in captions if not redundant_caption(v)]


def _city_card_fields(app,names,*,summary):
    """Inspect actual card blocks: a value must belong to its displayed city."""
    suffix="** · subtotal DATA47E"
    def value(v):
        return v.endswith(suffix) if summary else v.startswith("### €") or v=="### Pendente"
    def walk(node):
        yield node
        for child in getattr(node,"children",{}).values():
            yield from walk(child)
    cards={}
    by_name={name:base for base,name in names.items()}
    for node in walk(app._tree):
        children=list(getattr(node,"children",{}).values())
        md=[c.value for c in children if getattr(c,"type",None)=="markdown"]
        totals=[v for v in md if value(v)]
        if not totals:
            continue
        headings=[v[2:-2] for v in md if v.startswith("**") and v.endswith("**") and v[2:-2] in by_name]
        if len(headings)!=1 or len(totals)!=1 or by_name[headings[0]] in cards:
            raise RuntimeError("UX136BC missing, duplicate or ambiguous city card")
        cards[by_name[headings[0]]]=(totals[0].split("**")[1] if summary else totals[0][4:],
                                    md,[c.value for c in children if getattr(c,"type",None)=="caption"])
    if set(cards)!=set(names):
        raise RuntimeError("UX136BC card cities differ from scope")
    return cards


def ux136d_cards(markdown):
    """Parse emitted markup, not a browser DOM. All checked fields are visible text."""
    from html.parser import HTMLParser

    class Cards(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.cards={}
            self.base=None
            self.field=None
            self.tag=None

        def handle_starttag(self,tag,attrs):
            attrs=dict(attrs)
            if tag=="article" and attrs.get("class")=="ux136d-city":
                base=attrs["data-base"]
                if self.base is not None or base in self.cards:
                    raise RuntimeError("Duplicate or nested UX136D city")
                self.base=base
                self.cards[base]={"fields":{},"segments":{},"range":[]}
            if self.base is None:
                return
            card=self.cards[self.base]
            if "data-field" in attrs:
                key=attrs["data-field"]
                if self.field is not None or key in card["fields"]:
                    raise RuntimeError("Duplicate or nested UX136D visible field")
                self.field=key
                self.tag=tag
                card["fields"][key]=""
            if "data-segment" in attrs:
                key=attrs["data-segment"]
                if key in card["segments"]:
                    raise RuntimeError("Duplicate UX136D bar segment")
                card["segments"][key]=attrs.get("style","")
            style=attrs.get("style","")
            if tag=="span" and style.startswith("position:absolute;left:"):
                card["range"].append(style)

        def handle_data(self,data):
            if self.base is not None and self.field is not None:
                self.cards[self.base]["fields"][self.field]+=data

        def handle_endtag(self,tag):
            if self.field is not None and tag==self.tag:
                self.field=self.tag=None
            if tag=="article" and self.base is not None:
                if self.field is not None:
                    raise RuntimeError("Unclosed UX136D field")
                self.base=None

    markup=[v for v in markdown if '<section class="ux136d-summary">' in v]
    if not markup:
        return {}
    if len(markup)!=1:
        raise RuntimeError("Duplicate UX136D summary")
    parser=Cards()
    parser.feed(markup[0])
    parser.close()
    if parser.base is not None:
        raise RuntimeError("Unclosed UX136D city card")
    return parser.cards


def assert_ux136d_cards(markdown,names,summary,practical):
    from formatting import eur
    from comparison_cost_presentation import housing_range_text
    from practical_trip_comparison_ui import distribution,mandatory_pending,overnight_candidates,DISTRIBUTION
    cards=ux136d_cards(markdown)
    rows=summary["rows"]
    if set(cards)!=set(names) or set(cards)!=set(rows):
        raise RuntimeError("UX136D card scope differs")
    if {r["base_id"] for r in practical["rows"]}!=set(cards):
        raise RuntimeError("UX136D logistics scope differs")
    samples=summary["housing_sensitivity"]
    upper=max((s["stay_range_eur"][1] for s in samples.values() if s["stay_range_eur"]),default=0)
    scale=max(upper,1)
    for row in practical["rows"]:
        base=row["base_id"]
        card=cards[base]
        d=distribution(row)
        n=row["coverage"]["nonlocal"]
        ret=sum(x["state"]!="local" and x["inbound"]["state"]=="classified" for x in row["destinations"])
        ida=sum(x["mandatory"] and x["state"]!="local" and x["outbound"]["state"]!="classified" for x in row["destinations"])
        expected={"name":names[base],"subtotal":eur(rows[base]["shared_eur"],missing="Pendente"),
            "near":f'{d["near"]}/{n}' if n else ("Somente destinos locais" if d["local"] else "Sem destinos no escopo"),
            "near_pct":f'{round(100*d["near"]/n)}%' if n else "Não se aplica",
            "overnight":str(len(overnight_candidates(row))),"returns":f"{ret}/{n}" if n else "Não se aplica",
            "local":f'{d["local"]} locais',
            "mandatory":f"Imperdíveis pendentes: ida {ida} · retorno {len(mandatory_pending(row))}",
            "housing_range":housing_range_text(samples[base]),
            "sample_count":f'{samples[base]["count"]} anúncio(s) qualificado(s)'}
        if any("ux139a-distribution" in markup for markup in markdown):
            expected.update({"distribution_"+k:str(d[k]) for k,_,_ in DISTRIBUTION if k!="local"})
        else:
            # Paired visual/benchmark baselines may predate the grid.
            expected["distribution"]=" · ".join(f"{label}: {d[k]}" for k,label,_ in DISTRIBUTION if k!="local")
        if any(card["fields"].get(k)!=v for k,v in expected.items()):
            raise RuntimeError("UX136D visible city-linked value differs for "+base)
        segments={k:f"flex:{d[k]};background:{color};min-width:0"
                  for k,_,color in DISTRIBUTION if k!="local" and d[k] and n}
        if card["segments"]!=segments:
            raise RuntimeError("UX136D non-local bar differs for "+base)
        bounds=samples[base]["stay_range_eur"]
        if bounds:
            low,high=bounds
            left=100*low/scale
            width=100*(high-low)/scale
            prefix=(f"position:absolute;left:{left:.6f}%;width:{width:.6f}%;" if high>low
                    else f"position:absolute;left:{left:.6f}%;height:100%;width:3px;")
            if len(card["range"])!=1 or not card["range"][0].startswith(prefix):
                raise RuntimeError("UX136D range geometry differs for "+base)
        elif card["range"]:
            raise RuntimeError("UX136D missing range displayed as value for "+base)


def assert_ux136bc_render_contract(app,outputs):
    """Check changed renderers against actual DATA47E outputs on both checkouts."""
    from formatting import eur
    md=[x.value for x in app.markdown]
    summaries=outputs.get("rec08_economic_comparison_model.stay_scenario_summary",[])
    summary_view="#### O que pesa na decisão" in md
    costs_view=any(v.startswith("**Resultado comparável · ") for v in md)
    if not (summary_view or costs_view) or not summaries:
        return
    summary=summaries[0] # current profile calculated first in both views
    rows=summary["rows"]
    expected=[eur(r["shared_eur"],missing="Pendente") for r in rows.values()]
    new=Path("comparison_cost_presentation.py").is_file()
    if new:
        from base_research_expanded_model import load_research
        names={c["id"]:c["name"] for c in load_research(include_candidates=True)["cities"] if c["id"] in rows}
        if summary_view and any('<section class="ux136d-summary">' in v for v in md):
            practical=outputs.get("practical_trip_comparison_model.project_selected_logistics",[])
            if len(practical)!=1:
                raise RuntimeError("UX136D must consume exactly one logistics projection")
            assert_ux136d_cards(md,names,summary,practical[0])
            if any("Critério" in t.value.columns for t in app.dataframe):
                raise RuntimeError("UX136D old summary matrix still displayed")
            if sum('<section class="ux136d-tradeoffs">' in v for v in md)!=1 or sum('<section class="ux136d-pending">' in v for v in md)!=1:
                raise RuntimeError("UX136D summary sections missing or duplicated")
            return
        cards=_city_card_fields(app,names,summary=summary_view)
        if {base:card[0] for base,card in cards.items()}!={base:eur(row["shared_eur"],missing="Pendente") for base,row in rows.items()}:
            raise RuntimeError("UX136BC city-linked amounts differ from DATA47E")
    if summary_view:
        if new:
            from practical_trip_comparison_ui import distribution,mandatory_pending,overnight_candidates
            practical=outputs.get("practical_trip_comparison_model.project_selected_logistics",[])
            if len(practical)!=1:
                raise RuntimeError("UX136BC must consume exactly one logistics projection")
            if {row["base_id"] for row in practical[0]["rows"]}!=set(cards):
                raise RuntimeError("UX136BC logistics cities differ from financial scope")
            from comparison_cost_presentation import housing_range_text
            for row in practical[0]["rows"]:
                base=row["base_id"]
                _,values,captions=cards[base]
                d=distribution(row)
                n=row["coverage"]["nonlocal"]
                ida=sum(x["mandatory"] and x["state"]!="local" and x["outbound"]["state"]!="classified" for x in row["destinations"])
                ret=sum(x["state"]!="local" and x["inbound"]["state"]=="classified" for x in row["destinations"])
                if f'**{d["near"]}/{n}** destinos não locais até 1h30 de ida' not in values:
                    raise RuntimeError("UX136BC proximity differs for "+base)
                for expected_caption in (
                    f'{d["far"]} mais distantes · {d["local"]} locais · {d["unknown"]} sem referência · {d["divergent"]} divergentes',
                    f'{ret}/{n} retornos com referência · {len(overnight_candidates(row))} a considerar pernoite',
                    f"Imperdíveis pendentes: ida {ida} · retorno {len(mandatory_pending(row))}"):
                    if expected_caption not in captions:
                        raise RuntimeError("UX136BC logistics indicator differs for "+base)
                if "**"+housing_range_text(summary["housing_sensitivity"][base])+"**" not in values:
                    raise RuntimeError("UX136BC summary housing range differs for "+base)
            if any("Critério" in t.value.columns for t in app.dataframe):
                raise RuntimeError("UX136BC old summary matrix still displayed")
        else:
            old=next(t.value for t in app.dataframe if "Critério" in t.value.columns)
            actual=list(old.loc[old["Critério"]=="Custo de planejamento"].iloc[0,1:])
            if actual!=[v+" · subtotal equivalente" if r["shared_eur"] is not None else "Sem subtotal equivalente"
                        for v,r in zip(expected,rows.values())]:
                raise RuntimeError("Legacy summary amounts differ from DATA47E")
    else:
        if new:
            # Validate the intentional new card copy against the actual model
            # output before normalizing it for legacy presentation parity.
            import re
            from formatting import brl
            from official_budget_model import REFERENCE_EUR_BRL
            from comparison_cost_presentation import scope_label
            all_captions=[x.value for x in app.caption]
            note=("Equivalentes proporcionais ao subtotal do período; não são novas cotações "
                  "nem incluem rubricas ausentes. Valores em reais usam câmbio de planejamento.")
            revised=note in all_captions or any(
                v.startswith(("Equiv. 30 noites: ","Média por noite do grupo: "))
                for v in all_captions)
            if revised:
                headers=[re.fullmatch(r"(\d+) noites · (\d+) adultos · \d{4}-\d{2}-\d{2} a \d{4}-\d{2}-\d{2}\. Prévia de planejamento, não cotação de 2027 nem alteração do orçamento\.",v)
                         for v in all_captions]
                headers=[m for m in headers if m]
                if len(headers)!=1 or all_captions.count(note)!=1:
                    raise RuntimeError("Cost period or proportional caveat missing/duplicated")
                nights,travelers=map(int,headers[0].groups())
                if nights<=0 or travelers<=0:
                    raise RuntimeError("Invalid stay cost period")
                for base,row in rows.items():
                    _,_,visible=cards[base]
                    label=scope_label(summary,list(rows))+f" · {nights} noites · {travelers} adultos"
                    amount=row["shared_eur"]
                    expected=[label]
                    if amount is not None:
                        daily=amount/nights
                        expected.extend([brl(amount*REFERENCE_EUR_BRL,missing="Pendente")+" · total do período",
                                         "Equiv. 30 noites: "+eur(daily*30,missing="Pendente"),
                                         "Média por noite do grupo: "+eur(daily,missing="Pendente")])
                    actual=[v for v in visible if v==label or v.startswith(("Equiv. 30 noites: ","Média por noite do grupo: ")) or v.endswith(" · total do período")]
                    if actual!=expected:
                        raise RuntimeError("Stay cost derived fields differ for "+base)
            from formatting import html_safe
            from comparison_cost_presentation import housing_range_text
            charts=[v for v in md if 'class="ux136bc-housing-ranges"' in v]
            if len(charts)!=1:
                raise RuntimeError("UX136BC housing range missing or duplicated")
            import re
            matches=list(re.finditer(r'<div data-base="([^"]+)"',charts[0]))
            if len(matches)!=len(rows) or {m.group(1) for m in matches}!=set(rows):
                raise RuntimeError("UX136BC housing chart scope differs")
            for i,m in enumerate(matches):
                base=m.group(1)
                part=charts[0][m.start():matches[i+1].start() if i+1<len(matches) else len(charts[0])]
                sample=summary["housing_sensitivity"][base]
                if ("<strong>"+html_safe(names[base])+"</strong>" not in part
                        or "<span>"+html_safe(housing_range_text(sample))+f' · {sample["count"]} anúncio(s)</span>' not in part):
                    raise RuntimeError("UX136BC housing range/city association differs for "+base)
            for label in ("Configurar hospedagem","Configurar alimentação","Configurar transporte e demais despesas"):
                group=[e for e in app.expander if e.label==label]
                if len(group)!=1 or group[0].proto.expanded:
                    raise RuntimeError("UX136BC assumptions not collapsed: "+label)
        else:
            old=next(t.value for t in app.dataframe if "Subtotal equivalente (€)" in t.value.columns)
            if list(old["Subtotal equivalente (€)"])!=[r["shared_eur"] for r in rows.values() if r["shared_eur"] is not None]:
                raise RuntimeError("Legacy cost table differs from DATA47E")


def normalize_ux136bc(markdown,captions,tables,infos,app):
    """Normalize only replaced presentation fields, never model outputs.

    Same harness runs on base and HEAD. Old transposed summary and subtotal/
    housing tables have explicit replacement contracts above. Component,
    profile, documentary and source tables remain in parity; warnings/errors
    and links are not relaxed. No exclusion of the whole active area.
    """
    import re
    summary="#### O que pesa na decisão" in markdown
    costs="#### Comparar o custo da estadia" in markdown
    if not (summary or costs):
        return markdown,captions,tables,infos,False
    from base_research_expanded_model import load_research
    from rec03b_handoffs import CHOICE
    selected=set(app.session_state[CHOICE])
    names={c["name"] for c in load_research(include_candidates=True)["cities"] if c["id"] in selected}
    from trip01_supplemental_discovery import build_exploration_discovery
    destination_names={d["name"] for d in build_exploration_discovery()["destinations"] if d["id"] in DESTINATIONS}
    money=r"€ [\d.,]+"
    def contextual_name(v):
        return any(v=="**"+n+"**" for n in names)
    def summary_md(v):
        return (contextual_name(v)
                or any(v=="**"+a+" × "+b+"**" for a in names for b in names if a!=b)
                or v in ("**Diferença nas despesas equivalentes do grupo**","**Exemplos das próximas pesquisas**")
                or re.fullmatch(r"\*\*\d+/\d+\*\* destinos não locais até 1h30 de ida",v)
                or re.fullmatch(r"\*\*(?:"+money+r"|Pendente)\*\* · subtotal DATA47E",v)
                or re.fullmatch(r"\*\*"+money+r"(?: – "+money+r")?\*\*",v)
                or v=="**Sem faixa pesquisada**"
                or re.fullmatch(r".+ · (Ida|Retorno): .+ · .+ a menos \(.+\)\.",v)
                or re.fullmatch(r"\*\*.+ · (?:\d+h\d{2}|\d+ min|\d+h) a menos\*\*",v)
                or any(v.startswith("**"+n+"** · ") for n in names)
                or (v.startswith("**★ ") and v.endswith((" · Ida**"," · Retorno**")))
                or (v.startswith("**") and v.endswith("**") and
                    all(x.removeprefix("★ ") in destination_names for x in v[2:-2].split(", "))))
    def cost_md(v):
        return (contextual_name(v) or v in ("**Premissas editáveis**","**Personalizar estimativas DATA47E**",
                  "**Premissas ativas · DATA47E**","**Composição das despesas**")
                or re.fullmatch(r"### (?:"+money+r"|Pendente)",v)
                or v.startswith('<div class="ux136bc-housing-ranges">'))
    summary_prefixes=(
        "Prévia ", "Prévia DATA47E · ", "Aluguel/contas com inclusões diferentes",
        "Diferença entre menor e maior subtotal:", "Fora do subtotal:",
        "Mesmo subtotal para todas as cidades nestas rubricas.",
        "Sem subtotal equivalente para todo o grupo;",
        "Logística: retorno, última milha", "Confirmar retorno, última milha",
        "Amostra das pendências já priorizadas", "Há vantagens por dimensão",
        "Aluguel: amostras qualificadas", "Imperdíveis pendentes:", "Coworking:",
        "Hipótese DATA47E · ", "Ida · imperdíveis sem referência:",
        "Retorno · imperdíveis sem referência:", "Despesas pendentes:",
        "Dados insuficientes para recomendar uma base definitiva.",
        "REC09 legado · mínimos ponderados de ida", "As faixas amostrais de aluguel se sobrepõem",
        "Sem destaque logístico material comparável", "Sem subtotal equivalente para este par.")
    cost_prefixes=(
        "Comparação apenas das mesmas rubricas:", "Sem subtotal equivalente para todo o grupo;",
        "Cestas hipotéticas completas para estas premissas", "Caução separada:",
        "Sensibilidade apenas do aluguel anunciado", "Diferença entre menor e maior subtotal equivalente:",
        "Rubricas fora do subtotal podem ter valores individuais", "Frequência dos três perfis",
        "Complementar despesas ainda não pesquisadas",)
    common_prefixes=("Incluídas: ", "Comparação parcial: despesas ausentes ou não equivalentes",
                     "Moradia/contas não equivalentes:", "Prévia DATA47E · ")
    def scope_caption(v):
        return v.startswith(common_prefixes) or v in (
            "Subtotal equivalente parcial","Cesta hipotética equivalente","Sem subtotal equivalente")
    def summary_caption(v):
        return (scope_caption(v) or v.startswith(summary_prefixes)
                or re.match(r"^\d+ destinos · \d+ noites · \d+ adultos",v)
                or re.match(r"^\d+ mais distantes · \d+ locais",v)
                or re.match(r"^\d+/\d+ retornos com referência",v)
                or re.match(r"^\d+ anúncio\(s\) qualificado\(s\)",v)
                or v=="Moradia pesquisada"
                or v.startswith(("Logística · ", "Custos · moradia · ", "Rotina · "))
                or v=="Comparabilidade limitada · sem diferença quantitativa validada."
                or re.fullmatch(r"(?:Ida|Retorno) · (?:mínimo|amostra|opção publicada|semântica incerta)(?: · diferença por destino, não somada)?\.",v)
                or (v.endswith("; comparação limitada.") and " · " in v)
                or (" nas rubricas equivalentes do par. Inclui: " in v))
    def cost_caption(v):
        return (scope_caption(v) or v.startswith(cost_prefixes)
                or re.fullmatch(r"(?:Subtotal equivalente parcial|Cesta hipotética equivalente|Sem subtotal equivalente) · \d+ noites · \d+ adultos",v)
                or re.fullmatch(r"R\$ [\d.,]+ · (?:câmbio de planejamento|total do período)",v)
                or re.fullmatch(r"(?:Equiv\. 30 noites|Média por noite do grupo): "+money,v)
                or v==("Equivalentes proporcionais ao subtotal do período; não são novas cotações "
                       "nem incluem rubricas ausentes. Valores em reais usam câmbio de planejamento.")
                or re.match(r"^\d+ jantares do casal no período\. Não é custo total",v)
                or re.match(r"^\d+ noites · amostras de aluguel anunciado",v)
                or (" jantares do casal no período; " in v and "Moradia permanece" in v)
                or (" jantares no período · " in v and "supermercado" in v)
                or any(v.startswith(n+" · hipótese DATA47E ") or
                       (v.startswith(n+" · ") and " · complementos manuais:" in v) for n in names))
    markdown=[v for v in markdown if not (summary_md(v) if summary else cost_md(v))]
    captions=[v for v in captions if not (summary_caption(v) if summary else cost_caption(v))]
    if summary:
        # UX136D replaces the already validated UX136BC card/synthesis fields.
        # Only these exact components and action headings differ; details,
        # warnings, links, tables and all other areas remain compared.
        markdown=[v for v in markdown if not (
            any(marker in v for marker in ('<section class="ux136d-summary">',
                '<section class="ux136d-tradeoffs">','<section class="ux136d-pending">'))
            or v in ("#### Próxima ação · revisar a cidade-base","#### Próximo passo",
                "#### Continuar planejamento","**Revisar cidade-base**","**Organizar meus destinos**"))]
        markdown=["#### Diferenças relevantes" if v=="#### O que diferencia as cidades?" else v for v in markdown]
        captions=[v for v in captions if not re.fullmatch(
            r"\d+ noites · \d+ adultos · \d{2}/\d{2}/\d{4} a \d{2}/\d{2}/\d{4} · sem ranking global\.",v)]
    if costs:
        captions=[v for v in captions if v!="Referências e hipóteses desta pesquisa REC08; não alteram a prévia DATA47E nem confirmam valores no orçamento oficial FIN06B."]
    # Normalize only legacy REC08 terminology; all remaining details compared.
    for old,new in (
        ("Hipóteses adotadas ou referências documentais","Hipóteses exploratórias REC08 ou referências documentais"),
        ("cesta hipotética completa adotada (separada da prévia)","cesta hipotética completa REC08 (separada da prévia DATA47E)"),
        ("cesta hipotética adotada, não da prévia","cesta hipotética exploratória REC08, não da prévia DATA47E"),
        ("Hipóteses adotadas parciais, separadas da prévia","Hipóteses exploratórias REC08 parciais, separadas da prévia DATA47E")):
        captions=[v.replace(old,new) for v in captions]
    normalized=[]
    for t in tables:
        cols=set(t.columns)
        if summary and ("Critério" in cols or cols=={"Cidade","Rubricas pendentes"}):
            continue
        if costs and ("Subtotal equivalente (€)" in cols or "Faixa de aluguel no período (€)" in cols):
            continue
        if costs and "Componente" in cols and "Comparabilidade" in cols:
            t=t.drop(columns=["Comparabilidade"]).copy()
            for name in names & set(t.columns):
                t[name]=t[name].map(lambda x:x.replace(" · incluídas no aluguel","") if isinstance(x,str) else x)
        normalized.append(t)
    infos=[v for v in infos if not (
        (summary and v=="Dados insuficientes para recomendar uma base definitiva. Compare as diferenças e confirme as condições do imóvel e das viagens.")
        or (costs and v.startswith(("Comparação parcial: fora do subtotal equivalente — ",
                                   "Comparação parcial: ainda faltam despesas.",
                                   "Moradia/contas omitidas do subtotal equivalente"))))]
    return markdown,captions,normalized,infos,True


ROUTINE_TITLE = "#### Trabalho remoto e rotina"
ROUTINE_COLUMNS = ("Cidade-base", "Coworking pesquisado", "Preço de referência (€)",
                   "Modalidade", "Horário publicado", "Expediente noturno (ref. 2026)",
                   "Ressalva sobre acesso")


def _routine_rows(rows):
    """Compare displayed fields in city/column order, never just a row count."""
    from decimal import Decimal, InvalidOperation
    normalized = []
    for row in rows:
        if tuple(row) != ROUTINE_COLUMNS:
            raise RuntimeError("Unexpected routine fields or order")
        values = []
        for key, value in row.items():
            text = str(value)
            if key == "Preço de referência (€)" and text != "Pendente":
                # Arrow can represent a whole-euro price as 15 or 15.0.
                # Only normalize finite numeric prices, not missing or other text.
                try:
                    amount = Decimal(text)
                    if amount.is_finite():
                        text = format(amount.normalize(), "f")
                except InvalidOperation:
                    pass
            values.append(text)
        normalized.append(values)
    if not normalized or len({row[0] for row in normalized}) != len(normalized):
        raise RuntimeError("Missing or duplicate routine cities")
    return normalized


def normalize_ux137c_routine(markdown, tables):
    """Translate exactly one old table or new card grid into the same content.

    Parse actual rendered markup independently of the production renderer.
    All fields, city/field order, null labels, surrounding markdown, tables,
    alerts, sources and model fingerprints remain compared.
    """
    from xml.etree import ElementTree as ET
    cards = [v for v in markdown if v.startswith('<div class="ux137c-routine">')]
    old = [t for t in tables if tuple(t.columns) == ROUTINE_COLUMNS]
    if len(cards) + len(old) != 1:
        raise RuntimeError("Missing or duplicated routine presentation")
    if old:
        rows = old[0].to_dict(orient="records")
        return markdown, [t for t in tables if t is not old[0]], _routine_rows(rows)
    root = ET.fromstring(cards[0])
    rows = []
    for article in root:
        if article.tag != "article" or article.attrib != {"class":"ux137c-routine-card"} or [x.tag for x in article] != ["h3","dl"]:
            raise RuntimeError("Unexpected routine card structure")
        title, fields = article
        if len(title) or title.text is None:
            raise RuntimeError("Invalid routine title")
        row = {"Cidade-base":title.text}
        for field in fields:
            if field.tag != "div" or [x.tag for x in field] != ["dt","dd"]:
                raise RuntimeError("Unexpected routine field structure")
            label, value = field
            if len(label) or len(value) or label.text is None or label.text in row:
                raise RuntimeError("Duplicate or invalid routine field")
            row[label.text] = value.text if value.text is not None else ""
        rows.append(row)
    return [v for v in markdown if v != cards[0]], tables, _routine_rows(rows)


def render_fingerprint(app, *, legacy=False):
    # Full timings include the new panel. Legacy parity excludes ONLY its
    # exact default summary components, never warnings/errors/old tables.
    excluded = practical_panel_nodes(app) if legacy else set()
    markdown=[x.value for x in app.markdown if id(x) not in excluded]
    captions=[x.value for x in app.caption if id(x) not in excluded]
    tables=[x.value for x in app.dataframe if id(x) not in excluded]
    if legacy:
        markdown,captions=normalize_ux136_chrome(markdown,captions)
    if legacy and LOG02B3_TITLE in markdown:
        if markdown.count(LOG02B3_TITLE)!=1:
            raise RuntimeError("Duplicate LOG02B3 section")
        notes=[c for c in captions if c.startswith("LOG02B3 · Rotas e amostras de acesso,")]
        added=[t for t in tables if tuple(t.columns)==LOG02B3_COLUMNS]
        if len(notes)!=1 or len(added)!=1:
            raise RuntimeError("Unexpected LOG02B3 default rendering")
        markdown.remove(LOG02B3_TITLE)
        captions.remove(notes[0])
        tables=[t for t in tables if tuple(t.columns)!=LOG02B3_COLUMNS]
    infos=[x.value for x in app.info if id(x) not in excluded]
    moved=False
    if legacy:
        markdown,captions,tables,infos,moved=normalize_ux136bc(markdown,captions,tables,infos,app)
    routine=None
    if legacy and ROUTINE_TITLE in markdown:
        markdown,tables,routine=normalize_ux137c_routine(markdown,tables)
    payload={
        "markdown":markdown,
        "captions":captions,
        "info":infos,
        "warnings":[x.value for x in app.warning],
        "errors":[x.value for x in app.error],
        "links":[(x.proto.label,x.proto.url) for x in app.get("link_button") if id(x) not in excluded],
        "tables":[x.to_json(orient="split",date_format="iso") for x in tables],
    }
    if routine is not None:
        payload["routine_fields"]=routine
    # The documentary matrix and coverage moved together after the travel
    # panels. In logistics only, compare full multisets of visible content;
    # duplicates, missing content, warnings and errors still fail parity.
    if legacy and (moved or any(DATA51C3_MATRIX in x.value for x in app.markdown)):
        payload={k:sorted(v) for k,v in payload.items()}
    return fingerprint(payload)


def install_probes(stack,probe,root):
    # Import known consumers before patching so direct-import aliases can be
    # instrumented by identity, irrespective of import order.
    for module,_ in TARGETS:
        importlib.import_module(module)
    for consumer in ("rec08_economic_comparison_ui","log01d_fare_planning_ui","rec09_base_fit_ui"):
        importlib.import_module(consumer)
    for module,name in TARGETS:
        mod=importlib.import_module(module)
        # Same semantic calculation: optimized UI calls the private core,
        # legacy UI calls the public function directly.
        actual="_compare_stay_scenarios" if name=="compare_stay_scenarios" and hasattr(mod,"_compare_stay_scenarios") else name
        fn=getattr(mod,actual)
        wrapped=probe.wrap(module+"."+name,fn)
        aliases=[]
        for loaded in list(sys.modules.values()):
            file=getattr(loaded,"__file__",None)
            if not file or not Path(file).resolve().is_relative_to(root):
                continue
            for attr,value in list(vars(loaded).items()):
                if value is fn:
                    aliases.append((loaded,attr))
        if not aliases:
            raise RuntimeError("No instrumentable target: "+module+"."+actual)
        for loaded,attr in aliases:
            stack.enter_context(patch.object(loaded,attr,wrapped))


def binary_recommendation_projection(value):
    """Reconstruct the previous qualification contract, not a broad allowlist.

    Only the two new scores, the derived favorable flag/category/label/reason
    and ordering within qualification sections may differ in REC12B.
    All route evidence, coverage, priorities, other fields and comparisons
    remain part of the fingerprint. Do not use this projection for same-policy
    benchmarks, which retain exact full-output parity.
    """
    if not isinstance(value, dict) or "qualification_sections" not in value:
        return value
    candidates = value["candidates"]
    gradual = ["proximity_scope" in c["qualification"] for c in candidates]
    if not any(gradual):
        return value
    if not all(gradual):
        raise RuntimeError("Mixed qualification policies in recommendation")
    result = deepcopy(value)
    sections = {key: [] for key in result["qualification_sections"]}
    by_id = {}

    def ratio(view):
        return Fraction(view["numerator"], view["denominator"]) if view["denominator"] else Fraction(0)

    labels = {
        "recommended": "Recomendada para investigação logística",
        "promising": "Cidade promissora",
        "insufficient": "Pesquisa insuficiente",
        "mixed": "Compatibilidade ainda não demonstrada",
        "low": "Baixa compatibilidade logística",
    }
    for c in result["candidates"]:
        q = c["qualification"]
        assessed = q["assessed"]["numerator"]
        near = q["near_scope"]["numerator"]
        coverage = min(ratio(q["assessed"]), ratio(q["assessed_weighted"]))
        favorable = bool(assessed) and Fraction(near, assessed) >= Fraction(1, 2)
        pending, unfavorable = q["must_pending_ids"], q["unfavorable_signal"]
        if coverage >= Fraction(4, 5) and not pending and unfavorable:
            category, reason = "low", "Deslocamentos superiores a 3h predominam nas referências utilizáveis."
        elif coverage < Fraction(1, 2) or pending:
            category, reason = "insufficient", "Faltam referências utilizáveis para avaliar o escopo ou seus imperdíveis."
        elif coverage >= Fraction(4, 5) and favorable and ratio(q["near_scope"]) >= Fraction(1, 2) and not unfavorable:
            category, reason = "recommended", "Boa proximidade absoluta e cobertura suficiente dos destinos, inclusive imperdíveis."
        elif favorable and not unfavorable:
            category, reason = "promising", "Boa proximidade nos trajetos avaliados; ainda não há base para uma recomendação forte."
        elif coverage < Fraction(4, 5):
            category, reason = "insufficient", "A cobertura ainda não sustenta conclusão sobre a compatibilidade logística."
        else:
            category, reason = "mixed", "As referências disponíveis não demonstram proximidade suficientemente favorável."
        del q["proximity_scope"]
        del q["proximity_assessed"]
        q.update(category=category, label=labels[category], reason=reason, favorable_signal=favorable)
        sections[category].append(c["base_id"])
        by_id[c["base_id"]] = c

    def order(base):
        c = by_id[base]
        q = c["qualification"]
        must = q["must_assessed"]
        return (-ratio(must) if must["denominator"] else -1,
                -ratio(q["near_scope"]), -ratio(q["assessed_weighted"]),
                c["base_name"].casefold(), base)

    for members in sections.values():
        members.sort(key=order)
    result["qualification_sections"] = sections
    return result


def compare_reports(before,after):
    for field in ("python","dependencies","repeats","destination_count","hash_seed"):
        if before[field]!=after[field]:
            raise RuntimeError("Incomparable benchmark environment: "+field)
    if before["fixtures"].keys()!=after["fixtures"].keys():
        raise RuntimeError("Incomparable fixture sets")
    old_policy = before.get("qualification_policy", BINARY_POLICY)
    new_policy = after.get("qualification_policy", BINARY_POLICY)
    transition = (old_policy, new_policy) == (BINARY_POLICY, GRADUAL_POLICY)
    if old_policy != new_policy and not transition:
        raise RuntimeError("Unsupported qualification policy transition")
    rows=[]
    for n, fixture in before["fixtures"].items():
        updated=after["fixtures"][n]
        if fixture.keys()!=updated.keys():
            raise RuntimeError("Incomparable operations")
        for name,old in fixture.items():
            new=updated[name]
            if len(old["samples"])!=len(new["samples"]):
                raise RuntimeError("Incomparable sample counts")
            for index,(a,b) in enumerate(zip(old["samples"],new["samples"]),1):
                before_outputs=a["output_fingerprints"]
                after_outputs=b["output_fingerprints"]
                changed=sorted(k for k in before_outputs.keys()|after_outputs.keys()
                               if before_outputs.get(k)!=after_outputs.get(k))
                if transition and RECOMMENDATION_TARGET in changed:
                    # Only the intended REC10 -> REC12B change can be reconciled.
                    # The previous-policy projection must match the complete old
                    # recommendation output, not merely a subset of its fields.
                    projected = b["binary_recommendation_fingerprints"]
                    if projected == before_outputs.get(RECOMMENDATION_TARGET):
                        changed.remove(RECOMMENDATION_TARGET)
                render_changed=a["render_fingerprint"]!=b["render_fingerprint"]
                if render_changed or changed:
                    raise RuntimeError(f"Parity changed: {n} bases / {name} / sample {index}; "
                                       f"render_changed={render_changed}; outputs_changed={changed}")
            old_ms=old["wall_ms"]["median"]
            new_ms=new["wall_ms"]["median"]
            # A 250 ms additive budget leaves headroom for the additional
            # summary on the same runner without allowing unbounded growth.
            if name in ("open_logistica","open_resumo","open_custos","open_rotina","change_pair","change_rent","change_profile") and new_ms>old_ms+250:
                raise RuntimeError(f"Comparison median regression: {n} bases / {name} / {old_ms} -> {new_ms} ms")
            rows.append({"bases":n,"operation":name,"before_ms":old_ms,"after_ms":new_ms,
                         "delta_ms":round(new_ms-old_ms,3),
                         "calls_before":{k:v["calls"]["median"] for k,v in old["functions"].items()},
                         "calls_after":{k:v["calls"]["median"] for k,v in new["functions"].items()}})
            print(f"UX135C PARITY OK {n} bases | {name} | {old_ms} -> {new_ms} ms",flush=True)
    return {"before_sha":before["sha"],"after_sha":after["sha"],"parity":True,
            "qualification_transition": "rec10_to_rec12b" if transition else None,
            "operations":rows}


def check(app):
    if app.exception:
        raise RuntimeError("AppTest failed: " + "; ".join(x.message for x in app.exception))


def view(app, name):
    app.segmented_control(key="ux135_area").set_value(name).run()
    check(app)
    if app.segmented_control(key="ux135_area").value != name:
        raise RuntimeError("Wrong comparison area")


def require_summary(app):
    if not any("O que pesa na decisão" in x.value for x in app.markdown):
        raise RuntimeError("REC09 summary missing; fallback is not a successful benchmark")


def setup_manual(app):
    select = next(w for w in app.selectbox if w.key and
                  w.key.startswith("data47e_") and w.key.endswith("_colmar"))
    select.set_value("__manual__").run()
    check(app)
    field = next(w for w in app.text_input if w.key.endswith("_colmar_manual"))
    field.set_value("1000").run()
    check(app)
    next(w for w in app.selectbox if w.key and w.key.endswith(
        "_colmar_utility_scope")).set_value("excluded").run()
    check(app)


def run_fixture(n, repeats, probe):
    from streamlit.testing.v1 import AppTest
    from rec03b_handoffs import CHOICE
    from copy import deepcopy

    app = AppTest.from_string(APP.replace("DESTINATIONS", repr(DESTINATIONS)),
                              default_timeout=120).run()
    check(app)
    app.button(key="rec03a_confirm_subset").click().run()
    check(app)
    app.session_state[CHOICE] = list(BASES[:n])
    original = deepcopy(app.session_state["advisor_plan"])
    interests = deepcopy(app.session_state["ux502_interests"])
    scope = deepcopy(app.session_state["rec03a_scope"])
    if scope["snapshot"].get("plan_id") != original["plan_id"]:
        raise RuntimeError("Fixture scope identity is not bound to the plan")
    samples = defaultdict(list)

    def record(name, action):
        result = probe.measure(app, action)
        samples[name].append(result)
        if app.session_state["advisor_plan"] != original:
            raise RuntimeError("Unexpected official plan mutation")
        if app.session_state["ux502_interests"] != interests or app.session_state["rec03a_scope"] != scope:
            raise RuntimeError("Unexpected interest/scope mutation")
        if app.session_state[CHOICE] != list(BASES[:n]):
            raise RuntimeError("Unexpected canonical comparison selection mutation")
        return result

    record("first_comparison", lambda: app.segmented_control(
        key="ux112_active_view").set_value("Minha comparação").run())
    require_summary(app)
    # Setup excluded from timings. Then measure real changes, not no-op reruns.
    view(app, "Custos")
    setup_manual(app)
    for i in range(repeats):
        record("open_resumo", lambda: view(app, "Resumo"))
        require_summary(app)
        if n >= 3:
            widget = app.selectbox(key="ux135_summary_pair")
            index = len(widget.options)-1 if i % 2 == 0 else 0
            record("change_pair", lambda: widget.select_index(index).run())
            require_summary(app)
        record("open_logistica", lambda: view(app, "Logística"))
        if not any("ux97-table" in x.value for x in app.markdown):
            raise RuntimeError("Logistics matrix missing")
        if Path("practical_trip_comparison_ui.py").is_file():
            panels=practical_panel_nodes(app)
            if not panels:
                raise RuntimeError("DATA51C3 effort panel missing; fallback is not a successful benchmark")
            matrix=next(x.value for x in app.markdown if DATA51C3_MATRIX in x.value)
            if matrix.count('<th scope="col">')!=n+1 or matrix.count('<th scope="row"')!=len(DESTINATIONS):
                raise RuntimeError("DATA51C3 effort matrix scope changed")
            # UX136A adds a bounded visual panel, but the legacy revision
            # has only text highlights. Validate the new panel separately
            # without relaxing model fingerprints or existing table checks.
            import practical_trip_comparison_ui as practical_ui
            if hasattr(practical_ui,"highlight_cards"):
                cards=[x.value for x in app.markdown if 'class="ux136a-highlights"' in x.value]
                if len(cards)>1 or any(not 1<=html.count('class="ux136a-highlight"')<=4 for html in cards):
                    raise RuntimeError("UX136A highlights are duplicated or unbounded")
                if not cards and not any("Ainda não há diferenças materiais ou contrastes indicativos suficientes" in x.value
                                         for x in app.caption):
                    raise RuntimeError("UX136A highlights and empty state both missing")

        if Path("log02b3_connectivity_ui.py").is_file():
            if not any(m.value==LOG02B3_TITLE for m in app.markdown):
                raise RuntimeError("LOG02B3 summary missing")
            tables=[t.value for t in app.dataframe if tuple(t.value.columns)==LOG02B3_COLUMNS]
            if len(tables)!=1 or len(tables[0])!=n or tables[0]["Cidade-base"].nunique()!=n:
                raise RuntimeError("LOG02B3 comparison scope changed")
            if any(w.key and w.key.startswith("log02b3_detail_") and w.value is not None for w in app.selectbox):
                raise RuntimeError("Benchmark must open the default collapsed detail state")
        record("open_rotina", lambda: view(app, "Rotina"))
        if not any("Trabalho remoto e rotina" in x.value for x in app.markdown):
            raise RuntimeError("Routine missing")
        import ux113_comparison_panorama_ui as routine_ui
        routine_markdown=[x.value for x in app.markdown]
        routine_tables=[x.value for x in app.dataframe]
        if hasattr(routine_ui,"routine_cards_html") and sum(v.startswith('<div class="ux137c-routine">') for v in routine_markdown)!=1:
            raise RuntimeError("UX137C routine cards missing")
        _,_,routine=normalize_ux137c_routine(routine_markdown,routine_tables)
        from base_research_expanded_model import load_research
        names={c["id"]:c["name"] for c in load_research(include_candidates=True)["cities"]}
        if [row[0] for row in routine]!=[names[base] for base in BASES[:n]]:
            raise RuntimeError("Routine city scope/order changed")
        record("open_custos", lambda: view(app, "Custos"))
        if not any("Resultado comparável" in x.value for x in app.markdown):
            raise RuntimeError("Financial result missing")
        amount = "1100" if i % 2 == 0 else "1000"
        field = next(w for w in app.text_input if w.key.endswith("_colmar_manual"))
        record("change_rent", lambda: field.set_value(amount).run())
        style = "comfortable" if i % 2 == 0 else "balanced"
        radio = next(w for w in app.radio if w.key.endswith("_style"))
        record("change_profile", lambda: radio.set_value(style).run())
        if not any("Resultado comparável" in x.value for x in app.markdown):
            raise RuntimeError("Updated financial result missing")

    result = {}
    for name, rows in samples.items():
        result[name] = {
            "wall_ms": distribution([r["wall_ms"] for r in rows]),
            "functions": {fn: {
                "calls": distribution([r["functions"][fn]["calls"] for r in rows]),
                "inclusive_ms": distribution([r["functions"][fn]["inclusive_ms"] for r in rows])
            } for fn in rows[0]["functions"]},
            "samples": rows,
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--compare",nargs=2,type=Path,metavar=("BEFORE","AFTER"))
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--output", type=Path, default=Path("ux135c-benchmark.json"))
    parser.add_argument("--bases", nargs="+", type=int, choices=(2, 3, 5), default=[2, 3, 5])
    args = parser.parse_args()
    if args.compare:
        before,after=(json.loads(path.read_text(encoding="utf-8")) for path in args.compare)
        result=compare_reports(before,after)
        args.output.write_text(json.dumps(result,indent=2),encoding="utf-8")
        return
    if not 1 <= args.repeats <= 100:
        parser.error("repeats must be 1..100")
    root = args.repo.resolve()
    output = args.output.resolve()
    os.chdir(root)
    sys.path.insert(0, str(root))
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    probe = Probe()
    policy_module = importlib.import_module("rec10_recommendation_policy")
    qualification_policy = GRADUAL_POLICY if hasattr(policy_module, "PROXIMITY_FULL_UNITS") else BINARY_POLICY
    report = {"sha": sha, "python": platform.python_version(), "platform": platform.platform(),
              "dependencies": {p: importlib.metadata.version(p) for p in ("streamlit", "pandas")},
              "qualification_policy": qualification_policy,
              "repeats": args.repeats, "destination_count": len(DESTINATIONS),
              "hash_seed": os.environ.get("PYTHONHASHSEED","random"),
              "method": "AppTest public REC03A; explicit historical catalog for cross-version parity; first comparison after scope confirmation; inclusive times overlap",
              "fixtures": {}}
    with ExitStack() as stack:
        install_probes(stack,probe,root)
        for n in args.bases:
            report["fixtures"][str(n)] = run_fixture(n, args.repeats, probe)
            for name, row in report["fixtures"][str(n)].items():
                calls = ", ".join(k.rsplit(".", 1)[-1]+":"+str(v["calls"]["median"])
                                  for k,v in row["functions"].items() if v["calls"]["max"])
                print(f"UX135C {n} bases | {name} | {row['wall_ms']} | calls: {calls}", flush=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("UX135C report:", output, flush=True)


if __name__ == "__main__":
    main()
