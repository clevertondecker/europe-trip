"""Candidate-only browser assertions and raw screenshots for REC13A gallery."""
import argparse
import json
from pathlib import Path
import re
import sys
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
                    def choose(key, pattern):
                        control = page.locator(".st-key-"+key)
                        # React Aria's editable input is not the dropdown trigger.
                        # Reuse the proven native interaction from global QA.
                        chosen = choose_native(page, control, re.compile(pattern))
                        settled()
                        expect(control.get_by_role("combobox")).to_have_value(chosen)
                    page.goto(url+"/?case=discovery&sidebar=collapsed", wait_until="domcontentloaded")
                    page.get_by_role("button", name="Confirmar destinos e analisar", exact=True).click()
                    expect(page.locator(".st-key-rec03a_discovery_group")).to_be_visible()
                    settled()
                    choose("rec03a_discovery_group", "^Fortes candidatas")
                    summary = page.locator(".st-key-rec13a_research_summary")
                    expect(summary).to_contain_text("Vianden")
                    summary.scroll_into_view_if_needed()
                    page.screenshot(path=out/f"research-{width}.png", animations="disabled")
                    choose("rec03a_discovery_destination", "^Vianden")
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
                    settled()
                    expect(checkbox).to_be_checked()
                    choose("rec03a_discovery_destination", "^Todos os destinos$")
                    page.locator(".st-key-ux112_active_view").get_by_text("Minha comparação", exact=True).click()
                    settled()
                    expect(page.locator(".st-key-ux111_remove_saint_louis").get_by_role("button")).to_be_visible()
                    page.locator(".st-key-ux112_active_view").get_by_text("Explorar alternativas", exact=True).click()
                    settled()
                    choose("rec03a_discovery_destination", "^Vianden")
                    expect(checkbox).to_be_checked()
                    geom = card.evaluate("(el) => ({width: el.clientWidth, scroll: el.scrollWidth})")
                    if geom["scroll"] > geom["width"] + 2:
                        raise RuntimeError("Horizontal overflow in discovery card")
                    records.append({"viewport":[width,height], "status":"passed", "card":geom})
                except Exception as exc:
                    records.append({"viewport":[width,height], "status":"failed", "error":str(exc)})
                    page.screenshot(path=out/f"failure-{width}.png", timeout=5000)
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
