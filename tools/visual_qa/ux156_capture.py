"""UX156 browser QA: the real mixed-selection workspace, not a mockup."""
import argparse
import json
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright, expect
from capture import server


CASES = (
    (2, 1024, 768, "light", "expanded"),
    (3, 1440, 900, "light", "expanded"),
    (5, 1440, 900, "light", "expanded"),
    (5, 2560, 1080, "light", "expanded"),
    (5, 390, 844, "light", "collapsed"),
    (5, 1440, 900, "dark", "expanded"),
)


def capture(browser, url, out, count, width, height, theme, sidebar):
    name = f"{count}-{width}-{theme}"
    result = {"case": name, "status": "failed", "images": [], "geometry": {}}
    context = browser.new_context(viewport={"width": width, "height": height},
                                  color_scheme=theme, locale="pt-BR",
                                  reduced_motion="reduce", service_workers="block")
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))

    def allow(route):
        request = route.request
        target = urlparse(request.url)
        image_hosts = {"commons.wikimedia.org", "upload.wikimedia.org", "thumb.wikimedia.org"}
        if request.url.startswith(url + "/") or (
                target.scheme == "https" and target.hostname in image_hosts
                and request.resource_type == "image"):
            route.continue_()
        else:
            route.abort()

    page.route("**/*", allow)
    page.set_default_timeout(120000)

    def settled():
        expect(page.get_by_test_id("stApp")).to_have_attribute(
            "data-test-script-state", "notRunning")
        expect(page.get_by_test_id("stException")).to_have_count(0)
        if errors:
            raise RuntimeError(str(errors))

    def shot(area, locator):
        expect(locator).to_be_visible()
        locator.scroll_into_view_if_needed()
        settled()
        geometry = page.get_by_test_id("stMain").evaluate(
            "(el) => ({width: el.clientWidth, scroll: el.scrollWidth})")
        if geometry["scroll"] > geometry["width"] + 2:
            raise RuntimeError("Horizontal page overflow: " + area)
        filename = f"{name}-{area}.png"
        page.screenshot(path=out / filename, animations="disabled")
        result["images"].append(filename)
        result["geometry"][area] = geometry

    try:
        page.goto(url + f"/?case=ux156&count={count}&sidebar={sidebar}",
                  wait_until="domcontentloaded")
        page.get_by_role("button", name="Confirmar destinos e analisar", exact=True).click()
        navigation = page.locator(".st-key-ux112_active_view")
        expect(navigation).to_be_visible()
        settled()
        navigation.get_by_text("Minha comparação", exact=True).click()
        cards = page.locator(".st-key-ux156_documentary_cards")
        expect(cards).to_be_visible()
        settled()
        expect(cards.locator('[class*="st-key-ux156_city_"]')).to_have_count(count)
        benfeld = cards.locator(".st-key-ux156_city_benfeld")
        expect(benfeld).to_contain_text("Benfeld")
        expect(benfeld).to_contain_text("Em pesquisa")
        expect(benfeld).to_contain_text("até 1h30")
        expect(benfeld.get_by_role("link", name="Fonte")).to_have_attribute(
            "href", "https://commons.wikimedia.org/wiki/File:Benfeld_rAnciennePorte.JPG")
        priority = page.locator(".st-key-ux156_priority_summary")
        expect(priority).to_be_visible()
        expect(priority).to_contain_text("Retorno e última milha permanecem pendentes")
        expect(page.get_by_text("O que cada cidade cobre nos seus destinos imperdíveis",
                                exact=True)).to_have_count(0)
        # Remote photos can fail for network reasons. Record whether the real
        # source loaded; never treat a metadata link as successful image paint.
        result["benfeld_photo_loaded"] = benfeld.evaluate("""async el => {
          const bg = el.querySelector('.ux100-photo-external');
          const img = el.querySelector('img');
          if (img) return img.complete && img.naturalWidth > 0;
          if (!bg) return false;
          const value = getComputedStyle(bg).backgroundImage;
          const src = value.slice(4, -1).replace(/^["']|["']$/g, '');
          if (!src || value === 'none') return false;
          return await Promise.race([new Promise(resolve => {
            const image = new Image();
            image.onload = () => resolve(image.naturalWidth > 0);
            image.onerror = () => resolve(false);
            image.src = src;
          }), new Promise(resolve => setTimeout(() => resolve(false), 8000))]);
        }""")
        shot("summary", cards)
        shot("priorities", priority)
        for area, label in (
            ("Logística", "Tempos de ida por destino"),
            ("Custos", "Moradia nas candidatas · referências de pesquisa"),
            ("Rotina", "Acesso cotidiano, internet"),
        ):
            page.locator(".st-key-ux135_area").get_by_text(area, exact=True).click()
            settled()
            shot(area.lower(), page.get_by_text(label, exact=False).first)
        # Re-enter summary and ensure the same canonical selection remains.
        page.locator(".st-key-ux135_area").get_by_text("Resumo", exact=True).click()
        expect(cards).to_be_visible()
        expect(cards.locator('[class*="st-key-ux156_city_"]')).to_have_count(count)
        for base in ("benfeld", "metz", "mulhouse", "saint_louis", "selestat")[:count]:
            expect(page.locator(".st-key-ux111_remove_" + base)).to_be_visible()
        settled()
        result["status"] = "passed"
    except Exception as exc:
        result["error"] = str(exc)
        page.screenshot(path=out / f"{name}-failure.png", timeout=5000)
    finally:
        context.close()
    return result


def run(repo, out):
    out.mkdir(parents=True, exist_ok=True)
    report = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            for theme in ("light", "dark"):
                with server(repo, out, theme) as url:
                    for count, width, height, case_theme, sidebar in CASES:
                        if case_theme != theme:
                            continue
                        report.append(capture(browser, url, out, count, width, height,
                                              theme, sidebar))
                        (out / "ux156-report.json").write_text(
                            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        finally:
            browser.close()
    if any(row["status"] != "passed" for row in report):
        raise RuntimeError(str(report))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    run(args.repo.resolve(), args.output.resolve())
