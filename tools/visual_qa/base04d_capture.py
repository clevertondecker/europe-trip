"""BASE04D: browser journey through the unified gallery and mixed selection."""
import argparse
import json
from pathlib import Path
import sys
import time

from playwright.sync_api import sync_playwright, expect
from capture import server

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.visual_qa.global_qa.journey import choose


def run(repo, out):
    out.mkdir(parents=True, exist_ok=True)
    report = []
    with sync_playwright() as pw, server(repo, out, "light") as url:
        browser = pw.chromium.launch()
        try:
            for width, height in ((1440, 900), (390, 844)):
                page = browser.new_page(viewport={"width": width, "height": height},
                                        locale="pt-BR", reduced_motion="reduce")
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.route("**/*", lambda route: route.continue_()
                           if route.request.url.startswith(url + "/") else route.abort())
                page.set_default_timeout(120000)
                result = {"viewport": [width, height], "status": "failed", "images": []}
                report.append(result)

                def settled():
                    expect(page.get_by_test_id("stApp")).to_have_attribute(
                        "data-test-script-state", "notRunning")
                    expect(page.get_by_test_id("stException")).to_have_count(0)
                    expect(page.get_by_text("Não foi possível carregar a análise.", exact=False)).to_have_count(0)
                    if errors:
                        raise RuntimeError(str(errors))

                def checkpoint(predicate, after=0):
                    path = out / f"discovery-{width}.json"
                    deadline = time.monotonic() + 45
                    last = None
                    while time.monotonic() < deadline:
                        try:
                            last = json.loads(path.read_text(encoding="utf-8"))
                            if last["sequence"] > after and predicate(last):
                                return last
                        except (OSError, ValueError):
                            pass
                        time.sleep(.1)
                    raise AssertionError("Checkpoint not reached: " + repr(last))

                def segment(key, label):
                    page.locator(".st-key-" + key).get_by_text(label, exact=True).click()
                    settled()

                def shot(name, locator):
                    expect(locator).to_be_visible()
                    locator.scroll_into_view_if_needed()
                    settled()
                    geometry = page.get_by_test_id("stMain").evaluate(
                        "(el) => ({width: el.clientWidth, scroll: el.scrollWidth})")
                    if geometry["scroll"] > geometry["width"] + 2:
                        raise RuntimeError("Horizontal overflow: " + name)
                    filename = f"{name}-{width}.png"
                    page.screenshot(path=out / filename, animations="disabled")
                    result["images"].append(filename)

                def select_city(base, name, expected, after):
                    choose(page, page.locator(".st-key-rec03a_city"), name)
                    settled()
                    card = page.locator(".st-key-ux96_city_" + base)
                    expect(card).to_be_visible()
                    if base == "benfeld":
                        expect(card).to_contain_text("Candidata em pesquisa")
                        expect(card.get_by_role("button", name="Conhecer cidade")).to_have_count(0)
                        shot("candidate", card)
                    label = card.locator("label").filter(has=page.get_by_role(
                        "checkbox", name="Selecionar para comparar", exact=True))
                    expect(label).to_have_count(1)
                    label.click()
                    picked = checkpoint(lambda c: c["selection"] == expected, after=after)
                    settled()
                    expect(card.get_by_role("checkbox", name="Selecionar para comparar")).to_be_checked()
                    return picked

                try:
                    page.goto(url + f"/?case=discovery&sidebar=collapsed&qa_run={width}",
                              wait_until="domcontentloaded")
                    page.get_by_role("button", name="Confirmar destinos e analisar", exact=True).click()
                    expect(page.locator(".st-key-rec03a_discovery_group")).to_be_visible()
                    settled()
                    first = checkpoint(lambda c: c["view"] == "Explorar alternativas" and not c["selection"])
                    pending = page.get_by_text("Pesquisa insuficiente ou potencial indeterminado · candidatas:",
                                               exact=False)
                    expect(pending).to_contain_text("Benfeld")
                    shot("suggestions", pending)
                    expect(page.get_by_role("button", name="Comparar novas candidatas da Alsácia",
                                            exact=True)).to_have_count(0)
                    segment("rec03a_catalog_mode", "Todas as cidades")
                    expect(page.get_by_text("39 de 39 cidades-base encontradas.", exact=False)).to_be_visible()
                    one = select_city("benfeld", "Benfeld", ["benfeld"], first["sequence"])
                    two = select_city("colmar", "Colmar", ["benfeld", "colmar"], one["sequence"])
                    segment("ux112_active_view", "Minha comparação")
                    compared = checkpoint(lambda c: c["view"] == "Minha comparação"
                                          and c["selection"] == ["benfeld", "colmar"],
                                          after=two["sequence"])
                    for b in ("benfeld", "colmar"):
                        expect(page.locator(".st-key-ux111_remove_" + b)).to_be_visible()
                    shot("summary", page.get_by_text("Seleção inclui candidatas em pesquisa", exact=False))
                    segment("ux135_area", "Logística")
                    expander = page.get_by_text("Amostras e fontes das candidatas selecionadas", exact=True)
                    expander.click()
                    settled()
                    expect(page.locator(".st-key-base04b_research_bases")).to_have_count(0)
                    shot("logistics", page.get_by_text("Serviços diretos corroborados na data selecionada",
                                                       exact=True))
                    shot("weekend", page.get_by_text("Bate-voltas e Paris", exact=True))
                    segment("ux135_area", "Custos")
                    shot("costs", page.get_by_text("Moradia nas bases tradicionais · anúncios históricos",
                                                   exact=True))
                    shot("candidate-housing", page.get_by_text("Moradia nas candidatas · referências de pesquisa",
                                                               exact=True))
                    expect(page.get_by_text("Custo total comparável ainda não demonstrado",
                                            exact=False)).to_be_visible()
                    expect(page.locator('[class*="st-key-rec04_simulate_"]')).to_have_count(0)
                    segment("ux135_area", "Rotina")
                    shot("routine", page.get_by_text("Acesso cotidiano, internet", exact=False))
                    final = checkpoint(lambda c: c["view"] == "Minha comparação"
                                       and c["selection"] == ["benfeld", "colmar"],
                                       after=compared["sequence"])
                    for field in ("plan_hash", "wishes_hash", "scope_hash"):
                        if first[field] != final[field]:
                            raise RuntimeError("Unexpected canonical mutation: " + field)
                    result["status"] = "passed"
                    result["selection"] = final["selection"]
                except Exception as exc:
                    result["error"] = str(exc)
                    page.screenshot(path=out / f"failure-{width}.png", timeout=5000)
                finally:
                    (out / "base04d-browser-report.json").write_text(
                        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
                    page.close()
        finally:
            browser.close()
    if any(r["status"] != "passed" for r in report):
        raise RuntimeError(str(report))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    run(args.repo.resolve(), args.output.resolve())
