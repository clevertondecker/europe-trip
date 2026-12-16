"""Capture the real Streamlit DOM in Chromium at fixed viewports.

Exit nonzero on startup/render/selection/interaction failures. Save evidence
even on a failed case; never treat screenshot generation as aesthetic approval.
"""
from __future__ import annotations

import argparse
import contextlib
import importlib.metadata
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import urllib.request
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright, expect

HERE = Path(__file__).resolve().parent
from contract import BASES, CASES, HEADINGS, case_key, case_base_count
from contrast import evaluate_contrast


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@contextlib.contextmanager
def server(repo, out, theme):
    port = free_port()
    env = dict(os.environ, QA_REPO=str(repo), QA_ORACLE=str(out), PYTHONHASHSEED="0",
               STREAMLIT_BROWSER_GATHER_USAGE_STATS="false")
    # Never load external credentials from the workflow or the user's home.
    # Hosted runners have no production secrets; the fixture bypasses app.py.
    env.pop("GOOGLE_APPLICATION_CREDENTIALS", None)
    cmd = [sys.executable, "-m", "streamlit", "run", str(HERE / "fixture.py"),
           "--server.headless=true", "--server.address=127.0.0.1",
           f"--server.port={port}", "--server.fileWatcherType=none"]
    if theme == "dark":
        cmd += ["--theme.base=dark", "--theme.backgroundColor=#101820",
                "--theme.secondaryBackgroundColor=#202c36",
                "--theme.textColor=#e6edf3", "--theme.primaryColor=#74b9d6"]
    with (out / f"server-{theme}.log").open("w", encoding="utf-8") as log:
        proc = subprocess.Popen(cmd, cwd=repo, env=env, stdout=log, stderr=subprocess.STDOUT)
        url = f"http://127.0.0.1:{port}"
        try:
            deadline = time.monotonic() + 60
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    raise RuntimeError("Streamlit exited during startup")
                try:
                    with urllib.request.urlopen(url + "/_stcore/health", timeout=2) as response:
                        if response.status == 200:
                            break
                except OSError:
                    time.sleep(.5)
            else:
                raise RuntimeError("Streamlit health check timed out")
            yield url
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def capture_case(browser, url, out, case, width, height, theme, sidebar):
    key = case_key(case, width, theme, sidebar)
    folder = out / key
    folder.mkdir(exist_ok=True)
    result = {"case": key, "viewport": [width, height], "theme": theme, "sidebar": sidebar,
              "images": [], "errors": [], "warnings": [], "sections": {}}
    context = browser.new_context(viewport={"width": width, "height": height},
                                  device_scale_factor=1, color_scheme=theme,
                                  locale="pt-BR", timezone_id="America/Sao_Paulo",
                                  reduced_motion="reduce", service_workers="block")
    # Only the local origin and the production CSS font providers are allowed.
    # Never allow external images, telemetry or arbitrary navigation.
    def route_request(route):
        request = route.request
        target = urlparse(request.url)
        if request.url.startswith(url + "/") or (
                target.scheme == "https" and target.hostname in
                {"fonts.googleapis.com", "fonts.gstatic.com"} and
                request.resource_type in {"stylesheet", "font"}):
            route.continue_()
        else:
            route.abort()
    context.route("**/*", route_request)
    page = context.new_page()
    page.set_default_timeout(120_000)
    page.on("pageerror", lambda error: result["errors"].append(str(error)))
    def settled():
        expect(page.get_by_test_id("stApp")).to_have_attribute(
            "data-test-script-state", "notRunning", timeout=120_000)
        expect(page.get_by_test_id("stException")).to_have_count(0)
        expect(page.get_by_test_id("stAlert").filter(has_text="Não foi possível carregar a análise")).to_have_count(0)
        expect(page.get_by_test_id("stAlert").filter(has_text="A pesquisa está temporariamente indisponível")).to_have_count(0)

    def nav(key, label):
        page.locator(".st-key-" + key).get_by_text(label, exact=True).click()

    def section(index):
        # New renderers can keep semantic section IDs even if titles change.
        semantic = page.locator('[data-qa-section="' +
            ("cards", "tradeoffs", "pending", "actions")[index] + '"]')
        if semantic.count():
            return semantic
        return page.get_by_role("heading", name=HEADINGS[index], exact=True)

    def verify_summary():
        for index in range(len(HEADINGS)):
            expect(section(index)).to_be_visible(timeout=120_000)
        settled()
        count = case_base_count(case)
        expected_bases = list(BASES[:count])
        oracle = json.loads((out / (case + ".json")).read_text(encoding="utf-8"))
        if set(oracle) != set(expected_bases):
            raise RuntimeError("Unexpected canonical base selection")
        matrix = page.locator(".ux152-matrix")
        details = page.locator(".ux152-city-details")
        if matrix.count() or details.count():
            expect(matrix).to_have_count(1)
            expect(details).to_have_count(1)
            expect(matrix).to_be_visible()
            expect(details).not_to_have_attribute("open", "")
            headers = matrix.locator("thead th[data-city]")
            expect(headers).to_have_count(count)
            if headers.evaluate_all("els => els.map(el => el.dataset.city)") != expected_bases:
                raise RuntimeError("Unexpected matrix city order")
            fields_by_criterion = {"housing": "housing_range", "subtotal": "subtotal",
                                   "near": "near", "returns": "returns", "overnight": "overnight"}
            for criterion, field in fields_by_criterion.items():
                row = matrix.locator(f'tr[data-criterion="{criterion}"]')
                expect(row).to_have_count(1)
                cells = row.locator("td[data-city]")
                expect(cells).to_have_count(count)
                if cells.evaluate_all("els => els.map(el => el.dataset.city)") != expected_bases:
                    raise RuntimeError("Unexpected matrix value order: " + criterion)
                for base in expected_bases:
                    value = row.locator(f'td[data-city="{base}"] > strong')
                    expect(value).to_be_visible()
                    expect(value).to_have_text(oracle[base][field])
            for base in expected_bases:
                expect(headers.and_(matrix.locator(f'th[data-city="{base}"]'))).to_have_text(oracle[base]["name"])
            region = page.locator(".ux152-matrix-region")
            expect(region).to_have_count(1)
            expect(region).to_have_attribute("tabindex", "0")
            access = region.evaluate("""el => {
                const last=el.querySelector('thead th:last-child');
                const before=el.scrollLeft;
                el.scrollLeft=el.scrollWidth;
                const r=last.getBoundingClientRect(), box=el.getBoundingClientRect();
                const result={width:el.clientWidth,total:el.scrollWidth,left:el.scrollLeft,
                    last_visible:r.right<=box.right+2 && r.right>box.left};
                el.scrollLeft=before;return result;
            }""")
            if not access["last_visible"] or (access["total"]>access["width"]+2 and access["left"]<=0):
                raise RuntimeError("Matrix last city is not accessible: " + str(access))
            result["matrix"] = {"bases": expected_bases, "verified_fields": fields_by_criterion,
                                "access": access, "default_collapsed": True}
            # Exercise the actual disclosure instead of removing the prior
            # value/visibility checks or changing production CSS for QA.
            details.locator(":scope > summary").click()
            expect(details).to_have_attribute("open", "")
        cards = page.locator('[data-base]:has([data-field="name"])')
        expect(cards).to_have_count(count)
        if cards.evaluate_all("(els) => els.map(el => el.dataset.base)") != expected_bases:
            raise RuntimeError("Unexpected card order or duplicate base")
        for base, fields in oracle.items():
            card = cards.and_(page.locator(f'[data-base="{base}"]'))
            expect(card).to_have_count(1)
            for field, value in fields.items():
                cell = card.locator(f'[data-field="{field}"]')
                expect(cell).to_be_visible()
                expect(cell).to_have_text(value)
            expect(page.locator(".st-key-ux111_remove_" + base).get_by_role("button")).to_be_visible()
        preview_warning = page.get_by_test_id("stAlert").filter(
            has_text="Prévia financeira inválida ou indisponível")
        expect(preview_warning).to_have_count(1 if case == "partial" else 0)
        expect(page.get_by_test_id("stAlert").filter(
            has_text="Comparação econômica indisponível")).to_have_count(0)
        expect(page.get_by_test_id("stAlert").filter(
            has_text="Indicadores DATA51C3 indisponíveis")).to_have_count(0)
        result["expected_fields"] = oracle
        if case == "rail":
            checks = json.loads((out / "rail-highlights.json").read_text(encoding="utf-8"))
            # Both layouts retain one evidence group per set of claims. Match
            # each whole direction/route claim in its own direct child.
            evidence = page.locator(".ux136d-tradeoffs .ux136d-evidence > div")
            for claim in checks:
                line = evidence.filter(has_text=claim["destinations"]).filter(
                    has_text=claim["role"]).filter(has_text=claim["duration"]).filter(
                    has_text=claim["base"]).filter(has_text=claim["semantics"])
                expect(line).to_have_count(1)
                expect(line).to_be_visible()
                if claim["grouped"]:
                    expect(line).to_contain_text("por destino, não somada")
            result["rail_highlights"] = checks
        return cards

    try:
        page.goto(url + "/?case=" + case + "&sidebar=" + sidebar, wait_until="domcontentloaded")
        page.get_by_role("button", name="Confirmar destinos e analisar", exact=True).click()
        expect(page.locator(".st-key-ux112_active_view")).to_be_visible()
        settled()
        nav("ux112_active_view", "Minha comparação")
        cards = verify_summary()
        # The app can fall back to system fonts offline. Record actual loaded
        # font faces, not document.fonts.check() alone (which accepts fallback).
        result["fonts"] = page.evaluate("""async () => {
            await document.fonts.ready;
            return Array.from(document.fonts).filter(f => f.status === 'loaded')
                .map(f => f.family + ':' + f.weight).sort();
        }""")
        nav("ux135_area", "Logística")
        expect(cards).to_have_count(0)
        settled()
        nav("ux135_area", "Resumo")
        cards = verify_summary()
        expect(page.locator(".st-key-rec03a_handoff_planning").get_by_role("button")).to_be_visible()
        main = page.get_by_test_id("stMain")
        expect(main).to_be_visible()
        side = page.get_by_test_id("stSidebar")
        # Sidebar availability is measured from the rendered main area; no
        # dependency on internal animation or aria attributes.
        side_width = side.evaluate("(el) => el.getBoundingClientRect().width")
        main_width = main.evaluate("(el) => el.getBoundingClientRect().width")
        result["sidebar_width"] = round(side_width, 2)
        if width >= 1000 and ((sidebar == "expanded" and main_width > width - 150) or
                              (sidebar == "collapsed" and main_width < width - 80)):
            raise RuntimeError("Sidebar state does not match expected usable width")
        result["geometry"] = main.evaluate("""el => ({
            clientWidth: el.clientWidth, scrollWidth: el.scrollWidth,
            clientHeight: el.clientHeight, scrollHeight: el.scrollHeight
        })""")
        if result["geometry"]["scrollWidth"] > result["geometry"]["clientWidth"] + 2:
            result["warnings"].append("Horizontal overflow in main")
        for card in cards.all():
            size = card.evaluate("""el => ({base: el.dataset.base,
                width: el.clientWidth, scrollWidth: el.scrollWidth,
                x: el.getBoundingClientRect().x, y: el.getBoundingClientRect().y,
                height: el.getBoundingClientRect().height})""")
            result.setdefault("cards", []).append(size)
            if size["scrollWidth"] > size["width"] + 2:
                result["warnings"].append("Horizontal card overflow: " + size["base"])

        if width < 600 and any(abs(c["x"] - result["cards"][0]["x"]) > 3 for c in result["cards"]):
            result["warnings"].append("Cards do not stack in mobile viewport")

        result["contrast"] = evaluate_contrast(page)
        details = page.locator(".ux152-city-details")
        if details.count():
            result["expanded_geometry"] = result["geometry"].copy()
            details.locator(":scope > summary").click()
            expect(details).not_to_have_attribute("open", "")
            expect(cards.first).not_to_be_visible()
            expect(page.locator(".ux152-matrix")).to_be_visible()
            result["matrix"]["details_verified_and_closed"] = True
            result["geometry"] = main.evaluate("""el => ({
                clientWidth: el.clientWidth, scrollWidth: el.scrollWidth,
                clientHeight: el.clientHeight, scrollHeight: el.scrollHeight
            })""")
            if result["geometry"]["scrollWidth"] > result["geometry"]["clientWidth"] + 2:
                result["warnings"].append("Horizontal overflow in collapsed matrix")
            # Preserve contrast findings from expanded details AND the initial matrix.
            collapsed = evaluate_contrast(page)
            expanded = result["contrast"]
            minima = [x["minimum"] for x in (expanded, collapsed) if x["minimum"] is not None]
            result["contrast"] = {"measured": expanded["measured"] + collapsed["measured"],
                "unsupported": expanded["unsupported"] + collapsed["unsupported"],
                "minimum": min(minima) if minima else None,
                "issues": expanded["issues"] + collapsed["issues"]}
        # Measure the real sticky header rather than assuming the first 24px
        # of the viewport are unobstructed. Preserve raw viewport images.
        header = page.get_by_test_id("stHeader")
        main_top = main.evaluate("(el) => el.getBoundingClientRect().top")
        header_bottom = header.evaluate("(el) => el.getBoundingClientRect().bottom") if header.count() else main_top
        overlay = max(0, header_bottom - main_top)
        visible_height = result["geometry"]["clientHeight"] - overlay
        if visible_height <= 160:
            raise RuntimeError("Fixed header leaves insufficient visible viewport")
        result["header_overlap_px"] = round(overlay, 2)
        result["section_framing"] = {}
        # Real viewport screenshots, tiled with overlap inside Streamlit's
        # scroll container. No CSS overrides to expand or hide content.
        for index, heading in enumerate(HEADINGS):
            anchor = section(index)
            top = anchor.evaluate("(el, main) => el.getBoundingClientRect().top - main.getBoundingClientRect().top + main.scrollTop", main.element_handle())
            if index + 1 < len(HEADINGS):
                next_anchor = section(index + 1)
                end = next_anchor.evaluate("(el, main) => el.getBoundingClientRect().top - main.getBoundingClientRect().top + main.scrollTop", main.element_handle())
            else:
                end = result["geometry"]["scrollHeight"]
            result["sections"][heading] = round(end - top)
            start = max(0, top - overlay - 24)
            for tile in range(30):
                main.evaluate("(el, y) => { el.scrollTop = y; }", start)
                page.evaluate("new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
                actual = main.evaluate("(el) => el.scrollTop")
                if tile == 0:
                    rect = anchor.bounding_box()
                    if rect is None or rect["y"] < header_bottom - 2:
                        raise RuntimeError("Section heading occluded by fixed header: " + heading)
                    result["section_framing"][heading] = {"heading_y": round(rect["y"], 2),
                                                          "header_bottom": round(header_bottom, 2)}
                filename = f"{index+1:02d}-{tile+1:02d}.png"
                page.screenshot(path=folder / filename, animations="disabled", caret="hide")
                result["images"].append(f"{key}/{filename}")
                if actual + result["geometry"]["clientHeight"] >= end - 2:
                    break
                next_start = actual + visible_height - 80
                if next_start <= start + 1:
                    raise RuntimeError("Unable to scroll through comparison")
                start = next_start
            else:
                raise RuntimeError("Screenshot coverage exceeded tile limit")
        settled()
    except Exception as exc:
        result["errors"].append(str(exc))
        try:
            page.screenshot(path=folder / "failure.png", timeout=5000)
            result["images"].append(f"{key}/failure.png")
        except Exception as screenshot_error:
            result["errors"].append("Failure screenshot: " + str(screenshot_error))
    finally:
        context.close()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    repo, out = args.repo.resolve(), args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    report = {"sha": subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip(),
              "dependencies": {p: importlib.metadata.version(p) for p in ("streamlit", "playwright", "pandas")},
              "cases": [], "errors": []}
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            report["browser"] = browser.version
            try:
                for theme in ("light", "dark"):
                    with server(repo, out, theme) as url:
                        for case, width, height, selected_theme, sidebar in CASES:
                            if theme == selected_theme:
                                result = capture_case(browser, url, out, case, width, height, theme, sidebar)
                                report["cases"].append(result)
                                print(result["case"], "errors:", len(result["errors"]), "warnings:", len(result["warnings"]), flush=True)
            finally:
                browser.close()
    except Exception as exc:
        report["errors"].append(str(exc))
    finally:
        (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return int(bool(report["errors"] or len(report["cases"]) != len(CASES)
                    or any(c["errors"] for c in report["cases"])))


if __name__ == "__main__":
    raise SystemExit(main())
