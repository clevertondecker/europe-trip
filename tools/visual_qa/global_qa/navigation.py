"""Drive native controls; verify content rather than assuming clicks succeeded."""
from playwright.sync_api import expect
from .scenarios import AREAS

def settled(page):
    expect(page.get_by_test_id("stApp")).to_have_attribute("data-test-script-state", "notRunning", timeout=120_000)
    expect(page.get_by_test_id("stException")).to_have_count(0)
    expect(page.get_by_test_id("stAlert").filter(has_text="Não foi possível carregar a análise")).to_have_count(0)
    expect(page.get_by_test_id("stAlert").filter(has_text="A pesquisa está temporariamente indisponível")).to_have_count(0)

def segment(page,key,label):
    control=page.locator(".st-key-"+key)
    button=control.get_by_role("button",name=label,exact=True)
    if button.count() and button.first.get_attribute("aria-pressed")=="true":
        return
    control.get_by_text(label, exact=True).click()
    settled(page)

def open_public_area(page, area):
    # A synchronous visibility probe can see the shell before the sidebar
    # renders and incorrectly conclude that the sidebar is collapsed.
    target=page.locator(".st-key-ux64_sidebar_nav_"+str(AREAS.index(area))).get_by_role("button")
    opener=page.locator('[data-testid="stSidebarCollapsedControl"],[data-testid="stExpandSidebarButton"],[data-testid="collapsedControl"]')
    if page.viewport_size["width"] >= 600:
        expect(target).to_be_visible(timeout=35_000)
    else:
        expect(target.or_(opener).filter(visible=True).first).to_be_visible(timeout=35_000)
        if not target.is_visible():
            opener.filter(visible=True).first.click()
            expect(target).to_be_visible(timeout=35_000)
    target.click()
    settled(page)

def open_scenario(page, scenario):
    open_public_area(page, scenario.area)
    segment(page,"ux64_public_task",scenario.task)
    if scenario.subtab:
        page.get_by_role("button",name="Confirmar destinos e analisar",exact=True).click()
        settled(page)
        segment(page,"ux112_active_view","Minha comparação")
        expect(page.locator('[data-base]:has([data-field="name"])')).to_have_count(scenario.base_count)
        segment(page,"ux135_area",scenario.subtab)
        if scenario.subtab != "Resumo":
            expect(page.locator('[data-base]:has([data-field="name"])')).to_have_count(0)
    for kind,key,label in scenario.steps:
        if kind=="segment":
            segment(page,key,label)
        elif kind=="button":
            page.locator(".st-key-"+key).get_by_role("button").click()
            settled(page)
        elif kind=="confirm_scope":
            page.get_by_role("button",name="Confirmar destinos e analisar",exact=True).click()
            settled(page)
        elif kind=="fill":
            field=page.locator(".st-key-"+key).get_by_role("textbox")
            field.fill(label)
            field.press("Enter")
            settled(page)
        elif kind=="expand":
            expander=page.get_by_test_id("stExpander").filter(has_text=label).first
            summary=expander.locator("summary").first
            if expander.locator("details").first.get_attribute("open") is None:
                summary.click()
            settled(page)
        elif kind=="check":
            page.locator(".st-key-"+key).get_by_role("checkbox").check()
            settled(page)
        elif kind=="slider":
            slider=page.get_by_role("slider",name=key,exact=True)
            slider.focus()
            slider.press("End")
            settled(page)
            expect(slider).to_have_attribute("aria-valuenow",label)
        elif kind=="tab":
            tab=page.get_by_role("tab",name=label,exact=True)
            tab.click()
            expect(tab).to_have_attribute("aria-selected","true")
            settled(page)
        else:
            raise ValueError("Unknown navigation step")
    main=page.get_by_test_id("stMain")
    if scenario.marker:
        expect(main.get_by_text(scenario.marker,exact=True).first).to_be_visible(timeout=120_000)
    if scenario.marker_css:
        expect(main.locator(scenario.marker_css).first).to_be_visible(timeout=120_000)
    if scenario.id in {"italy-generated","italy-fifteen"}:
        expect(main.get_by_text("Sugestão pronta. Personalize os dias abaixo; seu roteiro salvo não mudou.",exact=True)).to_be_visible()
    if scenario.fixture=="partial":
        expect(main.get_by_test_id("stAlert").filter(has_text="Prévia financeira inválida ou indisponível")).to_have_count(1)
    settled(page)
