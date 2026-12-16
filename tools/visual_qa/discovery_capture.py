"""Candidate-only browser assertions and raw screenshots for REC13A gallery."""
import argparse
import json
from pathlib import Path
import re
import sys
import time
from playwright.sync_api import sync_playwright, expect
from capture import server

# This CLI is executed by path from the parent of the candidate checkout.
# Resolve its own repository root rather than depending on the caller's cwd
# or an externally configured PYTHONPATH. Global QA imports tools.visual_qa.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.visual_qa.global_qa.journey import choose as choose_native

def run(repo, out):
    out.mkdir(parents=True, exist_ok=True)
    records = []
    with sync_playwright() as pw, server(repo, out, "light") as url:
        browser = pw.chromium.launch()
        try:
            for width, height in ((1440, 900), (390, 844)):
                page = browser.new_page(viewport={"width":width, "height":height},
                                        locale="pt-BR", reduced_motion="reduce")
                errors = []
                page.on("pageerror", lambda err: errors.append(str(err)))
                page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(url+"/")
                           else route.abort())
                page.set_default_timeout(120000)
                try:
                    def settled():
                        expect(page.get_by_test_id("stApp")).to_have_attribute(
                            "data-test-script-state", "notRunning")
                        expect(page.get_by_test_id("stException")).to_have_count(0)
                        if errors:
                            raise RuntimeError(str(errors))
                    checkpoints = []
                    def checkpoint(predicate, *, after=0):
                        path = out/f"discovery-{width}.json"
                        deadline = time.monotonic() + 30
                        last = None
                        while time.monotonic() < deadline:
                            try:
                                last = json.loads(path.read_text(encoding="utf-8"))
                                if last["sequence"] > after and predicate(last):
                                    checkpoints.append(last)
                                    return last
                            except (OSError, ValueError):
                                pass
                            time.sleep(.1)
                        raise AssertionError("Canonical discovery checkpoint missing: "+repr(last))

                    def choose(key, pattern):
                        control = page.locator(".st-key-"+key)
                        # React Aria's editable input is not the dropdown trigger.
                        # Reuse the proven native interaction from global QA.
                        chosen = choose_native(page, control, re.compile(pattern))
                        settled()
                        expect(control.get_by_role("combobox")).to_have_value(chosen)
                    page.goto(url+f"/?case=discovery&sidebar=collapsed&qa_run={width}", wait_until="domcontentloaded")
                    page.get_by_role("button", name="Confirmar destinos e analisar", exact=True).click()
                    expect(page.locator(".st-key-rec03a_discovery_group")).to_be_visible()
                    settled()
                    initial = checkpoint(lambda c: c["view"] == "Explorar alternativas" and c["group"] == "all")
                    choose("rec03a_discovery_group", "^Fortes candidatas")
                    grouped = checkpoint(lambda c: c["group"] == "strong", after=initial["sequence"])
                    summary = page.locator(".st-key-rec13a_research_summary")
                    expect(summary).to_contain_text("Vianden")
                    summary.scroll_into_view_if_needed()
                    page.screenshot(path=out/f"research-{width}.png", animations="disabled")
                    choose("rec03a_discovery_destination", "^Vianden")
                    filtered = checkpoint(lambda c: c["destination"] == "vianden" and c["group"] == "strong"
                                          and c["page"] == 1 and not c["selection"], after=grouped["sequence"])
                    card = page.locator(".st-key-ux96_city_saint_louis")
                    expect(card).to_be_visible()
                    expect(card).to_contain_text("Forte")
                    expect(card).to_contain_text("Imperdível · Vianden")
                    card.scroll_into_view_if_needed()
                    page.screenshot(path=out/f"gallery-{width}.png", animations="disabled")
                    checkbox = card.get_by_role("checkbox", name="Selecionar para comparar")
                    expect(checkbox).not_to_be_checked()
                    # React Aria renders a visually hidden checkbox input.
                    # Click its real visible label, then assert checked state.
                    label = card.locator("label").filter(has=page.get_by_role(
                        "checkbox", name="Selecionar para comparar", exact=True))
                    expect(label).to_have_count(1)
                    expect(label).to_be_visible()
                    label.click()
                    picked = checkpoint(lambda c: c["selection"] == ["saint_louis"] and c["checkbox"] is True,
                                        after=filtered["sequence"])
                    settled()
                    expect(checkbox).to_be_checked()
                    choose("rec03a_discovery_destination", "^Todos os destinos$")
                    cleared = checkpoint(lambda c: c["destination"] == "all" and c["selection"] == ["saint_louis"],
                                         after=picked["sequence"])
                    page.locator(".st-key-ux112_active_view").get_by_text("Minha comparação", exact=True).click()
                    compared = checkpoint(lambda c: c["view"] == "Minha comparação" and c["selection"] == ["saint_louis"],
                                          after=cleared["sequence"])
                    settled()
                    expect(page.locator(".st-key-ux111_remove_saint_louis").get_by_role("button")).to_be_visible()
                    page.locator(".st-key-ux112_active_view").get_by_text("Explorar alternativas", exact=True).click()
                    restored = checkpoint(lambda c: c["view"] == "Explorar alternativas" and c["group"] == "strong"
                                         and c["destination"] == "all" and c["selection"] == ["saint_louis"],
                                         after=compared["sequence"])
                    settled()
                    group_combo = page.locator(".st-key-rec03a_discovery_group").get_by_role("combobox")
                    expect(group_combo).to_have_value(re.compile("^Fortes candidatas"))
                    if restored["group_widget"] == grouped["group_widget"]:
                        raise RuntimeError("Discovery group widget was not remounted")
                    choose("rec03a_discovery_destination", "^Vianden")
                    final = checkpoint(lambda c: c["destination"] == "vianden" and c["group"] == "strong"
                                       and c["page"] == 1 and c["selection"] == ["saint_louis"]
                                       and c["checkbox"] is True, after=restored["sequence"])
                    settled()
                    expect(group_combo).to_have_value(re.compile("^Fortes candidatas"))
                    expect(checkbox).to_be_checked()
                    for field in ("plan_hash","wishes_hash","scope_hash"):
                        if final[field] != initial[field]:
                            raise RuntimeError("Unexpected state mutation: "+field)
                    page.screenshot(path=out/f"restored-{width}.png", animations="disabled")
                    geom = card.evaluate("(el) => ({width: el.clientWidth, scroll: el.scrollWidth})")
                    if geom["scroll"] > geom["width"] + 2:
                        raise RuntimeError("Horizontal overflow in discovery card")
                    records.append({"viewport":[width,height], "status":"passed", "card":geom, "checkpoints":checkpoints})
                except Exception as exc:
                    records.append({"viewport":[width,height], "status":"failed", "error":str(exc), "checkpoints":checkpoints})
                    page.screenshot(path=out/f"failure-{width}.png", timeout=5000)
                    raise
                finally:
                    (out/"report.json").write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
                    page.close()
        finally:
            browser.close()


def run_regional(repo, out):
    """Exercise actual comparison navigation and capture the new logistics section."""
    out.mkdir(parents=True, exist_ok=True)
    records = []
    with sync_playwright() as pw, server(repo, out, "light") as url:
        browser = pw.chromium.launch()
        try:
            for width, height in ((1440, 900), (390, 844)):
                page = browser.new_page(viewport={"width": width, "height": height},
                                        locale="pt-BR", reduced_motion="reduce")
                errors = []
                page.on("pageerror", lambda err: errors.append(str(err)))
                page.route("**/*", lambda route: route.continue_()
                           if route.request.url.startswith(url + "/") else route.abort())
                page.set_default_timeout(120000)
                result = {"viewport": [width, height], "images": [], "status": "failed"}
                records.append(result)
                try:
                    def settled():
                        expect(page.get_by_test_id("stApp")).to_have_attribute(
                            "data-test-script-state", "notRunning")
                        expect(page.get_by_test_id("stException")).to_have_count(0)
                        if errors:
                            raise RuntimeError(str(errors))
                    page.goto(url + "/?case=regional&sidebar=collapsed", wait_until="domcontentloaded")
                    page.get_by_role("button", name="Confirmar destinos e analisar", exact=True).click()
                    expect(page.locator(".st-key-ux112_active_view")).to_be_visible()
                    settled()
                    page.locator(".st-key-ux112_active_view").get_by_text("Minha comparação", exact=True).click()
                    settled()
                    page.locator(".st-key-ux135_area").get_by_text("Logística", exact=True).click()
                    heading = page.get_by_role("heading", name="Ida e volta · amostras multimodais", exact=True)
                    expect(heading).to_be_visible()
                    settled()
                    samples = page.get_by_text(re.compile(r"^Ida: .*Volta: .*trocas$"))
                    expect(samples).to_have_count(36)
                    expect(page.get_by_text(re.compile(r"^.* · data alternativa · .*"))).to_have_count(7)
                    expect(page.get_by_text("Sem amostra pareada pesquisada; não significa inviabilidade.",
                                            exact=True)).to_have_count(0)
                    expect(page.get_by_role("link", name="Kut’zig · €64/casal/dia", exact=True)).to_have_count(1)
                    expect(page.get_by_role("link", name="Europass Family 24h · €16,60/casal desde Strasbourg",
                                            exact=True)).to_have_count(1)
                    main = page.get_by_test_id("stMain")
                    last = page.get_by_text(re.compile(r"^Destinos relacionados:")).last
                    expect(last).to_be_visible()
                    def absolute(locator):
                        return locator.evaluate(
                            "(el, main) => el.getBoundingClientRect().top - main.getBoundingClientRect().top + main.scrollTop",
                            main.element_handle())
                    top = absolute(heading)
                    end = absolute(last) + last.bounding_box()["height"]
                    geometry = main.evaluate("""el => ({
                        clientWidth: el.clientWidth, scrollWidth: el.scrollWidth,
                        clientHeight: el.clientHeight, scrollHeight: el.scrollHeight
                    })""")
                    result.update(geometry=geometry, sample_count=samples.count())
                    if geometry["scrollWidth"] > geometry["clientWidth"] + 2:
                        raise RuntimeError("Horizontal overflow in regional comparison")
                    header = page.get_by_test_id("stHeader")
                    overlay = max(0, header.bounding_box()["y"] + header.bounding_box()["height"]
                                  - main.bounding_box()["y"]) if header.count() else 0
                    start = max(0, top - overlay - 24)
                    for tile in range(60):
                        main.evaluate("(el, y) => { el.scrollTop = y; }", start)
                        page.evaluate("new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
                        actual = main.evaluate("(el) => el.scrollTop")
                        name = f"regional-{width}-{tile+1:02d}.png"
                        page.screenshot(path=out/name, animations="disabled", caret="hide")
                        result["images"].append(name)
                        if actual + geometry["clientHeight"] >= end - 2:
                            break
                        next_start = actual + geometry["clientHeight"] - overlay - 80
                        if next_start <= start + 1:
                            raise RuntimeError("Regional section cannot be fully scrolled")
                        start = next_start
                    else:
                        raise RuntimeError("Regional screenshot coverage exceeded tile limit")
                    settled()
                    result["status"] = "passed"
                except Exception as exc:
                    result["error"] = str(exc)
                    page.screenshot(path=out/f"regional-failure-{width}.png", timeout=5000)
                    raise
                finally:
                    (out/"report.json").write_text(json.dumps(records, ensure_ascii=False, indent=2),
                                                   encoding="utf-8")
                    page.close()
        finally:
            browser.close()


def run_fin16(repo, out):
    """Capture the actual housing component, collapsed and expanded, at two widths."""
    out.mkdir(parents=True, exist_ok=True)
    records = []
    with sync_playwright() as pw, server(repo, out, "light") as url:
        browser = pw.chromium.launch()
        try:
            for width, height in ((1440, 900), (390, 844)):
                page = browser.new_page(viewport={"width": width, "height": height},
                                        locale="pt-BR", reduced_motion="reduce")
                errors = []
                page.on("pageerror", lambda err: errors.append(str(err)))
                page.route("**/*", lambda route: route.continue_()
                           if route.request.url.startswith(url + "/") else route.abort())
                page.set_default_timeout(120000)
                result = {"viewport": [width, height], "images": [], "status": "failed"}
                records.append(result)
                try:
                    page.goto(url + "/?case=fin16&sidebar=collapsed", wait_until="domcontentloaded")
                    control = page.locator(".st-key-fin16_show_housing_leads")
                    checkbox = control.get_by_role("checkbox")
                    def settled():
                        expect(page.get_by_test_id("stApp")).to_have_attribute(
                            "data-test-script-state", "notRunning")
                        expect(page.get_by_test_id("stException")).to_have_count(0)
                        if errors:
                            raise RuntimeError(str(errors))
                    expect(control).to_be_visible()
                    settled()
                    expect(checkbox).not_to_be_checked()
                    for count in (12, 14, 22, 17, 16):
                        expect(page.get_by_text(re.compile(f"^{count} registros documentais"))).to_have_count(1)
                    expect(page.get_by_role("link", name="Maison de Rosita", exact=True)).to_have_count(0)
                    main = page.get_by_test_id("stMain")
                    def capture_state(state):
                        geom = main.evaluate("""el => ({
                            width: el.clientWidth, scrollWidth: el.scrollWidth,
                            height: el.clientHeight, scrollHeight: el.scrollHeight
                        })""")
                        if geom["scrollWidth"] > geom["width"] + 2:
                            raise RuntimeError("FIN16 horizontal overflow")
                        result[state] = geom
                        start = 0
                        for tile in range(40):
                            main.evaluate("(el, y) => {el.scrollTop = y;}", start)
                            page.evaluate("new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
                            actual = main.evaluate("(el) => el.scrollTop")
                            name = f"fin16-{width}-{state}-{tile+1:02d}.png"
                            page.screenshot(path=out/name, animations="disabled", caret="hide")
                            result["images"].append(name)
                            if actual + geom["height"] >= geom["scrollHeight"] - 2:
                                break
                            next_start = actual + geom["height"] - 120
                            if next_start <= start:
                                raise RuntimeError("FIN16 screenshot scroll stalled")
                            start = next_start
                        else:
                            raise RuntimeError("FIN16 screenshot coverage exceeded tile limit")
                    capture_state("compact")
                    control.scroll_into_view_if_needed()
                    control.locator("label").click()
                    expect(page.get_by_role("link", name="Maison de Rosita", exact=True)).to_be_visible()
                    settled()
                    expect(checkbox).to_be_checked()
                    for name in ("Maison de Rosita", "Charmant Refuge", "NeoAppart",
                                 "Magnifique appartement 90m²", "Studio meublé entrée indépendante"):
                        expect(page.get_by_role("link", name=name, exact=True)).to_have_count(1)
                    expect(page.get_by_role("link", name="Au Pied des Cigognes", exact=True)).to_have_count(1)
                    expect(page.get_by_role("link", name="Rechecagem FIN16 · mesmo imóvel", exact=True)).to_have_count(1)
                    expect(page.get_by_text(re.compile("€425/mês anunciado"))).to_have_count(1)
                    expect(page.get_by_text(re.compile("€830/mês anunciado"))).to_have_count(1)
                    expect(page.get_by_role("button", name=re.compile("Adotar|Aplicar ao orçamento"))).to_have_count(0)
                    capture_state("expanded")
                    settled()
                    result["status"] = "passed"
                except Exception as exc:
                    result["error"] = str(exc)
                    page.screenshot(path=out/f"fin16-failure-{width}.png", timeout=5000)
                    raise
                finally:
                    (out/"report.json").write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
                    page.close()
        finally:
            browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    run(args.repo.resolve(), args.output.resolve())
    run_regional(args.repo.resolve(), args.output.resolve() / "regional")
    run_fin16(args.repo.resolve(), args.output.resolve() / "fin16")
