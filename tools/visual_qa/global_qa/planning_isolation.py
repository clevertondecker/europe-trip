"""UX149: prove planning CSS does not leak during real same-session navigation."""
import argparse
import json
from pathlib import Path
import subprocess

from playwright.sync_api import sync_playwright, expect
from .capture import server
from .journey import wait_checkpoint
from .navigation import open_public_area, segment, settled


def run(page, output, report):
    marker=page.locator(".st-key-ux149_planning_navigation")
    main=page.get_by_test_id("stMain")
    initial=wait_checkpoint(output)
    prior=initial
    snapshots={}
    routes=[
        ("explore-before","Explorar","Descobrir",None),
        ("budget-before","Orçamento","Visão financeira",".st-key-fin05a_dashboard"),
        ("overview","Planejar","Visão geral",".st-key-ux137d_overview_metrics"),
        ("destinations","Planejar","Meus destinos",".st-key-ux147_destinations_surface"),
        ("organize","Planejar","Organizar",".st-key-flow_active_stage"),
        ("explore-after","Explorar","Descobrir",None),
        ("budget-after","Orçamento","Visão financeira",".st-key-fin05a_dashboard"),
        ("overview-return","Planejar","Visão geral",".st-key-ux137d_overview_metrics"),
    ]
    previous_area=None
    for name,area,task,anchor in routes:
        if area!=previous_area:
            open_public_area(page,area)
        segment(page,"ux64_public_task",task)
        state=wait_checkpoint(output,lambda row:row["public_task"]==task,
                              after=prior["sequence"] if prior["public_task"]!=task else 0)
        settled(page)
        expect(marker).to_have_count(int(area=="Planejar"),timeout=35000)
        if anchor:
            expect(main.locator(anchor).first).to_be_visible(timeout=35000)
        assert state["plan_hash"]==initial["plan_hash"],(name,"official plan changed")
        assert state["groups_hash"]==initial["groups_hash"],(name,"groups changed")
        assert state["interests"]==initial["interests"],(name,"interests changed")
        root=page.get_by_test_id("stAppViewContainer")
        style=root.evaluate("""el => {
          const css=getComputedStyle(el);
          return {background:css.backgroundColor,
                  token:css.getPropertyValue('--ux149-page').trim(),
                  panel:css.getPropertyValue('--ux149-panel').trim()};
        }""")
        if area=="Planejar":
            assert style["token"] and style["panel"],(name,style)
        else:
            assert not style["token"] and not style["panel"],(name,"planning CSS leaked",style)
        if name.endswith("-after"):
            original=snapshots[name.replace("-after","-before")]
            assert style==original,(name,original,style)
        if name=="overview-return":
            assert style==snapshots["overview"],(name,style)
        snapshots[name]=style
        main.evaluate("(el)=>{el.scrollTop=0}")
        page.evaluate("new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))")
        page.screenshot(path=output/(name+".png"),animations="disabled",caret="hide")
        report["routes"].append({"name":name,"area":area,"task":task,
                                 "style":style,"plan_hash":state["plan_hash"]})
        prior=state
        previous_area=area


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--theme",choices=("light","dark"),required=True)
    args=parser.parse_args()
    repo,out=args.repo.resolve(),args.output.resolve()
    out.mkdir(parents=True,exist_ok=True)
    report={"sha":subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"],text=True).strip(),
            "theme":args.theme,"fixture":"filled","routes":[],"errors":[]}
    try:
        with sync_playwright() as pw, server(repo,out,args.theme,"filled",journey=True) as url:
            browser=pw.chromium.launch()
            try:
                context=browser.new_context(viewport={"width":1440,"height":900},
                    color_scheme=args.theme,locale="pt-BR",service_workers="block")
                context.route("**/*",lambda route:route.continue_() if route.request.url.startswith(url+"/") else route.abort())
                page=context.new_page()
                page.set_default_timeout(35000)
                page.on("pageerror",lambda error:report["errors"].append(str(error)))
                page.goto(url+"/?qa02_bases=2",wait_until="domcontentloaded")
                expect(page.locator(".st-key-ux64_sidebar_nav_0").get_by_role("button")).to_have_count(1,timeout=120000)
                settled(page)
                try:
                    run(page,out,report)
                except Exception:
                    page.screenshot(path=out/"failure.png",animations="disabled")
                    raise
                finally:
                    context.close()
            finally:
                browser.close()
    except Exception as exc:
        report["errors"].append(str(exc))
        raise
    finally:
        (out/"isolation.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    assert not report["errors"],report["errors"]
    assert len(report["routes"])==8
    print("UX149 same-session isolation: 8 routes, unchanged official plan, no CSS leakage")


if __name__=="__main__":
    main()
