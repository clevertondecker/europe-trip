"""Compare complete, saved 18-destination workspace on frozen baseline and candidate."""
import argparse,json,subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from .capture import server
from .navigation import open_scenario,settled,close_mobile_sidebar
from .scenarios import SCENARIOS,PROFILES
from .agenda_composition import measure,tiles
from tools.visual_qa.contrast import evaluate_contrast

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--repo",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--sha",required=True)
    parser.add_argument("--profile",choices=PROFILES,required=True)
    args=parser.parse_args()
    repo,out=args.repo.resolve(),args.output.resolve()
    out.mkdir(parents=True,exist_ok=True)
    assert subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"],text=True).strip()==args.sha
    width,height,theme=PROFILES[args.profile]
    scenario=next(s for s in SCENARIOS if s.id=="destinations-review-agenda")
    with server(repo,out,theme,"ux154-workspace") as url,sync_playwright() as pw:
        browser=pw.chromium.launch()
        ctx=browser.new_context(viewport={"width":width,"height":height},color_scheme=theme,locale="pt-BR",service_workers="block")
        ctx.route("**/*",lambda route:route.continue_() if route.request.url.startswith(url+"/") else route.abort())
        page=ctx.new_page()
        page.set_default_timeout(30000)
        page.goto(url+"/",wait_until="domcontentloaded")
        expect(page.locator(".st-key-ux64_sidebar_nav_0").get_by_role("button")).to_have_count(1,timeout=120000)
        settled(page)
        open_scenario(page,scenario)
        # The sidebar remains the sole save owner. Native click may require
        # opening it on mobile; use the real sidebar toggle rather than JS.
        save=page.locator(".st-key-ux75_private_save_now").get_by_role("button")
        if not save.is_visible():
            page.get_by_test_id("stSidebarCollapsedControl").click()
        expect(save).to_be_visible()
        save.click()
        settled(page)
        close_mobile_sidebar(page)
        main=page.get_by_test_id("stMain")
        expect(main.get_by_text("Salvo em espaço privado",exact=False).first).to_be_visible()
        agenda=main.locator('[class*="st-key-flow_review_agenda_"]')
        expect(agenda).to_have_count(2)
        initial=main.locator(".ux147-agenda-name").count()
        more=main.get_by_role("button",name=__import__("re").compile(r"^Mostrar mais \d+ destinos$"))
        while more.count():
            more.first.click()
            settled(page)
        expect(main.locator(".ux147-agenda-name")).to_have_count(18)
        main.evaluate("el=>el.scrollTop=0")
        page.screenshot(path=out/"top.png",animations="disabled")
        proof={"sha":args.sha,"profile":args.profile,"initial_count":initial,
               "saved":True,"complete":measure(page),
               "surface":main.evaluate("""el=>{
                const s=el.querySelector('.st-key-ux147_destinations_surface');
                const a=el.querySelector('[class*="st-key-flow_review_agenda_"]');
                return {width:s.getBoundingClientRect().width,first:a.getBoundingClientRect().top-el.getBoundingClientRect().top+el.scrollTop,total:el.scrollHeight,overflow:el.scrollWidth-el.clientWidth};
               }"""),
               "contrast":evaluate_contrast(page,root_selector=".st-key-ux147_destinations_surface")}
        proof["tiles"]=tiles(page,out,"complete")
        (out/"proof.json").write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding="utf-8")
        browser.close()

if __name__=="__main__":
    main()
