"""Paired UX139 captures from the real app; run inside QA network isolation."""
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
import contextlib
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from tools.visual_qa.global_qa.isolation import require_isolation, app_environment
from tools.visual_qa.contrast import evaluate_contrast
from tools.visual_qa.global_qa.navigation import open_scenario, settled, close_mobile_sidebar
from tools.visual_qa.global_qa.scenarios import Scenario

@contextlib.contextmanager
def server(repo, output, theme):
    require_isolation(repo)
    with tempfile.TemporaryDirectory(prefix="qa02-home-") as tmp:
        home=Path(tmp)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0))
            port=sock.getsockname()[1]
        cmd=[sys.executable,"-m","streamlit","run",str(repo/"tools/visual_qa/review_agenda_entry.py"),
             "--server.headless=true","--server.address=127.0.0.1",f"--server.port={port}",
             "--server.fileWatcherType=none"]
        if theme=="dark":
            cmd+=["--theme.base=dark","--theme.backgroundColor=#101820",
                  "--theme.secondaryBackgroundColor=#202c36","--theme.textColor=#e6edf3",
                  "--theme.primaryColor=#74b9d6"]
        with (output/("server-"+theme+".log")).open("w",encoding="utf-8") as log:
            env=app_environment(home,repo,output)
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

def run(repo,output,width,height,theme,phase):
    output.mkdir(parents=True,exist_ok=True)
    scenario=Scenario("review-agenda","Planejar","Meus destinos","Revisar e salvar meu rascunho",fixture="review")
    with server(repo,output,theme) as url, sync_playwright() as p:
        browser=p.chromium.launch()
        context=browser.new_context(viewport={"width":width,"height":height},
                    device_scale_factor=1,color_scheme=theme,locale="pt-BR",service_workers="block")
        context.route("**/*",lambda route:route.continue_() if route.request.url.startswith(url+"/") else route.abort())
        page=context.new_page()
        page.set_default_timeout(60_000)
        page.goto(url+"/",wait_until="domcontentloaded")
        try:
            expect(page.locator(".st-key-ux64_sidebar_nav_0").get_by_role("button")).to_have_count(1,timeout=120_000)
        except Exception:
            page.screenshot(path=output/"startup-failure.png")
            print((output/("server-"+theme+".log")).read_text(encoding="utf-8",errors="replace"))
            raise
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
        rows["amalfi"].evaluate("""el=>{el.scrollIntoView({block:"start"}); const main=el.closest(\x27[data-testid="stMain"]\x27); if(main) main.scrollTop-=112;}""")
        page.evaluate("new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))")
        page.screenshot(path=output/"coast.png",animations="disabled")
        boxes={key:row.bounding_box() for key,row in rows.items()}
        result={"phase":phase,"width":width,"height":height,"theme":theme,"boxes":boxes}
        (output/"geometry.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
        if phase=="after":
            for key,label in (("amalfi","17 set"),("minori","18 set"),("maiori","Flexível")):
                expect(rows[key].get_by_text(label,exact=True)).to_be_visible()
            assert boxes["amalfi"]["y"]<boxes["minori"]["y"]<boxes["maiori"]["y"],boxes
            result["coast_span"]=boxes["maiori"]["y"]+boxes["maiori"]["height"]-boxes["amalfi"]["y"]
            main_box=main.bounding_box()
            header=page.get_by_test_id("stHeader").bounding_box()
            assert boxes["amalfi"]["y"]>=max(main_box["y"],header["y"]+header["height"])-2,boxes
            assert boxes["maiori"]["y"]+boxes["maiori"]["height"]<=main_box["y"]+main_box["height"]+2,boxes
            for key,row in rows.items():
                assert row.evaluate("(el)=>el.scrollWidth <= el.clientWidth+2"),"Row overflows"
                button=row.get_by_role("button",name="Definir dia" if key=="maiori" else "Ajustar dia")
                expect(button).to_be_visible()
                name=row.locator(".st-key-flow_review_name_italy_"+key).bounding_box()
                action=button.bounding_box()
                if width>=600:
                    assert abs(action["y"]+action["height"]/2-name["y"]-name["height"]/2)<=24,(key,name,action)
                    assert -2<=action["x"]-name["x"]-name["width"]<=32,(key,name,action)
                else:
                    assert action["height"]>=43 and action["width"]>=43,(key,action)
                assert row.evaluate("""el=>[...el.querySelectorAll('button,p')].filter(x=>x.getClientRects().length).every(x=>x.scrollWidth<=x.clientWidth+2)"""),"Clipped control or text"
                # Check the rendered text rectangles, not the nominal widget
                # size: a previous capture showed the divider crossing text.
                assert row.evaluate("""el=>{
                    const bottom=el.getBoundingClientRect().bottom;
                    const texts=[...el.querySelectorAll('p,strong,button')].filter(x=>x.getClientRects().length);
                    return texts.every(x=>{
                        const range=document.createRange();
                        range.selectNodeContents(x);
                        return range.getBoundingClientRect().bottom<=bottom-2;
                    });
                }"""),"Text crosses the row divider"
            contrast=evaluate_contrast(page,root_selector='[class*="st-key-flow_review_line_"]')
            result["contrast"]=contrast
            (output/"geometry.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
            assert contrast["measured"] and not contrast["issues"],contrast
            # Real edit and cancel via the native details popover.
            rows["amalfi"].get_by_role("button",name="Detalhes",exact=True).click()
            page.get_by_role("button",name="Editar passeio",exact=True).filter(visible=True).click()
            settled(page)
            cancel=page.locator(".st-key-flow_workspace_cancel_italy_amalfi").get_by_role("button",name="Cancelar edição",exact=True)
            expect(cancel).to_have_count(1)
            expect(cancel).to_be_visible()
            cancel.click()
            settled(page)
            expect(rows["amalfi"].get_by_text("17 set",exact=True)).to_be_visible()
            rows["amalfi"].get_by_role("button",name="Ajustar dia",exact=True).click()
            settled(page)
            expect(page.locator(".st-key-ux129_focused_italy_amalfi")).to_be_visible()
            save_date=page.locator(".st-key-flow_organize_save_date").get_by_role("button",name="Definir data",exact=True)
            expect(save_date).to_have_count(1)
            expect(save_date).to_be_visible()
            # Streamlit sanitizes non-ASCII widget keys and may use segmented
            # date fields instead of a single input. Locate the native widget
            # by its stable test ID and actual user-facing label.
            editor=page.locator(".st-key-ux129_focused_italy_amalfi")
            date_widget=editor.get_by_test_id("stDateInput").filter(has=page.get_by_text("Data proposta",exact=True))
            expect(date_widget).to_have_count(1)
            expect(date_widget).to_be_visible()
            back=page.locator(".st-key-flow_journey_skip_dates").get_by_role("button",name="Revisar e salvar sem definir outras datas",exact=True)
            expect(back).to_have_count(1)
            back.click()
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
