"""UX148: compare complete agenda composition with synthetic data only."""
from __future__ import annotations

import argparse
from dataclasses import replace
from datetime import date, timedelta
import json
from pathlib import Path
import subprocess

from .fixtures import build_fixture

FIXTURE = "agenda-composition"


def composition_fixture():
    """Seven Italian visits, long experiences, and a paginated European stage."""
    from attractions_model import load_attractions
    from itinerary_flow_model import get_choice, upsert_choice, schedule_italy_day, selected_rows, FRANCE_STAGE
    from trip_plan_model import validate_plan
    from ux48_weekend_groups_model import empty_groups, eligible_weekends, create_group, validate_groups

    plan, wishes = build_fixture("review-agenda")
    plan = {**plan, "plan_id": "trip-qa02-agenda-composition", "italy_days": 15, "total_days": 65}
    catalog = load_attractions()
    departure = date.fromisoformat(plan["departure_date"])
    italian = ("rome", "amalfi", "minori", "positano", "capri", "ravello", "maiori")
    for index, name in enumerate(italian):
        key = "italy_" + name
        choice = get_choice(catalog, key)
        plan = upsert_choice(plan, catalog, key,
                             [a["id"] for a in choice["attractions"][:5 if index == 0 else 2]],
                             "Durante Roma" if index == 0 else "Durante a Costa Amalfitana")
        day = (departure + timedelta(days=index + 4)).isoformat() if 1 <= index <= 5 else None
        plan = schedule_italy_day(plan, catalog, key, day)
    validate_plan(plan)
    european = [row["id"] for row in selected_rows(plan, catalog) if row["stage"] == FRANCE_STAGE]
    assert len(european) > 8
    groups = empty_groups(plan)
    ids = european[:2]
    start = next(row["start"] for row in eligible_weekends(groups, plan, catalog, destinations=ids, nights=1)
                 if row["eligible"])
    groups = create_group(groups, plan, catalog, name="Viagem de fim de semana · QA",
                          destinations=ids, start_date=start, nights=1)
    groups["groups"][0]["id"] = "weekend-qa148-composition"
    return plan, wishes, validate_groups(groups, plan, catalog)


def measure(page):
    """Measure actual boxes and CSS of all rows, not just the first row."""
    return page.get_by_test_id("stMain").evaluate("""main => {
        const box = el => {
            if (!el) throw new Error('Missing agenda geometry element');
            const r = el.getBoundingClientRect(), c = getComputedStyle(el);
            return {x:r.x,y:r.y,w:r.width,h:r.height,right:r.right,bottom:r.bottom,
                    text:el.innerText, maxWidth:c.maxWidth, paddingBottom:c.paddingBottom,
                    borderBottom:c.borderBottomWidth, fontSize:c.fontSize, color:c.color,
                    background:c.backgroundColor, scrollWidth:el.scrollWidth, clientWidth:el.clientWidth};
        };
        const agenda = [...main.querySelectorAll('[class*="st-key-flow_review_agenda_"]')];
        return {main:box(main), agendas:agenda.map(a=>{
            const chain=(el,stop)=>{
                const result=[];
                for(let p=el;p && p!==stop;p=p.parentElement){
                    const c=getComputedStyle(p),r=p.getBoundingClientRect();
                    result.push({tag:p.tagName,testid:p.dataset.testid||"",className:p.className,
                        y:r.y,h:r.height,display:c.display,marginTop:c.marginTop,
                        marginBottom:c.marginBottom,height:c.height,minHeight:c.minHeight,
                        flexShrink:c.flexShrink,flexBasis:c.flexBasis,paddingBottom:c.paddingBottom,
                        overflow:c.overflow,position:c.position});
                }
                return result;
            };
            const rows=[...a.querySelectorAll('[class*="st-key-flow_review_line_"]')].map(r=>{
                const controls=[...r.querySelectorAll('[class*="st-key-flow_review_actions_"] button')]
                    .filter(e=>e.getClientRects().length && !e.closest('[data-testid="stPopoverBody"]'));
                if(controls.length!==2) throw new Error('Expected two visible agenda actions');
                return {line:box(r),day:box(r.querySelector('.ux147-agenda-day')),
                    name:box(r.querySelector('.ux147-agenda-name')),
                    dateAction:box(controls[0]),details:box(controls[1]),
                    experiences:box(r.querySelector('[class*="st-key-flow_review_experiences_"]')),
                    experienceText:box(r.querySelector('[class*="st-key-flow_review_experiences_"] [data-testid="stMarkdownContainer"] p')),
                    nameAncestors:chain(r.querySelector('.ux147-agenda-name'),r),
                    experienceAncestors:chain(r.querySelector('[class*="st-key-flow_review_experiences_"] [data-testid="stMarkdownContainer"] p'),r)};
            });
            const spread=k=>Math.max(...rows.map(r=>r[k].x))-Math.min(...rows.map(r=>r[k].x));
            return {agenda:box(a),wrapper:box(a.parentElement),
                    groups:[...a.querySelectorAll('.ux147-agenda-period')].map(box),
                    rows, dateActionSpread:rows.length?spread('dateAction'):null,
                    detailsSpread:rows.length?spread('details'):null,
                    minExperienceGap:rows.length?Math.min(...rows.map(r=>r.line.bottom-r.experiences.bottom)):null,
                    minExperienceTextGap:rows.length?Math.min(...rows.map(r=>r.line.bottom-r.experienceText.bottom)):null};
        })};
    }""")


def tiles(page, out, label):
    """Viewport tiles spanning both entire agendas, preserving real layout."""
    main = page.get_by_test_id("stMain")
    agenda = main.locator('[class*="st-key-flow_review_agenda_"]')
    agenda.first.scroll_into_view_if_needed()
    main.evaluate("""el=>{
        const a=el.querySelector('[class*="st-key-flow_review_agenda_"]');
        el.scrollTop+=a.getBoundingClientRect().top-el.getBoundingClientRect().top-90;
    }""")
    files = []
    for i in range(40):
        page.evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
        name = f"{label}-{i+1:02d}.png"
        page.screenshot(path=out/name, animations="disabled", caret="hide")
        files.append(name)
        position = main.evaluate("""el=>{
            const a=[...el.querySelectorAll('[class*="st-key-flow_review_agenda_"]')].at(-1);
            return {top:el.scrollTop,bottom:el.getBoundingClientRect().bottom,
                    end:a.getBoundingClientRect().bottom,h:el.clientHeight};
        }""")
        if position["end"] <= position["bottom"]+2:
            return files
        main.evaluate("(el,y)=>{el.scrollTop=y}", position["top"]+position["h"]-120)
        if main.evaluate("el=>el.scrollTop") <= position["top"]+1:
            raise AssertionError("Stopped scrolling before end of agenda")
    raise AssertionError("Agenda tile limit reached")


def main():
    from playwright.sync_api import sync_playwright, expect
    from .capture import server
    from .navigation import open_scenario, settled, close_mobile_sidebar
    from .scenarios import SCENARIOS

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--sha", required=True)
    parser.add_argument("--width", type=int, required=True)
    parser.add_argument("--height", type=int, required=True)
    parser.add_argument("--theme", choices=("light","dark"), required=True)
    args = parser.parse_args()
    repo, out = args.repo.resolve(), args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    assert subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"],text=True).strip() == args.sha
    scenario = replace(next(s for s in SCENARIOS if s.id == "destinations-review-agenda"), fixture=FIXTURE)
    proof = {"sha":args.sha,"fixture":FIXTURE,"viewport":[args.width,args.height],"theme":args.theme}
    with sync_playwright() as pw, server(repo,out,args.theme,FIXTURE) as url:
        browser = pw.chromium.launch()
        try:
            ctx = browser.new_context(viewport={"width":args.width,"height":args.height},
                                      color_scheme=args.theme,locale="pt-BR",service_workers="block")
            ctx.route("**/*", lambda route: route.continue_() if route.request.url.startswith(url+"/") else route.abort())
            page = ctx.new_page()
            page.set_default_timeout(30000)
            page.goto(url+"/?qa02_bases=2",wait_until="domcontentloaded")
            expect(page.locator(".st-key-ux64_sidebar_nav_0").get_by_role("button")).to_have_count(1,timeout=120000)
            settled(page)
            open_scenario(page,scenario)
            close_mobile_sidebar(page)
            agenda = page.get_by_test_id("stMain").locator('[class*="st-key-flow_review_agenda_"]')
            expect(agenda).to_have_count(2)
            expect(agenda.first.locator(".ux147-agenda-name")).to_have_count(7)
            expect(agenda.last.locator(".ux147-agenda-name")).to_have_count(8)
            proof["initial"] = measure(page)
            proof["initial_tiles"] = tiles(page,out,"initial")
            more = page.get_by_role("button",name="Mostrar mais 2 destinos",exact=True)
            more.click()
            settled(page)
            expect(agenda.last.locator(".ux147-agenda-name")).to_have_count(10)
            proof["expanded"] = measure(page)
            proof["expanded_tiles"] = tiles(page,out,"expanded")
            def save_proof():
                (out/"proof.json").write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding="utf-8")
            save_proof()
            from tools.visual_qa.contrast import evaluate_contrast
            proof["contrast"] = evaluate_contrast(page,root_selector='[class*="st-key-flow_review_agenda_"]')
            # Exercise the long-name row using the native keyboard controls,
            # then verify that the original date and outing sequence survive.
            names = agenda.last.locator(".ux147-agenda-name").all_inner_texts()
            search = page.get_by_role("textbox",name="Buscar destino nesta etapa")
            search.fill(names[-1])
            search.press("Enter")
            settled(page)
            expect(agenda.last.locator(".ux147-agenda-name")).to_have_count(1,timeout=15000)
            expect(agenda.last.locator(".ux147-agenda-name")).to_have_text(names[-1])
            details = agenda.last.get_by_role("button",name="Detalhes",exact=True)
            details.scroll_into_view_if_needed()
            details.focus()
            expect(details).to_be_focused()
            page.keyboard.press("Shift")
            proof["focus"] = details.evaluate("""e=>({focused:e===document.activeElement,
                focusVisible:e.matches(':focus-visible'),outline:getComputedStyle(e).outline,
                boxShadow:getComputedStyle(e).boxShadow})""")
            page.screenshot(path=out/"details-focus.png",animations="disabled")
            details.press("Enter")
            edit = page.get_by_role("button",name="Editar passeio",exact=True).filter(visible=True)
            expect(edit).to_be_visible()
            page.screenshot(path=out/"details-open.png",animations="disabled")
            edit.click()
            settled(page)
            cancel = page.get_by_role("button",name="Cancelar edição",exact=True)
            expect(cancel).to_be_visible()
            cancel.scroll_into_view_if_needed()
            page.screenshot(path=out/"editor-open.png",animations="disabled")
            cancel.click()
            settled(page)
            expect(cancel).to_have_count(0)
            search.fill("")
            search.press("Enter")
            settled(page)
            expect(agenda.last.locator(".ux147-agenda-name")).to_have_count(len(names),timeout=15000)
            expect(agenda.last.locator(".ux147-agenda-name")).to_have_text(names)
            proof["after_editor"] = measure(page)
            proof["tasks"] = {"search":names[-1],"editor_cancelled":True,"order_preserved":True}
            (out/"proof.json").write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding="utf-8")
            print(json.dumps({"sha":args.sha,"viewport":proof["viewport"],
                  "stages":[{k:a[k] for k in ("dateActionSpread","detailsSpread","minExperienceGap")}
                            for a in proof["expanded"]["agendas"]]},ensure_ascii=False),flush=True)
        finally:
            browser.close()


if __name__ == "__main__":
    main()
