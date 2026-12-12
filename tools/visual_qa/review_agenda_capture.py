"""Paired UX139 captures from the real app; run inside QA network isolation."""
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from tools.visual_qa.global_qa.capture import server
from tools.visual_qa.global_qa.navigation import open_scenario, settled, close_mobile_sidebar
from tools.visual_qa.global_qa.scenarios import Scenario

def run(repo,output,width,height,theme,phase):
    output.mkdir(parents=True,exist_ok=True)
    scenario=Scenario("review-agenda","Planejar","Meus destinos","Revisar e salvar meu rascunho",fixture="review")
    with server(repo,output,theme,"review") as url, sync_playwright() as p:
        browser=p.chromium.launch()
        context=browser.new_context(viewport={"width":width,"height":height},
                    device_scale_factor=1,color_scheme=theme,locale="pt-BR",service_workers="block")
        context.route("**/*",lambda route:route.continue_() if route.request.url.startswith(url+"/") else route.abort())
        page=context.new_page()
        page.set_default_timeout(60_000)
        page.goto(url,wait_until="domcontentloaded")
        expect(page.locator(".st-key-ux64_sidebar_nav_0 button")).to_have_count(1,timeout=120_000)
        settled(page)
        open_scenario(page,scenario)
        close_mobile_sidebar(page)
        page.evaluate("async () => {await document.fonts.ready}")
        main=page.get_by_test_id("stMain")
        heading=main.get_by_text("Revisar e salvar meu rascunho",exact=True)
        heading.scroll_into_view_if_needed()
        page.screenshot(path=output/"review.png",animations="disabled")
        prefix="flow_review_line_" if phase=="after" else "flow_workspace_card_"
        rows={key:page.locator(".st-key-"+prefix+"italy_"+key) for key in ("amalfi","minori","maiori")}
        for row in rows.values():
            expect(row).to_be_visible()
        rows["amalfi"].scroll_into_view_if_needed()
        page.screenshot(path=output/"coast.png",animations="disabled")
        boxes={key:row.bounding_box() for key,row in rows.items()}
        result={"phase":phase,"width":width,"height":height,"theme":theme,"boxes":boxes}
        if phase=="after":
            for key,label in (("amalfi","17 set"),("minori","18 set"),("maiori","Flexível")):
                expect(rows[key].get_by_text(label,exact=True)).to_be_visible()
            assert boxes["amalfi"]["y"]<boxes["minori"]["y"]<boxes["maiori"]["y"],boxes
            result["coast_span"]=boxes["maiori"]["y"]+boxes["maiori"]["height"]-boxes["amalfi"]["y"]
            for row in rows.values():
                assert row.evaluate("(el)=>el.scrollWidth <= el.clientWidth+2"),"Row overflows"
                button=row.get_by_role("button",name="Ajustar dia" if row!=rows["maiori"] else "Definir dia")
                expect(button).to_be_visible()
            # Real edit and cancel via the native details popover.
            rows["amalfi"].get_by_role("button",name="Detalhes").click()
            page.get_by_role("button",name="Editar passeio",exact=True).filter(visible=True).click()
            settled(page)
            expect(page.locator(".st-key-flow_workspace_cancel_italy_amalfi button")).to_be_visible()
            page.locator(".st-key-flow_workspace_cancel_italy_amalfi button").click()
            settled(page)
            expect(rows["amalfi"].get_by_text("17 set",exact=True)).to_be_visible()
        (output/"geometry.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
        browser.close()

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--repo",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--width",type=int,required=True)
    parser.add_argument("--height",type=int,required=True)
    parser.add_argument("--theme",choices=["light","dark"],required=True)
    parser.add_argument("--phase",choices=["before","after"],required=True)
    args=parser.parse_args()
    run(args.repo,args.output,args.width,args.height,args.theme,args.phase)
