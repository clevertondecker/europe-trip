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
    control.get_by_text(label, exact=True).click()
    settled(page)

def open_scenario(page, scenario):
    sidebar=page.locator(".st-key-ux64_sidebar_nav_"+str(AREAS.index(scenario.area)))
    sidebar.get_by_role("button").click()
    settled(page)
    segment(page,"ux64_public_task",scenario.task)
    if scenario.subtab:
        page.get_by_role("button",name="Confirmar destinos e analisar",exact=True).click()
        settled(page)
        segment(page,"ux112_active_view","Minha comparação")
        expect(page.locator('[data-base]:has([data-field="name"])')).to_have_count(2)
        segment(page,"ux135_area",scenario.subtab)
        if scenario.subtab != "Resumo":
            expect(page.locator('[data-base]:has([data-field="name"])')).to_have_count(0)
    main=page.get_by_test_id("stMain")
    # For subtab labels, a navigation widget alone is not evidence. Require
    # actual content below it (stronger domain-specific checks follow).
    if scenario.subtab in ("Logística","Custos","Rotina"):
        expect(main.locator(".st-key-ux135_area")).to_be_visible()
    else:
        expect(main.get_by_text(scenario.marker, exact=True).first).to_be_visible(timeout=120_000)
    settled(page)
