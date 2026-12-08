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

from playwright.sync_api import sync_playwright, expect

HERE = Path(__file__).resolve().parent
CASES = [(str(n), width, height, "light")
         for n in (2, 3, 5) for width, height in ((1440, 900), (390, 844))]
CASES += [("2", 1440, 900, "dark"), ("partial", 1440, 900, "light")]
NAMES = ("Strasbourg", "Mulhouse", "Colmar", "Lille", "Metz")
HEADINGS = ("O que pesa na decisão", "O que diferencia as cidades?",
            "O que ainda pode mudar a decisão", "Continuar planejamento")


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@contextlib.contextmanager
def server(repo, out, theme):
    port = free_port()
    env = dict(os.environ, QA_REPO=str(repo), PYTHONHASHSEED="0",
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


def capture_case(browser, url, out, case, width, height, theme):
    key = f"{case}-{width}-{theme}"
    folder = out / key
    folder.mkdir(exist_ok=True)
    result = {"case": key, "viewport": [width, height], "theme": theme,
              "images": [], "errors": [], "warnings": [], "sections": {}}
    context = browser.new_context(viewport={"width": width, "height": height},
                                  device_scale_factor=1, color_scheme=theme,
                                  locale="pt-BR", timezone_id="America/Sao_Paulo",
                                  reduced_motion="reduce", service_workers="block")
    # Keep browser requests on the ephemeral Streamlit origin.
    context.route("**/*", lambda route: route.continue_()
                  if route.request.url.startswith(url + "/") else route.abort())
    page = context.new_page()
    page.set_default_timeout(120_000)
    page.on("pageerror", lambda error: result["errors"].append(str(error)))
    try:
        page.goto(url + "/?case=" + case, wait_until="domcontentloaded")
        page.get_by_role("button", name="Confirmar destinos e analisar", exact=True).click()
        page.get_by_text("Minha comparação", exact=True).click()
        for heading in HEADINGS:
            expect(page.get_by_role("heading", name=heading, exact=True)).to_be_visible(timeout=120_000)
        expect(page.get_by_test_id("stException")).to_have_count(0)
        expect(page.get_by_test_id("stAlert").filter(has_text="Não foi possível carregar a análise")).to_have_count(0)
        count = 2 if case == "partial" else int(case)
        for name in NAMES[:count]:
            expect(page.get_by_role("button", name="✕ " + name, exact=True)).to_be_visible()
        cards = page.locator("article[data-base]")
        expect(cards).to_have_count(count)
        for name in NAMES[:count]:
            expect(cards.filter(has_text=name)).to_have_count(1)
        page.evaluate("document.fonts.ready")
        # Exercise the real navigation and ensure the same selected bases
        # return to the summary. No official-plan confirmation is clicked.
        page.get_by_text("Logística", exact=True).first.click()
        expect(page.get_by_role("heading", name="O que pesa na decisão", exact=True)).to_have_count(0)
        page.get_by_text("Resumo", exact=True).first.click()
        expect(cards).to_have_count(count)
        expect(page.get_by_role("heading", name=HEADINGS[-1], exact=True)).to_be_visible()
        main = page.get_by_test_id("stMain")
        expect(main).to_be_visible()
        result["geometry"] = main.evaluate("""el => ({
            clientWidth: el.clientWidth, scrollWidth: el.scrollWidth,
            clientHeight: el.clientHeight, scrollHeight: el.scrollHeight
        })""")
        if result["geometry"]["scrollWidth"] > result["geometry"]["clientWidth"] + 2:
            result["warnings"].append("Horizontal overflow in main")
        for card in cards.all():
            size = card.evaluate("""el => ({base: el.dataset.base,
                width: el.clientWidth, scrollWidth: el.scrollWidth,
                height: el.getBoundingClientRect().height})""")
            result.setdefault("cards", []).append(size)
            if size["scrollWidth"] > size["width"] + 2:
                result["warnings"].append("Horizontal card overflow: " + size["base"])

        # Real viewport screenshots, tiled with overlap inside Streamlit's
        # scroll container. No CSS overrides to expand or hide content.
        for index, heading in enumerate(HEADINGS):
            anchor = page.get_by_role("heading", name=heading, exact=True)
            top = anchor.evaluate("(el, main) => el.getBoundingClientRect().top - main.getBoundingClientRect().top + main.scrollTop", main.element_handle())
            if index + 1 < len(HEADINGS):
                next_anchor = page.get_by_role("heading", name=HEADINGS[index + 1], exact=True)
                end = next_anchor.evaluate("(el, main) => el.getBoundingClientRect().top - main.getBoundingClientRect().top + main.scrollTop", main.element_handle())
            else:
                end = result["geometry"]["scrollHeight"]
            result["sections"][heading] = round(end - top)
            start = max(0, top - 24)
            for tile in range(30):
                actual = main.evaluate("(el, y) => { el.scrollTop = y; return el.scrollTop; }", start)
                page.evaluate("new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
                filename = f"{index+1:02d}-{tile+1:02d}.png"
                page.screenshot(path=folder / filename, animations="disabled", caret="hide")
                result["images"].append(f"{key}/{filename}")
                if actual + result["geometry"]["clientHeight"] >= end - 2:
                    break
                next_start = actual + result["geometry"]["clientHeight"] - 80
                if next_start <= start + 1:
                    raise RuntimeError("Unable to scroll through comparison")
                start = next_start
            else:
                raise RuntimeError("Screenshot coverage exceeded tile limit")
        expect(page.get_by_test_id("stException")).to_have_count(0)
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
                        for case, width, height, selected_theme in CASES:
                            if theme == selected_theme:
                                result = capture_case(browser, url, out, case, width, height, theme)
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
