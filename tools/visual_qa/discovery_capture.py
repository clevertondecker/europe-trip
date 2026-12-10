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

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    run(args.repo.resolve(), args.output.resolve())
