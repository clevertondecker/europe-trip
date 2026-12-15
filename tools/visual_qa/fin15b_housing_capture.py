"""Loopback-only browser snapshots of three real housing renderers."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.request
from playwright.sync_api import sync_playwright, expect
from capture import free_port

@contextmanager
def server(repo, output):
    port=free_port()
    url=f"http://127.0.0.1:{port}"
    env={**os.environ,"FIN15B_QA_REPO":str(repo),"STREAMLIT_BROWSER_GATHER_USAGE_STATS":"false"}
    env.pop("GOOGLE_APPLICATION_CREDENTIALS",None)
    fixture=Path(__file__).with_name("fin15b_housing_fixture.py")
    with (output/"server.log").open("w",encoding="utf-8") as log:
        p=subprocess.Popen([sys.executable,"-m","streamlit","run",str(fixture),
                            "--server.headless=true","--server.address=127.0.0.1",
                            f"--server.port={port}","--server.fileWatcherType=none"],
                           env=env,cwd=repo,stdout=log,stderr=subprocess.STDOUT)
        try:
            deadline=time.monotonic()+90
            while time.monotonic()<deadline:
                if p.poll() is not None: raise RuntimeError("Streamlit exited")
                try:
                    with urllib.request.urlopen(url+"/_stcore/health",timeout=2) as r:
                        if r.status==200: break
                except OSError: time.sleep(.25)
            else: raise RuntimeError("Streamlit did not start")
            yield url
        finally:
            p.terminate()
            try: p.wait(timeout=10)
            except subprocess.TimeoutExpired: p.kill();p.wait()

def run(repo,out,phase):
    out.mkdir(parents=True,exist_ok=True)
    reports=[]
    with server(repo,out) as url,sync_playwright() as pw:
        browser=pw.chromium.launch()
        try:
            for width,height in ((1440,900),(390,844)):
                for case in ("catalog","quotes","candidates","italy"):
                    page=browser.new_page(viewport={"width":width,"height":height},
                                          locale="pt-BR",reduced_motion="reduce")
                    page.set_default_timeout(120_000)
                    errors=[]
                    page.on("pageerror",lambda e:errors.append(str(e)))
                    page.route("**/*",lambda route:route.continue_() if route.request.url.startswith(url+"/") else route.abort())
                    result={"phase":phase,"case":case,"viewport":[width,height]}
                    try:
                        page.goto(url+"/?case="+case,wait_until="domcontentloaded")
                        expect(page.get_by_test_id("stApp")).to_have_attribute("data-test-script-state","notRunning")
                        expect(page.get_by_test_id("stException")).to_have_count(0)
                        if case=="catalog":
                            title=page.get_by_text("Totais publicados para estas datas · referência de pesquisa",exact=True) if phase=="after" else page.get_by_text("Quanto reservar para hospedagem?",exact=True)
                            expect(title).to_be_visible()
                            title.scroll_into_view_if_needed()
                        elif case=="quotes":
                            title=page.get_by_text("Total publicado da estadia (não adotável)",exact=False).first
                            expect(title).to_be_visible()
                            title.scroll_into_view_if_needed()
                            expect(page.get_by_text("Evasion Mulhousienne",exact=False).first).to_be_visible()
                        elif case=="italy":
                            page.get_by_text("Comparar hospedagens e personalizar custos",exact=True).click()
                            title=page.get_by_text("Totais publicados para estas datas · casal",exact=True) if phase=="after" else page.get_by_text("Referências disponíveis · 8 noite(s)",exact=True)
                            expect(title).to_be_visible()
                            title.scroll_into_view_if_needed()
                            # Collapsed expanders may retain a hidden dataframe. Wait for
                            # the first visible grid in this section to paint, not just the title.
                            canvases=page.locator('[data-testid="stDataFrame"]:visible canvas')
                            expect(canvases.first).to_be_visible()
                            page.wait_for_function("""() => Array.from(document.querySelectorAll('[data-testid="stDataFrame"] canvas')).some(c => { const r=c.getBoundingClientRect(); return r.width>0 && r.height>0; })""")
                            page.wait_for_timeout(750)
                        else:
                            title=page.get_by_text("Moradia nas candidatas · referências de pesquisa",exact=True) if phase=="after" else page.get_by_text("Bate-voltas e Paris",exact=True)
                            expect(title).to_be_visible()
                            title.scroll_into_view_if_needed()
                            if phase=="after":
                                expect(page.get_by_text("Le Rohan",exact=True)).to_be_visible()
                                expect(page.get_by_text("Au Pied des Cigognes",exact=True)).to_be_visible()
                        page.screenshot(path=out/f"{case}-{width}.png",animations="disabled")
                        geom=page.evaluate("() => ({width:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth})")
                        if geom["scroll"]>geom["width"]+2: raise RuntimeError("Page overflow")
                        if errors: raise RuntimeError(str(errors))
                        result.update(status="passed",geometry=geom)
                    except Exception as exc:
                        page.screenshot(path=out/f"failure-{case}-{width}.png",animations="disabled")
                        result.update(status="failed",error=str(exc))
                    finally:
                        reports.append(result);page.close()
        finally: browser.close()
    (out/"report.json").write_text(json.dumps(reports,ensure_ascii=False,indent=2),encoding="utf-8")
    if any(r["status"]!="passed" for r in reports): raise RuntimeError(str(reports))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--phase",choices=["before","after"],required=True)
    a=p.parse_args()
    run(a.repo.resolve(),a.output.resolve(),a.phase)
