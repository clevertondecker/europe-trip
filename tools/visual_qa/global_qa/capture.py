"""Initial QA02A executable: real public navigation, screenshots and palette evidence."""
from __future__ import annotations
import argparse
import contextlib
import json
import os
import re
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import traceback
import urllib.request

from playwright.sync_api import sync_playwright, expect
from .scenarios import SCENARIOS, PROFILES, inventory, select_scenarios
from .isolation import require_isolation, app_environment
from .navigation import open_scenario, settled, close_mobile_sidebar, verify_ux138b_selection
from .diagnostics import inspect
from .readability import inspect_readability, self_test as readability_self_test
from .fixtures import FIXTURES
from tools.visual_qa.contrast import evaluate_contrast

HERE=Path(__file__).resolve().parent

@contextlib.contextmanager
def server(repo, output, theme, fixture, *, journey=False):
    require_isolation(repo)
    with tempfile.TemporaryDirectory(prefix="qa02-home-") as tmp:
        home=Path(tmp)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0))
            port=sock.getsockname()[1]
        cmd=[sys.executable,"-m","streamlit","run",str(HERE/"app_entry.py"),
             "--server.headless=true","--server.address=127.0.0.1",f"--server.port={port}",
             "--server.fileWatcherType=none"]
        if theme=="dark":
            cmd+=["--theme.base=dark","--theme.backgroundColor=#101820",
                  "--theme.secondaryBackgroundColor=#202c36","--theme.textColor=#e6edf3",
                  "--theme.primaryColor=#74b9d6"]
        with (output/("server-"+fixture+".log")).open("w",encoding="utf-8") as log:
            env=app_environment(home,repo,output)
            env["QA02_FIXTURE"]=fixture
            if journey:
                env["QA02_JOURNEY"]="1"
            proc=subprocess.Popen(cmd,cwd=repo,env=env,stdout=log,stderr=subprocess.STDOUT)
            url=f"http://127.0.0.1:{port}"
            try:
                for _ in range(120):
                    if proc.poll() is not None: raise RuntimeError("Streamlit exited during startup")
                    try:
                        with urllib.request.urlopen(url+"/_stcore/health",timeout=1) as response:
                            if response.status==200: break
                    except OSError:
                        time.sleep(.5)
                else: raise RuntimeError("Streamlit health timeout")
                yield url
            finally:
                proc.terminate()
                try: proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


def ux147_baseline(page, scenario, output, row):
    """Read-only browser diagnostics on synthetic fixtures, separate from normal tiles."""
    if scenario.id not in {"simulations", "simulations-custom", "simulations-handoffs",
                           "quotes", "quotes-private", "quotes-linked", "destinations", "destinations-review-agenda"}:
        return
    main = page.get_by_test_id("stMain")
    records = row["ux147_baseline"] = []
    selectors = ('[role="tab"], [data-testid="stCaptionContainer"] p, '
                 'details.ux141-expense > summary, details.ux142-expense > summary, '
                 '[class*="st-key-flow_review_line_"], [class*="st-key-flow_review_actions_"] button, '
                 '.ux147-agenda-name, .ux147-agenda-day, [class*="st-key-flow_review_experiences_"] p, '
                 '.st-key-ux137f_quote_detail, .st-key-ux137f_quote_list')
    def snapshot(label, target):
        # Reruns can replace the target between layout and scroll. Re-resolve
        # the locator on each attempt; fail explicitly if the surface never settles.
        for attempt in range(3):
            try:
                settled(page)
                expect(target).to_be_visible(timeout=15000)
                target.evaluate("(el) => el.scrollIntoView({block:'center',inline:'nearest'})",timeout=15000)
                break
            except Exception as exc:
                if attempt==2 or not any(s in str(exc).lower() for s in ("detached","not attached","context was destroyed")):
                    raise
        page.evaluate("new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))")
        measurements = main.evaluate("""(root, selectors) => {
            const box = el => {const r=el.getBoundingClientRect();
                return {x:r.x,y:r.y,w:r.width,h:r.height};};
            const shown = el => el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden';
            const nodes = [...root.querySelectorAll(selectors)].filter(shown).slice(0,160);
            return {scrollTop:root.scrollTop,scrollHeight:root.scrollHeight,clientHeight:root.clientHeight,
                elements:nodes.map(el=>{
                    const c=getComputedStyle(el);
                    const ancestors=[]; for(let p=el;p && p!==root && ancestors.length<12;p=p.parentElement)
                        ancestors.push({tag:p.tagName,testid:p.getAttribute('data-testid'),
                            baseweb:p.getAttribute('data-baseweb'),role:p.getAttribute('role'),
                            classes:typeof p.className==='string'?p.className.slice(0,180):'',
                            background:getComputedStyle(p).backgroundColor});
                    return {text:el.innerText.slice(0,220),tag:el.tagName,role:el.getAttribute('role'),
                        selected:el.getAttribute('aria-selected'),rect:box(el),
                        color:c.color,background:c.backgroundColor,opacity:c.opacity,
                        fontSize:c.fontSize,fontWeight:c.fontWeight,lineHeight:c.lineHeight,
                        padding:c.padding,display:c.display,outline:c.outline,ancestors};
                })};
        }""", selectors)
        name=f"screens/{scenario.id}/ux147-{label}.png"
        page.screenshot(path=output/name,animations="disabled",caret="hide")
        records.append({"label":label,"image":name,"measurements":measurements})
    if scenario.id.startswith("simulations"):
        tabs=main.locator(".st-key-ux137f_controls").get_by_role("tab")
        for label,key in (("Itália","italy"),("Temporada europeia","stay"),("Geral","general")):
            tab=tabs.filter(has_text=label)
            expect(tab).to_have_count(1)
            if tab.get_attribute("aria-selected")!="true":
                tab.click()
            settled(page)
            expect(tab).to_have_attribute("aria-selected","true")
            # CSS must style the actual native role=tab element, not just legacy buttons.
            expect(tab).to_have_css("background-color","rgb(21, 60, 83)")
            expect(tab).to_have_css("color","rgb(255, 255, 255)")
            # Wait for the selected tab to finish remounting and lay out at its
            # final size. A one-shot bounding box can sample a transient rerun.
            expect(tab).to_have_css("min-height","44px" if page.viewport_size["width"] <= 850 else "48px")
            page.wait_for_function("""label => {
                const tabs=[...document.querySelectorAll('.st-key-ux140_stage_tabs [role="tab"][aria-selected="true"]')];
                return tabs.some(el=>el.innerText.trim()===label && el.getBoundingClientRect().height>=44);
            }""",arg=label,timeout=15000)
            snapshot(key+"-tabs",tab)
            evidence=records[-1]["measurements"]["elements"]
            active=[el for el in evidence if el["role"]=="tab" and el["text"]==label and el["selected"]=="true"]
            if len(active)!=1 or active[0]["rect"]["h"]<44 or active[0]["background"]!="rgb(21, 60, 83)":
                raise AssertionError("UX147 captured stage tab must remain selected, filled and at least 44px high")
            if scenario.id=="simulations" and key=="stay":
                # The official summary's two explanatory captions overlapped
                # after blanket gap overrides. Assert real text geometry.
                pairs=[next((el for el in evidence if el["text"].startswith(prefix) and el["tag"]=="P"),None)
                       for prefix in ("Passeios selecionados:", "Demais despesas ainda incluem")]
                if all(pairs):
                    first,second=(el["rect"] for el in pairs)
                    if second["y"] < first["y"]+first["h"]-0.5:
                        raise AssertionError("UX147 adjacent financial captions overlap")
            summary=main.locator(".st-key-ux140_"+key+"_summary")
            expect(summary).to_be_visible()
            detail=summary.locator("details.ux141-expense, details.ux142-expense").first
            if detail.count():
                header=detail.locator(":scope > summary")
                snapshot(key+"-category",header)
                opened=detail.get_attribute("open") is not None
                if not opened:
                    header.click()
                expect(detail).to_have_attribute("open","")
                snapshot(key+"-expanded",header)
                if not opened:
                    header.click()
        if scenario.id=="simulations" and row["profile"] in {"desktop","dark"}:
            # Exercise the actual native keyboard interaction. Accept either
            # automatic or manual activation, but require a visible focus.
            # The preceding loop ends on Geral. Start from that settled
            # selection instead of clicking another tab and racing its rerun.
            first=tabs.filter(has_text="Geral")
            second=tabs.filter(has_text="Temporada europeia")
            settled(page)
            expect(first).to_have_attribute("aria-selected","true")
            expect(first).to_have_attribute("tabindex","0",timeout=15000)
            first.focus()
            expect(first).to_be_focused()
            page.keyboard.press("ArrowLeft")
            # React Aria may activate or only move focus. Wait for either
            # observable result instead of sampling immediately on rerun.
            page.wait_for_function("""() => {
                const tab=[...document.querySelectorAll('.st-key-ux140_stage_tabs [role="tab"]')]
                    .find(el=>el.innerText.trim()==='Temporada europeia');
                return tab && (tab.getAttribute('aria-selected')==='true'||tab===document.activeElement);
            }""",timeout=15000)
            settled(page)
            if second.get_attribute("aria-selected")!="true":
                expect(second).to_be_focused()
                second.press("Enter")
                settled(page)
            expect(second).to_have_attribute("aria-selected","true")
            # Streamlit may remount the selected tab after a server rerun.
            # Require its native roving tab stop to be restored before
            # measuring the focus indicator; record continuity separately.
            expect(second).to_have_attribute("tabindex","0",timeout=15000)
            retained_focus=second.evaluate("el=>el===document.activeElement")
            second.focus()
            expect(second).to_be_focused()
            page.keyboard.press("Shift")
            focus=second.evaluate("""el=>({visible:el.matches(':focus-visible'),
                outline:getComputedStyle(el).outlineStyle,
                width:parseFloat(getComputedStyle(el).outlineWidth)})""")
            if not focus["visible"] or focus["outline"]=="none" or focus["width"]<2:
                raise AssertionError("UX147 selected tab keyboard focus is not visible: "+str(focus))
            row["ux147_keyboard"]={"stage":"Temporada europeia","focus":focus,
                "retained_focus_after_rerun":retained_focus}
            snapshot("keyboard",second)
    elif scenario.id.startswith("quotes"):
        tab=main.get_by_role("tab").filter(visible=True).first
        expect(tab).to_be_visible()
        snapshot("tabs",tab)
        if scenario.id=="quotes":
            quote_tabs=main.locator(".st-key-ux147_quote_tabs").get_by_role("tablist").filter(
                has=page.get_by_role("tab",name="Moradia · referências",exact=True))
            expect(quote_tabs).to_have_count(1)
            expect(quote_tabs.get_by_role("tab",name="Geral",exact=True)).to_be_visible()
            active=quote_tabs.get_by_role("tab",name="Moradia · referências",exact=True)
            expect(active).to_have_css("background-color","rgb(21, 60, 83)")
            detail=main.locator(".st-key-ux137f_quote_detail")
            if detail.count() and detail.is_visible():
                snapshot("housing-detail",detail)
            general=main.locator(".st-key-fin06c3_quote_context").get_by_role("checkbox")
            # Geral is a top-level quote context, with references still opt-in.
            # Before enabling it, verify no nested general-research tabs exist.
            expect(main.get_by_role("tab",name="Passagens",exact=True)).to_have_count(0)
            general_tab=quote_tabs.get_by_role("tab",name="Geral",exact=True)
            general_tab.click()
            settled(page)
            expect(general_tab).to_have_attribute("aria-selected","true")
            expect(general).to_be_visible()
            expect(general).not_to_be_checked()
            if general.count():
                snapshot("general-entry",general)
                # Use the actual native label, as in the simulation toggle.
                if not general.is_checked():
                    main.locator(".st-key-fin06c3_quote_context").locator("label").click()
                    settled(page)
                expect(general).to_be_checked()
                for label,key in (("Passagens","airfare"),("Seguro","insurance"),("Instalação","setup")):
                    tab=main.get_by_role("tab",name=label,exact=True)
                    expect(tab).to_be_visible()
                    if tab.get_attribute("aria-selected")!="true":
                        tab.click()
                        settled(page)
                    expect(tab).to_have_attribute("aria-selected","true")
                    snapshot("general-"+key,tab)
                # Switch away and back: guard and nested controls remain mounted.
                active.click()
                settled(page)
                expect(detail).to_be_visible()
                general_tab.click()
                settled(page)
                expect(general).to_be_checked()
                expect(main.get_by_role("tab",name="Passagens",exact=True)).to_be_visible()
    else:
        agenda=main.locator('[class*="st-key-flow_review_agenda_"]').filter(visible=True)
        expect(agenda.first).to_be_visible()
        for index in range(agenda.count()):
            line=agenda.nth(index).locator('[class*="st-key-flow_review_line_"]').first
            if line.count():
                snapshot("agenda-"+str(index),line)
                name=line.locator(".ux147-agenda-name")
                day=line.locator(".ux147-agenda-day")
                expect(name).to_be_visible()
                expect(day).to_be_visible()
                if page.viewport_size["width"]>=850:
                    geometry=line.evaluate("""el=>{
                        const rect=s=>el.querySelector(s).getBoundingClientRect();
                        const n=rect('.ux147-agenda-name'),d=rect('.ux147-agenda-day');
                        const b=rect('[class*="st-key-flow_review_actions_"] button');
                        return {width:el.getBoundingClientRect().width,
                            name:n.y+n.height/2,day:d.y+d.height/2,action:b.y+b.height/2};
                    }""")
                    expanded_workspace=main.locator(".st-key-ux154_workspace_header").count()>0
                    if expanded_workspace:
                        ratio=agenda.nth(index).evaluate("""el=>{
                            const surface=el.closest('.st-key-ux147_destinations_surface');
                            return el.getBoundingClientRect().width/surface.getBoundingClientRect().width;
                        }""")
                        if ratio<.90:
                            raise AssertionError("UX154 agenda width ratio: "+str(ratio))
                    if (not expanded_workspace and geometry["width"]>982) or abs(geometry["name"]-geometry["action"])>4 or abs(geometry["day"]-geometry["action"])>4:
                        raise AssertionError("UX147 review agenda geometry: "+str(geometry))
        if scenario.id=="destinations-review-agenda":
            # One exact date plus flexible visits, a stage longer than eight,
            # search and editor cancellation; no save or plan mutation.
            days=main.locator(".ux147-agenda-day")
            expect(days.filter(has_text=re.compile(r"^\d{2} [a-z]{3}$"))).to_have_count(1)
            date_text=days.filter(has_text=re.compile(r"^\d{2} [a-z]{3}$")).inner_text()
            expect(days.filter(has_text="Flexível").first).to_be_visible()
            lines='[class*="st-key-flow_review_line_"]'
            expanded_workspace=main.locator(".st-key-ux154_workspace_filters").count()>0
            more=main.get_by_role("button",name=re.compile(r"^Mostrar mais \d+ destinos$"))
            if expanded_workspace:
                long_stage=next(agenda.nth(i) for i in range(agenda.count())
                                if agenda.nth(i).locator(lines).count()>8)
                expect(more).to_have_count(0)
                expect(main.locator(lines)).to_have_count(12)
                expected_total=10
            else:
                long_stage=next(agenda.nth(i) for i in range(agenda.count())
                                if agenda.nth(i).locator(lines).count()==8)
                expect(more).to_be_visible()
                expected_total=8+int(re.search(r"\d+",more.inner_text()).group())
                more.click()
                settled(page)
            expect(long_stage.locator(".ux147-agenda-name")).to_have_count(expected_total,timeout=15000)
            names=long_stage.locator(".ux147-agenda-name").all_inner_texts()
            if len(names)<=8 or len(set(names))!=len(names):
                raise AssertionError("UX147 pagination did not reveal distinct destinations")
            snapshot("long-agenda",long_stage.locator(lines).last)
            search=main.get_by_role("textbox",name="Buscar destino" if expanded_workspace else "Buscar destino nesta etapa",exact=True)
            expect(search).to_be_visible()
            search.fill(names[-1])
            search.press("Enter")
            settled(page)
            # A global filter may hide an empty agenda, changing its visible
            # positional index. Assert against the global result, not nth(1).
            filtered=main if expanded_workspace else long_stage
            expect(filtered.locator(lines)).to_have_count(1)
            expect(filtered.locator(".ux147-agenda-name")).to_have_text(names[-1])
            details=filtered.get_by_role("button",name="Detalhes",exact=True).filter(visible=True)
            details.press("Enter")
            edit=page.get_by_role("button",name="Editar passeio",exact=True).filter(visible=True)
            expect(edit).to_be_visible()
            edit.click()
            settled(page)
            cancel=main.get_by_role("button",name="Cancelar edição",exact=True)
            expect(cancel).to_be_visible()
            if expanded_workspace:
                expect(search).to_be_disabled()
            snapshot("editor-open",cancel)
            cancel.click()
            settled(page)
            expect(cancel).to_have_count(0)
            expect(filtered.locator(".ux147-agenda-name")).to_have_text(names[-1])
            search.fill("")
            search.press("Enter")
            settled(page)
            expect(long_stage.locator(".ux147-agenda-name")).to_have_text(names)
            expect(days.filter(has_text=re.compile(r"^\d{2} [a-z]{3}$"))).to_have_text(date_text)
            row["ux147_agenda_tasks"]={"exact_date":date_text,"expanded_count":len(names),
                "search_result":names[-1],"editor_cancelled":True,"order_preserved":True}
    # Effective CSS viewport at 200% of a 1440px desktop, plus the requested
    # narrow mobile width. This is reflow evidence, not native browser zoom.
    if scenario.id in {"simulations","quotes","destinations-review-agenda"} and row["profile"] in {"desktop","mobile"}:
        original=page.viewport_size
        width,height=(720,450) if row["profile"]=="desktop" else (360,original["height"])
        page.set_viewport_size({"width":width,"height":height})
        settled(page)
        close_mobile_sidebar(page)
        if scenario.id=="simulations":
            target=main.locator(".st-key-ux140_stage_tabs").get_by_role("tab").filter(has_text="Temporada europeia")
        elif scenario.id=="quotes":
            target=main.locator(".st-key-ux147_quote_tabs").get_by_role("tab",name="Geral",exact=True)
        else:
            target=main.locator(".ux147-agenda-name").first
        expect(target).to_be_visible()
        page.evaluate("new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))")
        overflow=main.evaluate("""el=>{
            const bounds=el.getBoundingClientRect();
            return {scroll:el.scrollWidth,client:el.clientWidth,
                offenders:[...el.querySelectorAll('*')].filter(n=>{
                    const r=n.getBoundingClientRect();
                    return r.width>0&&r.right>bounds.right+2&&r.width>bounds.width;
                }).slice(0,20).map(n=>({tag:n.tagName,testid:n.getAttribute('data-testid'),
                    role:n.getAttribute('role'),className:String(n.className).slice(0,160),
                    width:n.getBoundingClientRect().width}))};
        }""")
        if overflow["scroll"]>overflow["client"]+2:
            snapshot("reflow-overflow-"+str(width),target)
            raise AssertionError("UX147 horizontal page overflow at narrow viewport: "+str(overflow))
        row["ux147_reflow"]={"width":width,"height":height,"main":overflow}
        snapshot("reflow-"+str(width),target)
        page.set_viewport_size(original)
    print("UX147 baseline",scenario.id,row["profile"],len(records),"captures",flush=True)


def capture(browser,url,output,scenario,profile):
    width,height,theme=PROFILES[profile]
    row={"id":scenario.id,"area":scenario.area,"task":scenario.task,"subtab":scenario.subtab,
         "base_count":scenario.base_count,"profile":profile,"viewport":[width,height],"theme":theme,"fixture":scenario.fixture,
         "images":[],"errors":[],"warnings":[]}
    started=time.monotonic()
    folder=output/"screens"/scenario.id
    folder.mkdir(parents=True,exist_ok=True)
    ctx=browser.new_context(viewport={"width":width,"height":height},device_scale_factor=1,
        color_scheme=theme,locale="pt-BR",timezone_id="America/Sao_Paulo",service_workers="block")
    blocked=set()
    def route(req):
        if req.request.url.startswith(url+"/"):
            req.continue_()
        else:
            blocked.add(req.request.resource_type)
            req.abort()
    ctx.route("**/*",route)
    page=ctx.new_page()
    page.set_default_timeout(35_000)
    page.on("pageerror",lambda error:row["errors"].append(str(error)))
    try:
        page.goto(url+"/?qa02_bases="+str(scenario.base_count),wait_until="domcontentloaded")
        # The shell can briefly report notRunning before the first delta.
        expect(page.locator(".st-key-ux64_sidebar_nav_0").get_by_role("button")).to_have_count(1,timeout=120_000)
        settled(page)
        # The application starts with its real sidebar expanded; navigate
        # before collapsing it on narrow screens.
        def disclosure_snapshot(label, target):
            # Extra evidence at the real interaction, separate from the
            # continuous page tiles and their existing completeness gate.
            close_mobile_sidebar(page)
            target.evaluate("(el) => el.scrollIntoView({block:'center',inline:'nearest'})")
            page.evaluate("new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))")
            prefix=("ux144" if label.startswith("ux144-") else
                    "ux143" if label.startswith("ux143-") else
                    "ux142" if label.startswith("ux142-") else "ux141")
            label=label.removeprefix(prefix+"-")
            name=f"screens/{scenario.id}/{prefix}-{label}.png"
            page.screenshot(path=output/name,animations="disabled",caret="hide")
            row.setdefault(prefix+"_evidence",{})[label]=name
        open_scenario(page,scenario,on_disclosure=disclosure_snapshot)
        close_mobile_sidebar(page)
        page.evaluate("async () => {await document.fonts.ready}")
        page.get_by_test_id("stMain").evaluate("(el)=>{el.scrollTop=0}")
        page.evaluate("new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))")
        row["diagnostics"]=inspect(page)
        if scenario.id.startswith("simulations-outings"):
            summary=page.get_by_test_id("stMain").locator("summary").filter(
                has=page.get_by_text(__import__("re").compile(r"^(Custos dos passeios|Origem, substituição e referências dos passeios)$"),exact=True))
            expect(summary).to_have_count(1)
            row["ux146_consultation"]=summary.locator("..").evaluate("""el => {
                const visible=s=>[...el.querySelectorAll(s)].filter(n=>n.getClientRects().length);
                return {height_px:Math.round(el.getBoundingClientRect().height),
                    text_chars:el.innerText.length, text_blocks:visible('p').length,
                    tables:visible('[data-testid="stDataFrame"]').length,
                    selectors:visible('[role="combobox"]').length};
            }""")
            print("UX146 consultation",scenario.id,profile,row["ux146_consultation"],flush=True)
        row["diagnostics"]["readability"]=inspect_readability(page)
        if scenario.id in {"finance","quotes"}:
            critical=[issue for issue in row["diagnostics"]["readability"]["issues"]
                      if issue.get("kind") in ("split-number","clipped-text")
                      and any(key in issue.get("component","") for key in
                              ("fin06b2_total","fin06b2_kpis","fin06b2_row_","ux153_cash","ux153_recommendation","ux137f_quote_list","ux137f_quote_detail"))]
            if critical:
                row["errors"].append("UX137F financial readability: "+str(critical))
        if scenario.id in {"simulations","simulations-alternative","simulations-custom","simulations-handoffs"}:
            critical=[issue for issue in row["diagnostics"]["readability"]["issues"]
                      if issue.get("kind") in ("split-number","clipped-text")
                      and any(key in issue.get("component","") for key in
                              ("ux137f_result","ux137f_compare_","ux137f_delta","fin05c_comparison","ux140_italy_summary","ux140_stay_summary","ux140_general_summary"))]
            if critical:
                row["errors"].append("UX137F comparison readability: "+str(critical))
        if scenario.id in {"italy-generated","italy-fifteen","italy-route","italy-review"}:
            clipped_styles=[issue for issue in row["diagnostics"]["readability"]["issues"]
                            if issue.get("kind")=="clipped-text"
                            and "st-key-italy_honeymoon_variant" in issue.get("component","")]
            if clipped_styles:
                row["errors"].append("UX137E style selector text clipped: "+str(clipped_styles))
        row["contrast"]=evaluate_contrast(page,global_scope=True)
        if scenario.id=="finance":
            prefixes=("Quanto reservar (indicativo, sem caução)","Subtotal das despesas consideradas",
                      "Caução reembolsável para planejamento","Caixa com caução conhecida",
                      "Entender a recomendação","Composição detalhada das despesas",
                      "Consultar histórico e conciliação","Custos pendentes e condições",
                      "RECURSOS DA VIAGEM","PRIORIDADES","Abrir simulações",
                      "Envelope parcial","Estimativa parcial fundamentada",
                      "Valores de referência por categoria, sem cotação definitiva.",
                      "DISTRIBUIÇÃO","Despesas consideradas sem margens:",
                      "Consultar fonte","https://www.baslermuenster.ch/")
            issues=[item for item in row["contrast"]["issues"]
                    if item["scope"]=="main" and item["text"].startswith(prefixes)]
            row["ux153_financial_contrast"]={"issues":issues,"theme":theme}
            if issues:
                row["errors"].append("UX153 financial contrast: "+str(issues))
        # UX147: dark planning must remain readable even when no agenda
        # rows exist. Gate the reported operational text and selected nav,
        # not unrelated historical global contrast findings.
        if scenario.id in {"destinations","destinations-empty","destinations-review-agenda"}:
            prefixes=("Meus destinos","Roteiro oficial ·","Escolha atrações e continue",
                      "Prefira incluir destinos da sua lista","Organizar não confirma reservas",
                      "Revisar e salvar meu rascunho","Flexível","A organizar",
                      "Exibindo ","Apenas nesta sessão","Retornos, reservas, moradia e custos")
            issues=[item for item in row["contrast"]["issues"]
                    if (item["scope"]=="main" and item["text"].startswith(prefixes))
                    or (item["scope"]=="sidebar" and item["text"]=="Planejar")]
            row["ux147_planning_contrast"]={"issues":issues,"theme":theme}
            if theme=="dark":
                expect(page.get_by_test_id("stAppViewContainer")).to_have_css("background-color","rgb(16, 24, 32)")
            if issues:
                row["errors"].append("UX147 planning contrast: "+str(issues))
        # The first dark run exposed unreadable native metrics, disclosure
        # headers and primary actions even though navigation checks passed.
        if theme=="dark" and scenario.id in {"simulations","simulations-custom","simulations-handoffs",
                                              "quotes","quotes-private","quotes-linked"}:
            prefixes=("Subtotal das despesas consideradas","Subtotal parcial · roteiro atual",
                      "Estimativa de moradia do roteiro atual","Despesa conhecida da estadia",
                      "Quanto reservar para a viagem?","Caixa recomendado indicativo",
                      "Custos dos passeios","Faixa com hipóteses adicionais dos passeios",
                      "Origem e condições da estimativa","Condições e composição da referência",
                      "Revisar imóvel em Simulações","Imóveis sem preço",
                      "Fonte e condições da cotação","Usar cotação no roteiro","Editar cotação",
                      "Total simulado","Margem simulada","Reserva protegida","Uso do teto",
                      "Referência histórica de orçamento","Meta original da planilha","Diferença para a meta histórica",
                      "Total pela referência histórica","Reserva incluída","Diferença aritmética para a meta",
                      "Moradia · valor líquido","Aluguel considerado","Minhas pesquisas de hospedagem","Minhas cotações salvas",
                      "Viagem completa · estimativa","Não utilizar para lazer",
                      "Reserva de emergência já incluída","Sem preços contratados",
                      "Valor necessário estimado · inclui reserva","Econômico","Equilibrado","Mais ativo","Personalizado")
            issues=[item for item in row["contrast"]["issues"]
                    if (item["scope"]=="main" and (item["text"].startswith(prefixes)
                        or item["text"].startswith("R$ ")))
                    or (item["scope"]=="sidebar" and item["text"]=="Orçamento")]
            row["ux147_dark_financial_contrast"]={"issues":issues}
            if issues:
                row["errors"].append("UX147 dark financial contrast: "+str(issues))
        # Historical audit labels are readable operational text in both themes.
        # Unlike disabled sliders/buttons, they must meet normal text contrast.
        if scenario.id.startswith("simulations"):
            historical=("Referência histórica de orçamento","Meta original da planilha","Diferença para a meta histórica",
                        "Total pela referência histórica","Reserva incluída","Diferença aritmética para a meta",
                        "Total simulado","Margem simulada","Reserva protegida",
                        "Uso do teto","Uso da meta","Viagem completa · estimativa",
                        "Valor necessário estimado · inclui reserva",
                        "Reserva de emergência já incluída","Não utilizar para lazer",
                        "Sem preços contratados")
            issues=[item for item in row["contrast"]["issues"]
                    if item["scope"]=="main" and item["text"].startswith(historical)]
            row["ux147_historical_contrast"]={"theme":theme,"issues":issues}
            if issues:
                row["errors"].append("UX147 historical audit contrast: "+str(issues))
        # Gate only the newly corrected gallery and shared scope caveat.
        # The legacy global audit remains diagnostic outside this scope.
        if theme=="dark" and scenario.id in {"compare-catalog","compare-suggestions","compare-dense-suggestions"}:
            gallery=evaluate_contrast(page,root_selector='[class*="st-key-ux99_base_gallery_"] [class*="st-key-ux96_city_"]')
            caveat=evaluate_contrast(page,root_selector=".st-key-ux137d_comparison_caveat")
            row["ux138b_dark_contrast"]={"gallery":gallery,"caveat":caveat}
            for label,proof in row["ux138b_dark_contrast"].items():
                if not proof["measured"] or proof["issues"]:
                    row["errors"].append(f"UX138B dark contrast {label}: {proof}")
        # Do not turn the historical global diagnostic into a blanket gate.
        # These operational captions are the specific UX137D-R acceptance case.
        critical_prefixes={
            "overview":("Próxima ação ·",),
            "organize":("2 visitas ·","Definir datas é opcional;"),
            "organize-groups-filled":("1 viagens ·","Sem passeios livres para agrupar."),
            "compare-catalog":("Os dados mostram mínimos de ida pesquisados.",),
        }.get(scenario.id,())
        critical=[item for item in row["contrast"]["issues"]
                  if item["scope"]=="main" and item["text"].startswith(critical_prefixes)]
        if critical:
            row["errors"].append("UX137D-R critical contrast: "+str(critical))
        # UX149: guard the actual dark planning surfaces changed by the PR,
        # including the financial metric, photo attribution and primary actions.
        # Disabled controls and unrelated legacy findings remain diagnostic.
        if theme=="dark" and page.locator(".st-key-ux149_planning_navigation").count():
            prefixes=("ETAPA 0","Foto: ","Subtotal das despesas consideradas",
                      "Workspace de planejamento","Incluir destinos da minha lista",
                      "Continuar planejando","Sugerir dias")
            issues=[item for item in row["contrast"]["issues"]
                    if item["scope"]=="main" and
                    (item["text"].startswith(prefixes) or
                     (scenario.id=="overview" and
                      (item["text"].startswith("R$ ") or item["text"]=="·")))]
            # The same legacy white expander surface affects backup and
            # recovery controls in the sidebar outside the destination agenda.
            sidebar_prefixes=("Cópia e recuperação","Google Drive · detalhes",
                              "Fontes e ferramentas","Seus estudos e mudanças ficam",
                              "sem criptografia","Incluir estudos e propostas desta sessão",
                              "Este download não confirma salvamento","Arquivo .json exportado",
                              "Sem nuvem privada, baixe uma cópia")
            issues.extend(item for item in row["contrast"]["issues"]
                          if item["scope"]=="sidebar" and
                          item["text"].startswith(sidebar_prefixes))
            row["ux149_dark_contrast"]={"issues":issues}
            if issues:
                row["errors"].append("UX149 dark planning contrast: "+str(issues))
        row["navigation_steps"]=[list(step) for step in scenario.steps]
        g=row["diagnostics"]["geometry"]
        if g["scrollWidth"]>g["width"]+2: row["warnings"].append("Horizontal main overflow")
        main=page.get_by_test_id("stMain")
        top=main.evaluate("(el)=>el.getBoundingClientRect().top")
        header=page.get_by_test_id("stHeader")
        bottom=header.evaluate("(el)=>el.getBoundingClientRect().bottom") if header.count() else top
        overlap=max(0,bottom-top)
        row["header_overlap"]=overlap
        step=g["height"]-overlap-80
        if step<=100: raise RuntimeError("Insufficient visible viewport")
        row["tiles"]=[]
        for tile in range(80):
            main.evaluate("(el,y)=>{el.scrollTop=y}",tile*step)
            page.evaluate("new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))")
            pos=main.evaluate("(el)=>({top:el.scrollTop,height:el.clientHeight,total:el.scrollHeight})")
            name=f"screens/{scenario.id}/{tile+1:03d}.png"
            page.screenshot(path=output/name,animations="disabled",caret="hide")
            row["images"].append(name)
            row["tiles"].append(pos)
            if pos["top"]+pos["height"]>=pos["total"]-2: break
            if tile and pos["top"]<=row["tiles"][-2]["top"]:
                raise RuntimeError("Scrolling stopped before reaching page bottom")
        else: raise RuntimeError("Screenshot tile limit exceeded")
        settled(page)
        if scenario.id in {"compare-catalog","compare-suggestions","compare-dense-suggestions"}:
            verify_ux138b_selection(page)
        # Separate diagnostic evidence; never claim missing captures as success.
        try:
            ux147_baseline(page,scenario,output,row)
        except Exception as exc:
            row["ux147_baseline_error"]=str(exc)
            row["warnings"].append("UX147 baseline incomplete: "+str(exc))
            if scenario.id in {"simulations","simulations-custom","simulations-handoffs","quotes","destinations","destinations-review-agenda"}:
                row["errors"].append("UX147 navigation or geometry regression: "+str(exc))
    except Exception as exc:
        row["errors"].append(str(exc))
        row["failure_traceback"]=traceback.format_exc()
        try:
            name=f"screens/{scenario.id}/failure.png"
            page.screenshot(path=output/name,timeout=5000)
            row["images"].append(name)
        except Exception:
            row["warnings"].append("Failure screenshot unavailable")
    finally:
        row["blocked_resource_types"]=sorted(blocked)
        row["seconds"]=round(time.monotonic()-started,2)
        ctx.close()
    return row

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--profile",choices=PROFILES,default="desktop")
    parser.add_argument("--scenario",action="append",choices=[s.id for s in SCENARIOS])
    parser.add_argument("--priority-only",action="store_true")
    parser.add_argument("--area",choices=("all","Explorar","Planejar","Orçamento"),default="all")
    args=parser.parse_args()
    repo,out=args.repo.resolve(),args.output.resolve()
    out.mkdir(parents=True,exist_ok=True)
    require_isolation(repo)
    if out==repo or repo in out.parents:
        raise RuntimeError("Evidence output must be outside checkout")
    before=subprocess.check_output(["git","-C",str(repo),"status","--porcelain","--untracked-files=no"],text=True)
    if before: raise RuntimeError("QA requires clean tracked checkout")
    sys.path.insert(0,str(repo))
    from ux64_navigation_model import PUBLIC_TASKS
    public=inventory(PUBLIC_TASKS)
    selected=select_scenarios(args.profile,args.area,args.scenario,priority_only=args.priority_only)
    manifest={"sha":subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"],text=True).strip(),
        "profile":args.profile,"area":args.area,"public_inventory":public,"readability_contract":1,
        "requested_scenarios":args.scenario,"priority_only":args.priority_only,"expected":[s.id for s in selected],"cases":[],"errors":[],
        "limitations":["All external browser assets blocked, including map tiles, photos and remote fonts.",
                       "Fixtures contain synthetic session-only visits, never user-approved official plans.",
                       "Contrast audit covers solid DOM text, not images, gradients, canvas or full accessibility."]}
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch()
            manifest["browser"]=browser.version
            try:
                if args.profile=="desktop" and args.area in ("all","Planejar"):
                    manifest["readability_self_test"]=readability_self_test(browser)
                for fixture in FIXTURES:
                    group=[s for s in selected if s.fixture==fixture]
                    if not group: continue
                    with server(repo,out,PROFILES[args.profile][2],fixture) as url:
                        for scenario in group:
                            row=capture(browser,url,out,scenario,args.profile)
                            manifest["cases"].append(row)
                            print(scenario.id,"screens",len(row["images"]),"errors",len(row["errors"]),flush=True)
                            if row.get("failure_traceback"):
                                print(row["failure_traceback"],flush=True)
                            # Save incremental evidence for an interrupted job.
                            (out/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
                manifest["cases"].sort(key=lambda row: manifest["expected"].index(row["id"]))
            finally: browser.close()
        after=subprocess.check_output(["git","-C",str(repo),"status","--porcelain","--untracked-files=no"],text=True)
        if after!=before: manifest["errors"].append("Tracked checkout mutated")
    except Exception as exc:
        manifest["errors"].append(str(exc))
    finally:
        (out/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    return int(bool(manifest["errors"] or any(r["errors"] for r in manifest["cases"]) or len(manifest["cases"])!=len(selected)))

if __name__=="__main__":
    raise SystemExit(main())
