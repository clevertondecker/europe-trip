"""Browser QA for the explicit BASE04B consultation, using existing fixture."""
import argparse
import json
from pathlib import Path
import sys
import time
from playwright.sync_api import sync_playwright, expect
from capture import server

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from tools.visual_qa.global_qa.journey import choose


def run(repo,out):
    out.mkdir(parents=True,exist_ok=True)
    report=[]
    with sync_playwright() as pw, server(repo,out,"light") as url:
        browser=pw.chromium.launch()
        try:
            for width,height in ((1440,900),(390,844)):
                page=browser.new_page(viewport={"width":width,"height":height},
                    locale="pt-BR",reduced_motion="reduce")
                errors=[]
                page.on("pageerror",lambda error:errors.append(str(error)))
                page.route("**/*",lambda route:route.continue_() if route.request.url.startswith(url+"/") else route.abort())
                page.set_default_timeout(120000)
                def settled():
                    expect(page.get_by_test_id("stApp")).to_have_attribute("data-test-script-state","notRunning")
                    expect(page.get_by_test_id("stException")).to_have_count(0)
                    if errors:
                        raise RuntimeError(str(errors))
                def checkpoint(after=0):
                    path=out/f"discovery-{width}.json"
                    deadline=time.monotonic()+30
                    while time.monotonic()<deadline:
                        try:
                            data=json.loads(path.read_text(encoding="utf-8"))
                            if data["sequence"]>after:
                                return data
                        except (OSError,ValueError):
                            pass
                        time.sleep(.1)
                    raise AssertionError("Missing canonical state checkpoint")
                try:
                    page.goto(url+f"/?case=discovery&sidebar=collapsed&qa_run={width}",wait_until="domcontentloaded")
                    page.get_by_role("button",name="Confirmar destinos e analisar",exact=True).click()
                    action=page.get_by_role("button",name="Comparar novas candidatas da Alsácia",exact=True)
                    expect(action).to_be_visible();settled()
                    first=checkpoint()
                    action.click()
                    control=page.locator(".st-key-base04b_research_bases")
                    expect(control).to_be_visible();settled()
                    choose(page,control,"Colmar")
                    choose(page,control,"Benfeld · candidata")
                    control.get_by_role("combobox").press("Escape")
                    settled()
                    expect(control.get_by_role("combobox")).to_have_attribute("aria-expanded","false")
                    expect(page.get_by_text("Serviços diretos corroborados na data selecionada",exact=True)).to_be_visible()
                    expect(page.get_by_text("Faixas acumuladas por trecho:",exact=False).first).to_be_visible()
                    expect(page.get_by_text("≤90:",exact=False).first).to_be_visible()
                    expect(page.get_by_text("Próxima ação · revisar a cidade-base",exact=True)).to_have_count(0)
                    geom=page.evaluate("() => ({width:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth})")
                    if geom["scroll"]>geom["width"]+2:
                        raise RuntimeError("Research page overflow")
                    expect(page.get_by_text("Amostras preliminares das candidatas",exact=True)).to_be_visible()
                    expect(page.get_by_test_id("stAlert").filter(has_text="Não foi possível consultar as novas candidatas")).to_have_count(0)
                    settled()
                    expect(page.locator(".st-key-base04b_research_bases")).to_contain_text("Benfeld")
                    control.scroll_into_view_if_needed()
                    page.screenshot(path=out/f"selection-{width}.png",animations="disabled")
                    page.get_by_text("Serviços diretos corroborados na data selecionada",exact=True).scroll_into_view_if_needed()
                    page.screenshot(path=out/f"direct-{width}.png",animations="disabled")
                    page.get_by_text("Bate-voltas e Paris",exact=True).scroll_into_view_if_needed()
                    page.screenshot(path=out/f"weekend-{width}.png",animations="disabled")
                    choose(page,page.locator(".st-key-base04b_sample_date"),"Domingo · 20/12/2026")
                    settled()
                    page.get_by_text("Bate-voltas e Paris",exact=True).scroll_into_view_if_needed()
                    page.screenshot(path=out/f"sunday-{width}.png",animations="disabled")
                    page.get_by_role("button",name="Fechar consulta de novas candidatas",exact=True).click()
                    expect(control).to_have_count(0);settled()
                    final=checkpoint(first["sequence"])
                    for k in ("plan_hash","wishes_hash","scope_hash","selection"):
                        if final[k]!=first[k]:
                            raise RuntimeError("Unexpected canonical mutation: "+k)
                    geom=page.evaluate("() => ({width:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth})")
                    if geom["scroll"]>geom["width"]+2:
                        raise RuntimeError("Page overflow")
                    report.append({"viewport":[width,height],"status":"passed","geometry":geom})
                except Exception as exc:
                    page.screenshot(path=out/f"failure-{width}.png",animations="disabled")
                    report.append({"viewport":[width,height],"status":"failed","error":str(exc)})
                finally:
                    page.close()
        finally:
            browser.close()
    (out/"base04b-browser-report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    if any(r["status"]!="passed" for r in report):
        raise RuntimeError(str(report))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    run(args.repo.resolve(),args.output.resolve())
