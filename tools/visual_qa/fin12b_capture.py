"""FIN12B browser gate: real planning review, public synthetic fixture only."""
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from tools.visual_qa.review_agenda_capture import server
from tools.visual_qa.global_qa.navigation import open_scenario, settled, close_mobile_sidebar
from tools.visual_qa.global_qa.scenarios import Scenario


def run(repo,out,width,height,phase):
    out.mkdir(parents=True,exist_ok=True)
    # UX154 intentionally removed the old review heading from the full workspace.
    # Wait for the actual editable synthetic visit, not a retired copy string.
    scenario=Scenario("review-agenda","Planejar","Meus destinos","",fixture="review",
        marker_css=".st-key-flow_review_line_italy_amalfi")
    with server(repo,out,"light") as url, sync_playwright() as pw:
        browser=pw.chromium.launch()
        context=browser.new_context(viewport={"width":width,"height":height},
            device_scale_factor=1,locale="pt-BR",service_workers="block")
        context.route("**/*",lambda route:route.continue_() if route.request.url.startswith(url+"/") else route.abort())
        page=context.new_page()
        page.set_default_timeout(120_000)
        page.goto(url+"/",wait_until="domcontentloaded")
        expect(page.locator(".st-key-ux64_sidebar_nav_0")).to_be_visible(timeout=120_000)
        settled(page)
        open_scenario(page,scenario)
        close_mobile_sidebar(page)
        row=page.locator(".st-key-flow_review_line_italy_amalfi")
        expect(row).to_be_visible()
        row.get_by_role("button",name="Detalhes",exact=True).click()
        page.get_by_role("button",name="Editar passeio",exact=True).filter(visible=True).click()
        settled(page)
        page.locator(".st-key-flow_remove_open_italy_amalfi").get_by_role("button").click()
        settled(page)
        entry=page.locator(".st-key-flow_remove_confirm_italy_amalfi").get_by_role("button")
        expect(entry).to_be_visible()
        # Preserve the original first-stage cancellation gate as well.
        page.locator(".st-key-flow_remove_cancel_italy_amalfi").get_by_role("button").click()
        settled(page)
        expect(row).to_be_visible()
        expect(entry).to_have_count(0)
        page.locator(".st-key-flow_remove_open_italy_amalfi").get_by_role("button").click()
        settled(page)
        expect(entry).to_be_visible()
        # Both checkouts already contain FIN12B. Compare the same review state
        # and exercise the same cancel/confirm contract on both.
        entry.click()
        settled(page)
        panel=page.locator(".st-key-fin12b_review_flow_remove_confirm_italy_amalfi")
        expect(panel).to_be_visible()
        expect(row).to_be_visible()
        expect(panel.get_by_text("Antes",exact=True)).to_be_visible()
        expect(panel.get_by_text("Depois",exact=True)).to_be_visible()
        panel.scroll_into_view_if_needed()
        page.screenshot(path=out/"review.png",animations="disabled")
        assert panel.evaluate("el=>el.scrollWidth<=el.clientWidth+2"),"Financial review overflows"
        result={"phase":phase,"viewport":[width,height],"panel":panel.bounding_box(),"preview_preserved":True,"initial_cancel_preserved":True}
        page.locator(".st-key-fin12b_cancel_flow_remove_confirm_italy_amalfi").get_by_role("button").click()
        settled(page)
        expect(row).to_be_visible()
        expect(panel).to_have_count(0)
        result["cancel_preserved"]=True
        entry.click()
        settled(page)
        expect(panel).to_be_visible()
        page.locator(".st-key-fin12b_confirm_flow_remove_confirm_italy_amalfi").get_by_role("button").click()
        settled(page)
        expect(row).to_have_count(0)
        result["confirmed_removed"]=True
        page.screenshot(path=out/"confirmed.png",animations="disabled")
        expect(page.get_by_test_id("stException")).to_have_count(0)
        (out/"result.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
        browser.close()


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--repo",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--width",type=int,required=True)
    p.add_argument("--height",type=int,required=True)
    p.add_argument("--phase",choices=["before","after"],required=True)
    a=p.parse_args()
    run(a.repo,a.output,a.width,a.height,a.phase)
