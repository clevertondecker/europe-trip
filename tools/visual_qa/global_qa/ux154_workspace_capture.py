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
        close_mobile_sidebar(page)
        main=page.get_by_test_id("stMain")
        agenda=main.locator('[class*="st-key-flow_review_agenda_"]')
        expect(agenda).to_have_count(2)
        initial=main.locator(".ux147-agenda-name").count()
        more=main.get_by_role("button",name=__import__("re").compile(r"^Mostrar mais \d+ destinos$"))
        for _ in range(5):
            if not more.count():
                break
            more.first.click()
            settled(page)
        expect(more).to_have_count(0)
        expect(main.locator(".ux147-agenda-name")).to_have_count(18)
        # Save only after expansion, and verify the actual displayed status.
        # Playwright's is_visible also returns true for an offscreen sidebar.
        if width<600:
            intersects="""() => {
                const side=document.querySelector('[data-testid="stSidebar"]');
                if(!side) return false;
                const r=side.getBoundingClientRect();
                return r.width>2 && r.right>2 && r.left<innerWidth-2;
            }"""
            if not page.evaluate(intersects):
                opener=page.locator('[data-testid="stSidebarCollapsedControl"],[data-testid="stExpandSidebarButton"],[data-testid="collapsedControl"]').filter(visible=True)
                expect(opener.first).to_be_visible()
                opener.first.click()
                page.wait_for_function(intersects)
        save=page.locator(".st-key-ux75_private_save_now").get_by_role("button")
        expect(save).to_be_visible()
        save.click()
        settled(page)
        confirmed=page.get_by_test_id("stSidebar").get_by_text("Tudo salvo · confirmado pelo servidor",exact=True)
        expect(confirmed).to_be_visible(timeout=30000)
        expect(save).to_have_count(0)
        close_mobile_sidebar(page)
        header=main.locator(".journey-header")
        expect(header).to_contain_text("Salvo em espaço privado")
        expect(header).to_contain_text("Tudo salvo · confirmado pelo servidor")
        expect(header).not_to_contain_text("Nuvem privada indisponível")
        expect(main.locator(".ux147-agenda-name")).to_have_count(18)
        main.evaluate("el=>el.scrollTop=0")
        page.screenshot(path=out/"top.png",animations="disabled")
        proof={"sha":args.sha,"profile":args.profile,"initial_count":initial,
               "saved":True,"saved_header":header.inner_text(),"complete":measure(page),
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
