"""Drive native controls; verify content rather than assuming clicks succeeded."""
import re
from playwright.sync_api import expect
from .scenarios import AREAS

def settled(page):
    expect(page.get_by_test_id("stApp")).to_have_attribute("data-test-script-state", "notRunning", timeout=120_000)
    expect(page.get_by_test_id("stException")).to_have_count(0)
    expect(page.get_by_test_id("stAlert").filter(has_text="Não foi possível carregar a análise")).to_have_count(0)
    expect(page.get_by_test_id("stAlert").filter(has_text="A pesquisa está temporariamente indisponível")).to_have_count(0)

def segment(page,key,label):
    if key=="ux64_public_task":
        control=page.locator(".st-key-ux64_public_task, .st-key-ux64_secondary_task").filter(visible=True)
        expect(control).to_have_count(1)
    else:
        control=page.locator(".st-key-"+key)
    button=control.get_by_role("button",name=label,exact=True)
    if button.count() and button.first.get_attribute("aria-pressed")=="true":
        return
    control.get_by_text(label, exact=True).click()
    settled(page)

def set_slider_value(page, label, requested):
    # The native slider thumb does not reliably expose numeric ARIA
    # attributes in this Streamlit version. Use the actual application's
    # duration/night summary as the post-rerun oracle instead.
    if label!="Duração da lua de mel":
        raise ValueError("Unsupported duration slider: "+label)
    widget=page.get_by_test_id("stSlider").filter(
        has=page.get_by_text(label,exact=True)).filter(visible=True)
    expect(widget).to_have_count(1)
    slider=widget.get_by_role("slider")
    expect(slider).to_have_count(1)
    expect(slider).to_be_visible()
    summary=page.get_by_test_id("stMain").get_by_text(
        re.compile(r"^\d+ dias · \d+ noites · chegada e saída dependem dos voos\.$")).filter(visible=True)
    expect(summary).to_have_count(1)
    target=int(requested)
    # Domain bounds come from the production honeymoon slider (10–15).
    if not 10<=target<=15:
        raise ValueError("Requested honeymoon duration outside supported range")
    match=re.fullmatch(r"(\d+) dias · (\d+) noites · chegada e saída dependem dos voos\.",summary.inner_text().strip())
    if match is None:
        raise RuntimeError("Missing visible honeymoon duration")
    current,nights=map(int,match.groups())
    if not 10<=current<=15 or nights!=current-1:
        raise RuntimeError("Inconsistent initial honeymoon duration")
    for _ in range(abs(target-current)):
        delta=1 if target>current else -1
        slider.scroll_into_view_if_needed()
        slider.press("ArrowRight" if delta>0 else "ArrowLeft")
        current+=delta
        # This text is generated from the real st.slider return value,
        # not from the thumb, its endpoints, or synthetic session state.
        expect(summary).to_have_text(
            f"{current} dias · {current-1} noites · chegada e saída dependem dos voos.",
            timeout=15_000)
        settled(page)
    expect(summary).to_have_text(
        f"{target} dias · {target-1} noites · chegada e saída dependem dos voos.")

def close_mobile_sidebar(page):
    if page.viewport_size["width"]>=600:
        return
    # An offscreen sidebar can still be "visible" to Playwright. Measure
    # intersection with the viewport instead; do not capture an overlay
    # hiding the main content or use CSS overrides to hide it.
    intersects = """() => {
      const side=document.querySelector('[data-testid="stSidebar"]');
      if(!side) return false;
      const r=side.getBoundingClientRect(), s=getComputedStyle(side);
      return s.display!=='none' && s.visibility!=='hidden' &&
        r.width>2 && r.right>2 && r.left<innerWidth-2;
    }"""
    if page.evaluate(intersects):
        button=page.locator('[data-testid="stSidebarCollapseButton"] button,button[data-testid="stSidebarCollapseButton"]').filter(visible=True)
        expect(button.first).to_be_visible(timeout=15_000)
        button.first.click()
    page.wait_for_function("() => !("+intersects+")()",timeout=15_000)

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
    # The sidebar can already be on the requested area (notably a fresh
    # planning fixture). Avoid issuing a redundant reset to its default task
    # while the next task click is about to be sent.
    preferred={"Explorar":"Descobrir","Planejar":"Visão geral","Orçamento":"Visão financeira"}[area]
    selected=page.locator(".st-key-ux64_public_task").locator(
        'button[aria-pressed="true"],button[aria-checked="true"],button[data-state="checked"]').filter(has_text=preferred)
    if target.get_attribute("data-testid")!="stBaseButton-primary" or not selected.count():
        target.click()
    expect(target).to_have_attribute("data-testid","stBaseButton-primary",timeout=35_000)
    expect(selected).to_have_count(1,timeout=35_000)
    settled(page)
    close_mobile_sidebar(page)

def wait_for_italy_editor(page, *, applied=False):
    """Observe the destination screen before treating a click as complete.

    Streamlit can report notRunning for the preceding script before delivering
    the next delta. The actual editor state, not a generic heading or toast,
    is the synchronization barrier. Never retry the click or skip an assertion.
    """
    main=page.get_by_test_id("stMain")
    overview=main.locator(".st-key-ux121_italy_proposal").filter(visible=True)
    button=main.locator(".st-key-ita05c_apply_program").get_by_role("button")
    text=("Sugestão personalizada · você pode editar dias e experiências antes de confirmar."
          if applied else "Modelo inicial · personalize com os lugares que deseja conhecer.")
    marker=main.get_by_text(text,exact=True).filter(visible=True)
    try:
        expect(overview).to_have_count(0,timeout=30_000)
        expect(main.locator(".st-key-ux64_secondary_task").filter(visible=True)).to_have_count(1,timeout=30_000)
        expect(main.locator(".st-key-ux64_public_task").filter(visible=True)).to_have_count(0,timeout=30_000)
        expect(button).to_be_visible(timeout=30_000)
        expect(main.get_by_text("Nossa lua de mel · roteiro diário",exact=True).first).to_be_visible(timeout=30_000)
        expect(marker).to_have_count(1,timeout=30_000)
        settled(page)
        # A transient old delta must not satisfy the handoff.
        expect(overview).to_have_count(0)
        expect(marker).to_have_count(1)
        if not applied:
            expect(button).to_have_text("Montar sugestão de roteiro")
            expect(button).to_be_enabled()
    except AssertionError as exc:
        snapshot=page.evaluate("""() => {
          const main=document.querySelector('[data-testid="stMain"]');
          const text=key=>main?.querySelector('.st-key-'+key)?.innerText?.slice(0,300);
          return {script:document.querySelector('[data-testid="stApp"]')?.getAttribute('data-test-script-state'),
                  headings:[...main?.querySelectorAll('h1,h2,h3,h4')||[]].map(e=>e.innerText).slice(0,12),
                  publicTask:text('ux64_public_task'), secondaryTask:text('ux64_secondary_task'), supportTask:text('ux_improve_view'),
                  overviewButton:text('ux121_italy_proposal'), generateButton:text('ita05c_apply_program')};
        }""")
        raise AssertionError(f"Italy {'personalized' if applied else 'initial'} handoff failed: {snapshot}\n{exc}") from exc


def verify_centered_simulation_editor(page):
    """Check the actual editor geometry on every viewport, including ultrawide."""
    main=page.get_by_test_id("stMain")
    decision=main.locator(".st-key-ux137f_decision")
    controls=decision.locator(".st-key-ux137f_controls")
    result=decision.locator(".st-key-ux137f_result")
    expect(controls).to_be_visible()
    expect(result).to_be_visible()
    d,c,r=decision.bounding_box(),controls.bounding_box(),result.bounding_box()
    workspace=main.locator(".st-key-ux139_edit_workspace")
    expect(workspace).to_have_count(1)
    outer=main.locator(".block-container").evaluate("""el=>{
        const rect=el.getBoundingClientRect(), style=getComputedStyle(el);
        const left=parseFloat(style.paddingLeft)+parseFloat(style.borderLeftWidth);
        const right=parseFloat(style.paddingRight)+parseFloat(style.borderRightWidth);
        return {x:rect.x+left,width:rect.width-left-right};
    }""")
    if not (d and c and r and outer):
        raise AssertionError("UX139 missing decision geometry")
    candidate=main.get_by_test_id("stExpander").locator("summary").filter(has_text="Cidade-base e duração").count()>0
    ordered=(c["y"]>=r["y"]+r["height"]-2) if candidate else (r["y"]>=c["y"]+c["height"]-2)
    if not (ordered
            and abs(r["x"]-c["x"])<4 and abs(r["width"]-c["width"])<4
            and abs(c["x"]-d["x"])<4 and abs(c["width"]-d["width"])<4):
        raise AssertionError(f"UX145 result must precede equal-width editor: {c}, {r}")
    expected_width=min(1040,outer["width"])
    if abs(d["width"]-expected_width)>4 or abs(d["x"]+d["width"]/2-outer["x"]-outer["width"]/2)>6:
        raise AssertionError(f"UX139 editor must be centered and use available width: {d}, {outer}")
    overflow=controls.evaluate("el => el.scrollWidth-el.clientWidth")
    if overflow>2:
        raise AssertionError(f"UX139 editor has horizontal overflow: {overflow}px")


def financial_stage_tab(page, label):
    """Locate only the stage tablist, not nested editors or a stale rerun."""
    controls=page.get_by_test_id("stMain").locator(".st-key-ux137f_controls")
    stages=controls.get_by_role("tablist").filter(
        has=page.get_by_role("tab",name="Temporada europeia",exact=True))
    expect(stages).to_have_count(1,timeout=30_000)
    tab=stages.get_by_role("tab",name=label,exact=True)
    expect(tab).to_have_count(1,timeout=30_000)
    return tab


def verify_italy_simulation_edit(page, *, on_disclosure=None, require_food=False):
    """Exercise the real expanded Italy editor without adopting the official budget."""
    main=page.get_by_test_id("stMain")
    section=main.locator(".st-key-ux137f_controls .st-key-ux137f_italy_expense")
    advanced=financial_stage_tab(page,"Itália")
    summary=section.locator("summary").filter(has_text="Editar hipótese de custos italianos")
    # Playwright evaluates filter(has=...) relative to each candidate,
    # so the inner locator must not include the enclosing section path.
    field=section.get_by_test_id("stNumberInput").filter(
        has=page.get_by_text("Comida e cafés (€ por dia do casal)",exact=True)).locator("input")

    def open_editor():
        # Native tab/expander visibility may reset after a Streamlit rerun.
        # Reopen through actual user controls, then require the expanded UI.
        settled(page)
        expect(advanced).to_have_count(1)
        if advanced.get_attribute("aria-selected")!="true":
            advanced.click()
        expect(advanced).to_have_attribute("aria-selected","true")
        expect(section).to_be_visible()
        expect(summary).to_have_count(1)
        if summary.locator("..").get_attribute("open") is None:
            summary.click()
        expect(summary.locator("..")).to_have_attribute("open","")
        expect(field).to_have_count(1)
        expect(field).to_be_visible()
        expect(field).to_be_enabled()
        settled(page)
        verify_centered_simulation_editor(page)

    open_editor()
    distribution=main.locator(".st-key-ux140_italy_summary")
    expect(distribution.get_by_text("Para onde vai o dinheiro na Itália?",exact=True)).to_be_visible()
    rows=distribution.locator("details.ux141-expense")
    expect(rows.first).to_be_visible()
    d,e=distribution.bounding_box(),section.bounding_box()
    if not (d and e and d["y"]+d["height"]<=e["y"]+2):
        raise AssertionError("UX141 distribution must precede hypothesis editor")
    detail=rows.first
    expect(detail.locator(":scope > summary")).to_be_visible()
    if detail.get_attribute("open") is not None:
        detail.locator(":scope > summary").click()
    expect(detail).not_to_have_attribute("open","")
    before_rows=rows.locator(":scope > summary").all_inner_texts()
    if on_disclosure:
        on_disclosure("collapsed",detail.locator(":scope > summary"))
    detail.locator(":scope > summary").click()
    expect(detail).to_have_attribute("open","")
    expect(detail.locator(":scope > div")).to_be_visible()
    if distribution.evaluate("el => el.scrollWidth-el.clientWidth")>2:
        raise AssertionError("UX141 expanded expense detail overflows")
    if on_disclosure:
        on_disclosure("expanded",detail.locator(":scope > summary"))
    detail.locator(":scope > summary").click()
    expect(detail).not_to_have_attribute("open","")
    if require_food:
        # The handoff fixture has canonical positive food parcels.
        food=rows.filter(has=page.locator("summary").filter(has_text="Alimentação e bebidas"))
        expect(food).to_have_count(1)
        expect(food).not_to_have_attribute("open","")
        food.locator(":scope > summary").click()
        expect(food).to_have_attribute("open","")
        parcels=food.locator(".ux144-food-parts")
        expect(parcels).to_have_count(1)
        expect(parcels.get_by_text("Almoço",exact=True)).to_be_visible()
        expect(parcels.get_by_text("Jantar",exact=True)).to_be_visible()
        evidence=food.locator("details.ux143-evidence")
        expect(evidence).to_have_count(1)
        expect(evidence).not_to_have_attribute("open","")
        if distribution.evaluate("el => el.scrollWidth-el.clientWidth")>2:
            raise AssertionError("UX144 food disclosure overflows")
        if on_disclosure:
            on_disclosure("ux144-food-expanded",food.locator(":scope > summary"))
        evidence.locator(":scope > summary").click()
        expect(evidence).to_have_attribute("open","")
        expect(evidence.get_by_text("Fonte interna:",exact=False).first).to_be_visible()
        if on_disclosure:
            on_disclosure("ux144-food-evidence",evidence.locator(":scope > summary"))
        evidence.locator(":scope > summary").click()
        expect(evidence).not_to_have_attribute("open","")
        food.locator(":scope > summary").click()
        expect(food).not_to_have_attribute("open","")
        expect(rows.locator(":scope > summary")).to_have_text(before_rows,use_inner_text=True)
    samples=section.locator("summary").filter(has_text="Referências de bilhetes e fontes (amostras, não despesas adicionais)")
    expect(samples).to_have_count(1)
    expect(samples.locator("..")).not_to_have_attribute("open","")
    samples.click()
    expect(samples.locator("..")).to_have_attribute("open","")
    expect(samples.locator("..").get_by_role("link",name="Consultar fonte").first).to_be_visible()
    if on_disclosure:
        on_disclosure("sources",samples)
    samples.click()
    comparison=main.locator(".st-key-fin05c_comparison")
    metrics=comparison.get_by_test_id("stMetricValue")
    expect(metrics).to_have_count(2)
    before=metrics.all_inner_texts()
    # Open the real research expander, without editing or applying a hypothesis.
    research=section.locator("summary").filter(has_text="Comparar hospedagens e personalizar custos")
    expect(research).to_have_count(1)
    expect(research.locator("..")).not_to_have_attribute("open","")
    research.click()
    panel=research.locator("..")
    expect(panel).to_have_attribute("open","")
    expect(panel.get_by_text("Cidade para comparar hospedagens",exact=True)).to_be_visible()
    expect(panel.get_by_text(re.compile(r"^Referências disponíveis · \d+ noite\(s\)$"))).to_be_visible()
    table=panel.get_by_test_id("stDataFrame").filter(visible=True)
    expect(table).to_have_count(1)
    expect(table).to_be_visible()
    expect(panel.get_by_text("Estadia = diária × noites, sem taxas.",exact=False)).to_be_visible()
    if panel.evaluate("el => el.scrollWidth-el.clientWidth")>2:
        raise AssertionError("UX143 lodging research panel overflows")
    if on_disclosure:
        on_disclosure("ux143-lodging-comparison",table)
    research.click()
    expect(panel).not_to_have_attribute("open","")
    expect(metrics).to_have_text(before)
    expect(rows.locator(":scope > summary")).to_have_text(before_rows,use_inner_text=True)
    preview=section.get_by_text(re.compile(r"^Subtotal parcial: .*A verba histórica permanece integralmente; faltam"))
    expect(preview).to_be_visible()
    previous=preview.inner_text()
    # These are synthetic user-entered hypotheses, not researched prices.
    initial=field.input_value().strip().replace(",",".")
    value="85" if initial and float(initial)==75 else "75"
    field.fill(value)
    field.press("Enter")
    expect(field).to_have_value(re.compile(rf"^{value}(?:[.,]0+)?$"))
    expect(preview).not_to_have_text(previous,timeout=30_000)
    # UX140 must retain the selected tab after the input rerun.
    settled(page)
    expect(advanced).to_have_attribute("aria-selected","true")
    open_editor()
    expect(field).to_have_value(re.compile(rf"^{value}(?:[.,]0+)?$"))
    expect(preview).to_be_visible()
    expect(preview).not_to_have_text(previous,timeout=30_000)
    expect(metrics).to_have_text(before)
    # Compare the same rendered-text representation as all_inner_texts().
    expect(rows.locator(":scope > summary")).to_have_text(before_rows,use_inner_text=True)
    # A partial, unconfirmed hypothesis updates its preview, not the saved
    # itinerary or the official/alternative totals. FIN03B AppTest covers consent.
    verify_centered_simulation_editor(page)
    return value


def verify_stage_distribution(page, stage, *, custom, on_disclosure=None):
    main=page.get_by_test_id("stMain")
    key="stay" if stage=="Temporada europeia" else "general"
    summary=main.locator(".st-key-ux140_"+key+"_summary")
    # The official distribution now inherits its context from the stage
    # summary. The alternative still labels its distribution explicitly.
    expect(summary.get_by_text(re.compile(r"^Roteiro salvo:"))).to_be_visible()
    alternative_distribution=summary.get_by_text("Distribuição da alternativa financeira",exact=True)
    if custom:
        expect(summary.get_by_text(re.compile(r"^Nesta alternativa:"))).to_be_visible()
        expect(alternative_distribution).to_be_visible()
    else:
        expect(alternative_distribution).to_have_count(0)
        expect(summary.get_by_text(re.compile(r"^Nesta alternativa:"))).to_have_count(0)
    details=summary.locator("details.ux142-expense")
    expect(details).to_have_count(4 if key=="stay" else 2)
    first=details.first
    expect(first).to_be_visible()
    if first.get_attribute("open") is not None:
        first.locator(":scope > summary").click()
    expect(first).not_to_have_attribute("open","")
    before=details.locator(":scope > summary").all_inner_texts()
    if on_disclosure:
        on_disclosure("ux142-"+key+"-collapsed",first.locator(":scope > summary"))
    first.locator(":scope > summary").click()
    expect(first).to_have_attribute("open","")
    expect(first.locator(":scope > div")).to_be_visible()
    if summary.evaluate("el => el.scrollWidth-el.clientWidth")>2:
        raise AssertionError("UX142 disclosure overflows")
    if on_disclosure:
        on_disclosure("ux142-"+key+"-expanded",first.locator(":scope > summary"))
    first.locator(":scope > summary").click()
    expect(first).not_to_have_attribute("open","")
    expect(details.locator(":scope > summary")).to_have_text(before,use_inner_text=True)
    if key=="stay":
        expect(summary.get_by_text("Caução reembolsável fora do subtotal:",exact=False)).to_be_visible()
    else:
        expect(summary.get_by_text("Reserva de emergência (não é consumo):",exact=False)).to_be_visible()
        expect(summary.get_by_text("Ajustes de conciliação (não são despesas):",exact=False)).to_be_visible()


def verify_financial_handoffs(page, fixture, *, on_disclosure=None):
    """Real dashboard/quote CTAs and native tabs, without injecting session state."""
    from .fixtures import build_fixture
    from .journey import choose
    from financial_quote_handoff import load_housing_references, window_for_days, PUBLIC_KINDS
    from housing_finance_ui import LABELS
    main=page.get_by_test_id("stMain")
    controls=main.locator(".st-key-ux137f_controls")
    def tab(label):
        return financial_stage_tab(page,label)
    def active(label):
        settled(page)
        expect(tab(label)).to_have_attribute("aria-selected","true",timeout=30_000)
    def click(key):
        button=main.locator(".st-key-"+key).get_by_role("button")
        expect(button).to_be_visible()
        button.click()
        settled(page)
    def dashboard():
        segment(page,"ux64_public_task","Visão financeira")
        expect(main.locator(".st-key-fin05a_dashboard")).to_be_visible()
    click("fin06b1_card_italy")
    active("Itália")
    value=verify_italy_simulation_edit(page,on_disclosure=on_disclosure,require_food=True)
    click("fin05c_open_quotes")
    expect(main.locator(".st-key-fin05d_context").get_by_text("Alternativa simulada",exact=True)).to_be_visible()
    plan,_=build_fixture(fixture)
    window=window_for_days(plan,plan["total_days"]-plan["italy_days"],plan["italy_days"])
    research,rows=load_housing_references(window,plan["plan_id"])
    city="nancy"
    names={r["id"]:r["name"] for r in research["cities"]}
    choose(page,main.locator(".st-key-fin05d_city_alternative"),names[city])
    ordered=sorted((r for r in rows if r["base_id"]==city),
                   key=lambda r:(not r["applicable"],r.get("property_key") or r["id"],r["kind"],r["id"]))
    number,row=next((i,r) for i,r in enumerate(ordered,1)
                    if r["applicable"] and r["amount"] is not None and r["kind"] in PUBLIC_KINDS)
    # Both the baseline and candidate must choose the same numbered observation.
    control=main.locator(".st-key-fin05d_selected_alternative")
    prefix=f'Ref. {number:02d} · {row["name"]}'
    cards=main.locator(".ux137f-quote-values[data-quote-label]")
    label=prefix+" · "+LABELS[row["kind"]]
    if cards.count():
        price=f'{row["currency"]} {row["amount"]:,.2f} / '+("mês exibido" if row["kind"]=="preliminary_monthly" else row["unit"])
        label=prefix+" · "+price+" · "+LABELS[row["kind"]]
    choose(page,control,label)
    click("fin05d_send_reference")
    active("Temporada europeia")
    expect(controls.get_by_text("Imóvel encaminhado de Cotações: revise as condições nesta etapa.",exact=False)).to_be_visible()
    verify_stage_distribution(page,"Temporada europeia",custom=True,on_disclosure=on_disclosure)
    tab("Itália").click()
    active("Itália")
    section=controls.locator(".st-key-ux137f_italy_expense")
    summary=section.locator("summary").filter(has_text="Editar hipótese de custos italianos")
    if summary.locator("..").get_attribute("open") is None:
        summary.click()
    field=section.get_by_test_id("stNumberInput").filter(
        has=page.get_by_text("Comida e cafés (€ por dia do casal)",exact=True)).locator("input")
    expect(field).to_be_visible()
    expect(field).to_have_value(re.compile(rf"^{value}(?:[.,]0+)?$"))
    verify_centered_simulation_editor(page)
    dashboard()
    click("fin06b1_card_flight")
    click("fin06b1_confirm_review")
    active("Geral")
    verify_stage_distribution(page,"Geral",custom=True,on_disclosure=on_disclosure)
    dashboard()
    click("fin06b1_card_food")
    click("fin06b1_confirm_review")
    active("Temporada europeia")
    expect(controls.get_by_text("Informe seu consumo e compare. Adotar é uma ação separada.",exact=True)).to_be_visible()
    verify_centered_simulation_editor(page)


def verify_simulation_mode(page, fixture, *, changed, plan=None, on_step=None, leave_changed=True):
    """QA-B2: actual native input, projection scope, round trip and reset.

    Uses the same synthetic plan as the capture; never injects widget/session
    values, never assumes a monetary delta merely from a changed scope.
    """
    from .fixtures import build_fixture
    if plan is None:
        plan,_=build_fixture(fixture)
    def checkpoint(label):
        if on_step is not None:
            on_step(label)
    days=plan["total_days"]-plan["italy_days"]
    italy=plan["italy_days"]
    main=page.get_by_test_id("stMain")
    toggle_widget=main.locator(".st-key-ux127_custom_simulation")
    toggle=toggle_widget.get_by_role("checkbox")
    toggle_label=toggle_widget.locator("label").filter(has=page.get_by_role("checkbox"))
    comparison=main.locator(".st-key-fin05c_comparison")
    estimate=main.locator(".st-key-fin04b_primary_estimate")
    duration=main.locator(".st-key-unified_stay").get_by_role("slider")
    def select_stay():
        tab=financial_stage_tab(page,"Temporada europeia")
        if tab.get_attribute("aria-selected")!="true":
            tab.click()
        expect(tab).to_have_attribute("aria-selected","true")
        settled(page)

    def open_duration():
        summary=main.get_by_test_id("stExpander").locator("summary").filter(has_text="Cidade-base e duração")
        if summary.count():
            expect(summary).to_have_count(1)
            expect(summary).to_be_visible()
            if summary.locator("..").get_attribute("open") is None:
                summary.click()
            expect(summary.locator("..")).to_have_attribute("open","")
        expect(duration).to_be_visible(timeout=30_000)

    def set_mode(custom):
        expect(toggle).to_be_visible(timeout=30_000)
        if toggle.is_checked()!=custom:
            # React Aria renders the input inside the visible clickable label.
            # Interact with the same surface a user clicks; never force the input.
            expect(toggle_label).to_have_count(1)
            expect(toggle_label).to_be_visible()
            toggle_label.click()
        if custom:
            expect(toggle).to_be_checked()
            expect(comparison.get_by_text("Roteiro atual × alternativa",exact=True)).to_be_visible(timeout=30_000)
            # The stay slider is mounted in a different tab. Its accessibility
            # role is only exposed after selecting that tab below.
        else:
            expect(toggle).not_to_be_checked()
            expect(estimate.get_by_text("Roteiro atual · dois adultos · a meta não limita o cálculo.",exact=True)).to_be_visible(timeout=30_000)
            expect(comparison.get_by_text("Roteiro atual × alternativa",exact=True)).to_have_count(0,timeout=30_000)

        settled(page)
        select_stay()
        open_duration()
        expect(duration).to_have_count(1,timeout=30_000)
        expect(duration).to_be_visible()
        if custom:
            expect(duration).to_be_enabled(timeout=30_000)
        else:
            expect(duration).to_be_disabled(timeout=30_000)

    def scope(expected_days):
        return f"{italy+expected_days} dias · Itália {italy} · base {expected_days}"

    def pair(alternative_days):
        expect(comparison.get_by_text("Roteiro atual",exact=True).filter(visible=True)).to_be_visible()
        expect(comparison.get_by_text("Alternativa simulada",exact=True).filter(visible=True)).to_be_visible()
        expect(comparison.get_by_test_id("stMetric")).to_have_count(2,timeout=30_000)
        # Verify each card independently, including the full duration suffix
        # of the compact city/duration caption. Do not accept the wrong card.
        for key,expected_days in (("current",days),("alternative",alternative_days)):
            card=comparison.locator(".st-key-ux137f_compare_"+key)
            expect(card).to_have_count(1)
            duration_pattern=re.compile(r"^.+ · "+re.escape(scope(expected_days))+r"$")
            expect(card.get_by_text(duration_pattern)).to_have_count(1,timeout=30_000)
            expect(card.get_by_text(duration_pattern)).to_be_visible()
        metrics=comparison.get_by_test_id("stMetricValue")
        expect(metrics).to_have_count(2)
        return metrics.first.inner_text()

    # Explicitly enter read-only; FIN06B1 can default first entry to editing.
    set_mode(False)
    checkpoint("official")
    if not changed:
        controls=main.locator(".st-key-ux137f_controls")
        result=main.locator(".st-key-ux137f_result")
        expect(controls).to_be_visible()
        expect(result).to_be_visible()
        c,r=controls.bounding_box(),result.bounding_box()
        if not (c and r and c["y"]>=r["y"]+r["height"]-2):
            raise AssertionError("UX139 official projection must precede read-only controls")
        verify_stage_distribution(page,"Temporada europeia",custom=False)
        financial_stage_tab(page,"Geral").click()
        settled(page)
        expect(financial_stage_tab(page,"Geral")).to_have_attribute("aria-selected","true")
        verify_stage_distribution(page,"Geral",custom=False)
        financial_stage_tab(page,"Itália").click()
        settled(page)
        expect(financial_stage_tab(page,"Itália")).to_have_attribute("aria-selected","true")
        summary=main.locator(".st-key-ux140_italy_summary")
        expect(summary.get_by_text("Valores considerados no roteiro salvo",exact=True)).to_be_visible()
        expect(summary.get_by_text("Valores considerados na alternativa financeira",exact=True)).to_have_count(0)
        details=summary.locator("details.ux141-expense")
        expect(details.first).to_be_visible()
        # Compare semantic DOM text; mobile reflow can change innerText line breaks.
        before=details.locator(":scope > summary").all_text_contents()
        first=details.first
        if first.get_attribute("open") is None:
            first.locator(":scope > summary").click()
        expect(first).to_have_attribute("open","")
        expect(first.locator(":scope > div")).to_be_visible()
        if summary.evaluate("el => el.scrollWidth-el.clientWidth")>2:
            raise AssertionError("UX141 official details overflow")
        first.locator(":scope > summary").click()
        expect(first).not_to_have_attribute("open","")
        expect(details.locator(":scope > summary")).to_have_text(before)
        expect(toggle).not_to_be_checked()
        return
    set_mode(True)
    initial_current=pair(days)
    target=days+1 if days<80 else days-1
    def alter():
        select_stay()
        open_duration()
        duration.scroll_into_view_if_needed()
        duration.press("ArrowRight" if target>days else "ArrowLeft")
        expect(main.get_by_text(re.compile(rf"^Dias de consumo: {target} · noites de hospedagem:")).filter(visible=True)).to_have_count(1,timeout=30_000)
        if pair(target)!=initial_current:
            raise AssertionError("Current projection changed while editing the alternative")
        settled(page)
        expect(main.locator(".st-key-ux140_stay_summary").get_by_text(
            re.compile(rf"^Nesta alternativa · .+ · {target} dias na base$"))).to_be_visible()
    alter()
    checkpoint("changed")
    # Explicit navigation away and back, same browser/session.
    segment(page,"ux64_public_task","Visão financeira")
    expect(main.locator(".st-key-fin05a_dashboard")).to_be_visible(timeout=30_000)
    segment(page,"ux64_public_task","Simulações")
    expect(toggle).to_be_checked(timeout=30_000)
    if pair(target)!=initial_current:
        raise AssertionError("Returning to the simulation changed current projection")
    expect(financial_stage_tab(page,"Temporada europeia")).to_have_attribute("aria-selected","true")
    open_duration()
    expect(main.get_by_text(re.compile(rf"^Dias de consumo: {target} · noites de hospedagem:")).filter(visible=True)).to_have_count(1,timeout=30_000)
    checkpoint("returned")
    main.locator(".st-key-fin06b1_reset_alternative").get_by_role("button").click()
    settled(page)
    select_stay()
    open_duration()
    expect(main.get_by_text(re.compile(rf"^Dias de consumo: {days} · noites de hospedagem:")).filter(visible=True)).to_have_count(1,timeout=30_000)
    if pair(days)!=initial_current:
        raise AssertionError("Reset changed the current projection")
    settled(page)
    checkpoint("reset")
    # Standalone visual captures keep the changed alternative. The integrated
    # journey ends with the actual reset, without another edit.
    if leave_changed:
        alter()
    verify_centered_simulation_editor(page)
    result=main.locator(".st-key-ux137f_result")
    delta=main.locator(".st-key-ux137f_delta")
    expect(delta).to_be_visible()
    expect(delta.get_by_text(re.compile(r"^Diferença aritmética dos subtotais parciais:"))).to_be_visible()
    # Assert the primary financial pair and delta stay in the decision panel,
    # while secondary provenance is below it, not in each summary card.
    expect(result.get_by_test_id("stMetric")).to_have_count(2)
    expect(result.get_by_text("Escopo, câmbio e fontes dos dois roteiros",exact=True)).to_have_count(0)
    audit=main.get_by_test_id("stExpander").locator("summary").filter(has_text="Detalhes financeiros e auditoria")
    if audit.count():
        expect(audit).to_have_count(1)
        if audit.locator("..").get_attribute("open") is None:
            audit.click()
        expect(main.locator(".st-key-ux145_comparison_audit").get_by_text("Escopo, câmbio e fontes dos dois roteiros",exact=True)).to_be_visible()
        audit.click()
    else:
        expect(main.locator(".st-key-ux137f_comparison_details").get_by_text("Escopo, câmbio e fontes dos dois roteiros",exact=True)).to_be_visible()


def verify_ux138b_highlights(page,highlights):
    """Measure the rendered layout and identities, not merely CSS classes."""
    page.evaluate("async () => {await document.fonts.ready}")
    geometry=highlights.evaluate("""root=>{
        const box=el=>{const r=el.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,b:r.bottom,r:r.right};};
        const cards=[...root.querySelectorAll('.ux138b-destination-card')].map(card=>({
            dest:card.dataset.destination,...box(card),pairs:[...card.querySelectorAll('.ux138b-pair')].map(pair=>({
                bases:[pair.dataset.baseFirst,pair.dataset.baseSecond],
                slots:[...pair.querySelectorAll('.ux138a-direction')].map(slot=>({
                    dest:slot.dataset.destination,role:slot.dataset.role,level:slot.dataset.level,...box(slot),
                    missing:[...slot.querySelectorAll('.ux138b-not-displayed')].map(x=>({base:x.dataset.missingBase??null,text:x.innerText})),
                    delta:!!slot.querySelector('.ux138a-delta'),
                    bars:[...slot.querySelectorAll('.ux138a-duration')].map(row=>{
                        const track=row.querySelector('.ux138b-track'),fill=track.firstElementChild;
                        return {base:row.dataset.base,minutes:Number(row.dataset.minutes),semantics:row.dataset.semantics,
                            ...box(track),fill:box(fill).w,color:getComputedStyle(fill).backgroundColor};
                    })
                }))
            }))
        }));
        return {...box(root),scale:Number(root.dataset.scaleMinutes),overflow:root.scrollWidth-root.clientWidth,cards};
    }""")
    cards=geometry["cards"]
    if not cards or geometry["scale"]<=0 or geometry["overflow"]>2:
        raise AssertionError(f"UX138B missing/overflowing highlights: {geometry}")
    if len({c["dest"] for c in cards})!=len(cards):
        raise AssertionError("UX138B destination rendered more than once")
    tracks=[]
    for index,card in enumerate(cards):
        if abs(card["x"]-geometry["x"])>2 or abs(card["w"]-geometry["w"])>2:
            raise AssertionError(f"UX138B destination is not full-width: {card}")
        if index and card["y"]<cards[index-1]["b"]-2:
            raise AssertionError("UX138B destinations overlap or share a row")
        identities=set()
        for pair in card["pairs"]:
            identity=tuple(pair["bases"])
            if identity in identities or len(set(identity))!=2:
                raise AssertionError(f"UX138B duplicate/invalid pair: {pair}")
            identities.add(identity)
            ida,retorno=pair["slots"]
            if [ida["role"],retorno["role"]]!=["outbound","inbound"] or abs(ida["w"]-retorno["w"])>2:
                raise AssertionError(f"UX138B invalid direction slots: {pair}")
            if geometry["w"]>=640:
                if abs(ida["y"]-retorno["y"])>2 or retorno["x"]<ida["r"]-2:
                    raise AssertionError(f"UX138B directions not side by side: {pair}")
            elif abs(ida["x"]-retorno["x"])>2 or retorno["y"]<ida["b"]-2:
                raise AssertionError(f"UX138B directions not stacked: {pair}")
            for slot in pair["slots"]:
                if slot["dest"]!=card["dest"]:
                    raise AssertionError("UX138B direction attached to the wrong destination")
                bars=slot["bars"]
                missing=slot["missing"]
                # DATA UX138C must render both bases independently. Missing
                # rows cannot carry zero/fake bars or a quantitative advantage.
                if slot["level"]=="not_displayed":
                    raise AssertionError(f"UX138C incomplete live direction: {slot}")
                if sorted([b["base"] for b in bars]+[m["base"] for m in missing])!=sorted(identity):
                    raise AssertionError(f"UX138C invalid base coverage: {slot}")
                if [b["base"] for b in bars]!=[b for b in identity if b in {v["base"] for v in bars}]:
                    raise AssertionError(f"UX138B mixed/reordered bases: {slot}")
                if any(not any(label in m["text"] for label in ("Sem referência pesquisada","Contexto insuficiente")) for m in missing):
                    raise AssertionError(f"UX138C misleading missing state: {slot}")
                if len(bars)!={"partial":1,"unavailable":0}.get(slot["level"],2):
                    raise AssertionError(f"UX138C wrong number of available references: {slot}")
                if len(bars)==2 and (abs(bars[0]["x"]-bars[1]["x"])>2 or abs(bars[0]["w"]-bars[1]["w"])>2 or bars[1]["y"]<=bars[0]["y"]):
                    raise AssertionError(f"UX138B unaligned vertical bars: {bars}")
                if slot["level"]!="quantitative" and (slot["delta"] or any(b["color"]=="rgb(57, 132, 107)" for b in bars)):
                    raise AssertionError(f"UX138B quantitative advantage on limited references: {slot}")
                for bar in bars:
                    if bar["w"]<=0 or abs(bar["fill"]-bar["w"]*bar["minutes"]/geometry["scale"])>2:
                        raise AssertionError(f"UX138B misleading duration scale: {bar}")
                    tracks.append(bar["w"])
    if not tracks or max(tracks)-min(tracks)>2:
        raise AssertionError(f"UX138B inconsistent track widths: {tracks}")
    for region in highlights.locator('[data-region="true"]').all():
        expect(region.locator(".ux138b-region-header")).to_be_visible()
        if region.locator(".ux138a-shared-delta").count():
            expect(region.locator(".ux138b-region-header")).to_contain_text("Diferenças individuais, não somadas.")


def verify_ux138b_gallery(page):
    """Validate native gallery rows, ordered comparable blocks and interactions."""
    page.evaluate("async () => {await document.fonts.ready}")
    main=page.get_by_test_id("stMain")
    galleries=main.locator('[class*="st-key-ux99_base_gallery_"]').filter(visible=True)
    expect(galleries.first).to_be_visible()
    mobile=page.viewport_size["width"]<=640
    for gallery in galleries.all():
        cards=gallery.locator('[class*="st-key-ux96_city_"]')
        expect(cards.first).to_be_visible()
        data=gallery.evaluate("""root=>{
            const box=el=>{const r=el.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,b:r.bottom,r:r.right};};
            const rows=[...root.querySelectorAll('[data-testid="stHorizontalBlock"]')];
            const cards=[...root.querySelectorAll('[class*="st-key-ux96_city_"]')];
            return cards.map(card=>{
                const row=card.closest('[data-testid="stHorizontalBlock"]');
                const distribution=card.querySelector('[aria-label="Distribuição dos destinos por tempo de ida"]');
                const gap=[...card.querySelectorAll('strong')].find(el=>el.innerText.startsWith('Pesquisa complementar ·'));
                const header=card.querySelector('.ux96-city-header');
                const border=card.querySelector('[data-testid="stVerticalBlockBorderWrapper"]:has(.ux96-city-header)')??card;
                return {id:[...card.classList].find(c=>c.startsWith('st-key-ux96_city_')),
                    row:rows.indexOf(row),rowBox:row?box(row):null,...box(border),
                    header:header?box(header):null,distribution:distribution?box(distribution):null,
                    gap:gap?box(gap):null,overflow:Math.max(card.scrollWidth-card.clientWidth,border.scrollWidth-border.clientWidth)};
            });
        }""")
        if len(data)!=cards.count() or len({c["id"] for c in data})!=len(data):
            raise AssertionError(f"UX138B duplicate gallery identities: {data}")
        for idx,card in enumerate(data):
            row=card["rowBox"]
            if row is None or card["overflow"]>3 or card["x"]<row["x"]-3 or card["r"]>row["r"]+3:
                raise AssertionError(f"UX138B gallery overflow: {card}")
            if card["gap"] and card["distribution"] and card["gap"]["y"]<card["distribution"]["b"]-2:
                raise AssertionError(f"UX138B research notes precede comparable bars: {card}")
            if idx%2==0:
                if idx and (card["row"]==data[idx-2]["row"] or card["y"]<max(c["b"] for c in data[idx-2:idx])-3):
                    raise AssertionError(f"UX138B independent rows not preserved: {data}")
                if abs(card["x"]-row["x"])>3 or (idx and abs(card["w"]-data[0]["w"])>3):
                    raise AssertionError(f"UX138B orphan/first column width or alignment: {card}")
            else:
                first=data[idx-1]
                if card["row"]!=first["row"] or abs(card["w"]-first["w"])>3:
                    raise AssertionError(f"UX138B gallery pair width/row: {first}, {card}")
                if mobile:
                    if abs(card["x"]-first["x"])>3 or card["y"]<first["b"]-3:
                        raise AssertionError(f"UX138B gallery mobile order: {first}, {card}")
                else:
                    if abs(card["y"]-first["y"])>3 or card["x"]<first["r"]-3:
                        raise AssertionError(f"UX138B gallery row alignment: {first}, {card}")
                    if abs(card["b"]-first["b"])>3:
                        raise AssertionError(f"UX138B gallery outer heights differ: {first}, {card}")
                    # Variable header/credit content may wrap; research notes
                    # must never be responsible for moving equivalent bars.
                    if first["distribution"] and card["distribution"]:
                        header_offset=(card["header"]["b"]-first["header"]["b"]) if card["header"] and first["header"] else 0
                        delta=card["distribution"]["y"]-first["distribution"]["y"]
                        if abs(delta-header_offset)>40:
                            raise AssertionError(f"UX138B comparable blocks displaced: {first}, {card}")
        for card in cards.all():
            expect(card.get_by_role("checkbox",name="Selecionar para comparar")).to_be_visible()
            expect(card.get_by_role("button",name="Conhecer cidade",exact=True)).to_be_visible()
            expect(card.get_by_role("checkbox",name="Detalhes da pesquisa e fontes")).to_be_visible()
    # Exercise and restore native widget state, leaving the capture comparable.
    card=galleries.first.locator('[class*="st-key-ux96_city_"]').first
    details=card.get_by_role("checkbox",name="Detalhes da pesquisa e fontes")
    was_open=details.is_checked()
    toggle_gallery_checkbox(page,details,not was_open)
    toggle_gallery_checkbox(page,details,was_open)


def toggle_gallery_checkbox(page,checkbox,checked):
    # React Aria renders a visually hidden input inside a visible label.
    # Use the actual keyboard interaction, not force clicks or DOM mutation.
    expect(checkbox).to_be_enabled()
    if checkbox.is_checked()!=checked:
        checkbox.press("Space")
        settled(page)
    expect(checkbox).to_be_checked(checked=checked)


def verify_ux138b_selection(page):
    """Exercise selection after screenshots, so feedback cannot skew paired images."""
    cards=page.get_by_test_id("stMain").locator('[class*="st-key-ux99_base_gallery_"] [class*="st-key-ux96_city_"]')
    selection=None
    for card in cards.all():
        checkbox=card.get_by_role("checkbox",name="Selecionar para comparar")
        if checkbox.is_enabled():
            selection=checkbox
            break
    if selection is None:
        raise AssertionError("UX138B no enabled gallery selection")
    before=selection.is_checked()
    toggle_gallery_checkbox(page,selection,not before)
    toggle_gallery_checkbox(page,selection,before)


def open_scenario(page, scenario, *, on_disclosure=None):
    open_public_area(page, scenario.area)
    segment(page,"ux64_public_task",scenario.task)
    # A generic notRunning may refer to the preceding rerun. Require the
    # canonical public task and actual organizer controls before interacting.
    if scenario.area=="Planejar" and scenario.task=="Organizar":
        main=page.get_by_test_id("stMain")
        expect(main.locator(".st-key-flow_active_stage")).to_be_visible(timeout=35_000)
        expect(main.locator(".st-key-ux120_mode")).to_be_visible(timeout=35_000)
        settled(page)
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
            button=page.locator(".st-key-"+key).get_by_role("button")
            if key=="ux121_italy_proposal":
                button.click()
                wait_for_italy_editor(page)
            elif key=="ita05c_apply_program":
                wait_for_italy_editor(page)
                button.click()
                wait_for_italy_editor(page,applied=True)
            else:
                button.click()
                settled(page)
        elif kind=="confirm_scope":
            page.get_by_role("button",name="Confirmar destinos e analisar",exact=True).click()
            settled(page)
        elif kind=="fill":
            field=page.locator(".st-key-"+key).get_by_role("textbox")
            field.fill(label)
            field.press("Enter")
            settled(page)
        elif kind=="expand_exact":
            summary=page.get_by_test_id("stMain").locator("summary").filter(has=page.get_by_text(label,exact=True)).filter(visible=True)
            expect(summary).to_have_count(1,timeout=30_000)
            if summary.locator("..").get_attribute("open") is None:
                summary.click()
            expect(summary.locator("..")).to_have_attribute("open","")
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
            set_slider_value(page,key,label)
        elif kind=="financial_handoffs":
            verify_financial_handoffs(page,scenario.fixture,on_disclosure=on_disclosure)
        elif kind=="simulation":
            if key not in ("official","changed"):
                raise ValueError("Unknown QA-B2 simulation mode")
            verify_simulation_mode(page,scenario.fixture,changed=key=="changed")
        elif kind=="outing_consultation":
            main=page.get_by_test_id("stMain")
            summaries=main.get_by_test_id("stExpander").locator("summary")
            def disclosure(title):
                return summaries.filter(has=page.get_by_text(title,exact=True))
            compact=disclosure("Custos dos passeios")
            legacy=disclosure("Detalhes financeiros e auditoria")
            expect(compact.or_(legacy).first).to_be_visible(timeout=30_000)
            labels=("Custos dos passeios",) if compact.count() else (
                "Detalhes financeiros e auditoria","Origem, substituição e referências dos passeios")
            for title in labels:
                summary=disclosure(title)
                expect(summary).to_have_count(1)
                expect(summary).to_be_visible()
                if summary.locator("..").get_attribute("open") is None:
                    summary.click()
                expect(summary.locator("..")).to_have_attribute("open","")
                settled(page)
            if compact.count():
                expect(main.get_by_text("Consultar passeio ou viagem",exact=True)).to_be_visible()
                expect(main.locator('[class*="st-key-ux146_selected_outing_detail_"]').filter(visible=True)).to_have_count(1)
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
        # The initial-to-applied transition is proved by the persistent,
        # generation-specific caption and actual timeline, not an arbitrary
        # stAlert (which may belong to a hidden tab or vanish on rerun).
        expect(main.get_by_text("Sugestão personalizada · você pode editar dias e experiências antes de confirmar.",exact=True).filter(visible=True)).to_have_count(1,timeout=30_000)
        expected_days=15 if scenario.id=="italy-fifteen" else 10
        expect(main.get_by_text(re.compile(rf"^{expected_days} dias · {expected_days-1} noites · \d+ hospedagens$")).filter(visible=True)).to_have_count(1,timeout=30_000)
        days=main.locator("strong").filter(has_text=re.compile(r"^Dia \d{2} ·")).filter(visible=True)
        expected=[re.compile(rf"^Dia {number:02d} ·\s+\S") for number in range(1,expected_days+1)]
        expect(days).to_have_text(expected,timeout=30_000)
        controls=main.locator(".st-key-ux137e_trip_controls").filter(visible=True)
        expect(controls).to_have_count(1)
        expect(controls.get_by_test_id("stSlider")).to_have_count(1)
        expect(controls.locator(".st-key-italy_honeymoon_variant")).to_have_count(1)
        impact=controls.locator(".st-key-ux137e_duration_impact")
        expect(impact.get_by_test_id("stMetric")).to_have_count(3)
        expect(impact.get_by_test_id("stMetricValue").first).to_have_text(f"{expected_days} dias")
        generation=main.locator(".st-key-ux137e_generation").filter(visible=True)
        expect(generation.locator(".st-key-ita05c_apply_program")).to_have_count(1)
        if page.viewport_size["width"]>=1200:
            control_box=controls.bounding_box()
            generation_box=generation.bounding_box()
            if not (control_box and generation_box and generation_box["x"]>control_box["x"]
                    and abs(generation_box["y"]-control_box["y"])<40):
                raise AssertionError("UX137E decision panels must share the desktop row")
        elif page.viewport_size["width"]<=780:
            control_box=controls.bounding_box()
            generation_box=generation.bounding_box()
            if not (control_box and generation_box
                    and generation_box["y"]>=control_box["y"]+control_box["height"]-2
                    and abs(generation_box["x"]-control_box["x"])<4
                    and abs(generation_box["width"]-control_box["width"])<4):
                raise AssertionError("UX137E decision panels must stack at full equal width on mobile")
        expect(main.locator(".ux137e-day-type").filter(visible=True)).to_have_count(expected_days)
        wait_for_italy_editor(page,applied=True)
        expect(days).to_have_text(expected,timeout=30_000)
    if scenario.id=="italy-fifteen":
        # Streamlit can reuse 15 existing DOM nodes while rerendering
        # their contents. A count assertion followed by a synchronous
        # snapshot can observe a transient mix of old and new headings.
        # Wait for the ordered texts as one condition, not just the count.
        settled(page)
        expect(main.get_by_text(re.compile(
            r"^15 dias · 14 noites · \d+ hospedagens$")).filter(visible=True)
        ).to_have_count(1,timeout=30_000)
        days=main.locator("strong").filter(has_text=re.compile(r"^Dia \d{2} ·")).filter(visible=True)
        expected=[re.compile(rf"^Dia {number:02d} ·\s+\S") for number in range(1,16)]
        expect(days).to_have_text(expected,timeout=30_000)
        settled(page)
        # Recheck the exact ordered sequence after the app settles.
        expect(days).to_have_text(expected,timeout=30_000)
    if scenario.id=="simulations-custom":
        verify_italy_simulation_edit(page,on_disclosure=on_disclosure)
    if scenario.id=="finance":
        # The details grouping is presentation only: each native disclosure
        # remains mounted once, with its original label and controls.
        detail_labels={
            "costs":("As duas etapas da viagem","Custos dos passeios"),
            "evidence":("Composição detalhada das despesas","Memória das demais despesas","Custos pendentes e condições"),
            "history":("Conciliação e referências consideradas","Consultar histórico e conciliação"),
        }
        if main.locator(".st-key-ux151_fin_details_history").count():
            for group,labels in detail_labels.items():
                panel=main.locator(".st-key-ux151_fin_details_"+group)
                expect(panel).to_have_count(1)
                for label in labels:
                    expect(panel.get_by_test_id("stExpander").locator("summary").filter(has_text=label)).to_have_count(1)
        summary=main.locator(".st-key-fin06b2_total").filter(visible=True)
        expect(summary).to_have_count(1)
        expect(summary.get_by_test_id("stMetricValue")).to_have_count(2)
        recommendation=summary.locator(".st-key-ux153_recommendation")
        expect(recommendation.get_by_test_id("stMetricValue")).to_have_count(1)
        expect(recommendation.get_by_text("Quanto reservar (indicativo, sem caução)",exact=True)).to_be_visible()
        subtotal=summary.get_by_test_id("stMetric").filter(
            has=page.get_by_text("Subtotal das despesas consideradas",exact=True))
        expect(subtotal).to_have_count(1)
        expect(subtotal.get_by_test_id("stMetricValue")).to_be_visible()
        # Both distinct metrics must be present, in the approved hierarchy.
        expect(summary.get_by_test_id("stMetricLabel")).to_have_text(
            ["Quanto reservar (indicativo, sem caução)","Subtotal das despesas consideradas"])
        cash=summary.locator(".st-key-ux153_cash")
        expect(cash.get_by_text("Caução reembolsável para planejamento:",exact=True)).to_be_visible()
        expect(cash.get_by_text("Caixa com caução conhecida:",exact=True)).to_be_visible()
        # Material warnings must precede cash, not be buried below it.
        coverage=summary.locator(".st-key-ux153_coverage")
        expect(coverage).to_have_count(1)
        # Compare geometry only when a warning actually exists.
        if coverage.get_by_test_id("stAlert").count():
            assert coverage.bounding_box()["y"] < cash.bounding_box()["y"],"Coverage warning below cash"
        # Native columns must stack at phone widths and remain side by side
        # on wide screens. Preserve reading order in both.
        first_box=recommendation.bounding_box()
        second_box=subtotal.bounding_box()
        if page.viewport_size["width"]<=640:
            assert second_box["y"]>first_box["y"],"Headline should stack on mobile"
        elif page.viewport_size["width"]>=1280:
            assert second_box["x"]>first_box["x"],"Headline should use desktop width"
        expect(main.locator(".st-key-fin06b2_kpis")).to_have_count(0)
        expect(main.locator(".st-key-fin09d_reserve_dashboard").get_by_text(
            "Entender a recomendação",exact=True)).to_be_visible()
        # Compare browser amounts with the same public fixture and canonical
        # producers; do not relax the original financial presentation check.
        from tools.visual_qa.global_qa.fixtures import build_fixture
        from data_model import load_data,money_brl
        from route_budget_model import grounded_itinerary_projection
        from financial_dashboard_model import planning_reserve_summary
        plan,_=build_fixture(scenario.fixture)
        report=grounded_itinerary_projection(load_data(),False,plan)
        envelope=planning_reserve_summary(report,plan)
        assert envelope is not None,"Financial QA fixture must produce an envelope"
        expect(subtotal.get_by_test_id("stMetricValue")).to_have_text(money_brl(report["partial_total_brl"]))
        expect(recommendation.get_by_test_id("stMetricValue")).to_have_text(money_brl(envelope["recommended_brl"]))
        for label,key in (("Caução reembolsável para planejamento:","deposit_brl"),
                          ("Caixa com caução conhecida:","cash_with_known_deposit_brl")):
            amount=envelope[key]
            expected=label+" "+("A pesquisar" if amount is None else money_brl(amount))
            expect(cash.locator("p").filter(has_text=label)).to_have_text(expected)
        expenses=main.locator(".st-key-fin06b2_expenses")
        rows=expenses.locator(".fin06b2-expense")
        expect(rows.first).to_be_visible()
        expect(expenses.locator(".ux137f-money")).to_have_count(rows.count())
        expect(expenses.locator(".fin06b2-meta")).to_have_count(rows.count())
        for key in ("flight","italy","food","housing","outings"):
            expect(expenses.locator(".st-key-fin06b1_card_"+key).get_by_role("button")).to_be_visible()
    if scenario.id=="quotes":
        # The heading alone could be rendered before the destination content.
        # Require the actual housing references, not a transient dashboard DOM.
        cards=main.locator(".ux137f-quote-list .ux137f-quote-card")
        expect(cards.first).to_be_visible(timeout=30_000)
        observations=main.locator(".ux137f-quote-values[data-quote-label]").filter(visible=True)
        grouped=observations.count()>0
        if grouped:
            count=main.get_by_text(re.compile(r"^\d+ opções de imóvel · \d+ observações em ")).filter(visible=True)
            expect(count).to_have_count(1)
            visible_groups=cards.filter(visible=True).count()
            if not 0<visible_groups<=int(count.inner_text().split()[0]):
                raise AssertionError("UX146 property grouping is inconsistent")
            first=observations.first
            choice=first.get_attribute("data-quote-label")
            original=first.get_attribute("data-original")
            known=first.get_attribute("data-known")
            status=first.get_attribute("data-status")
        else:
            count=main.get_by_text(re.compile(r"^\d+ referências em ")).filter(visible=True)
            expect(count).to_have_count(1)
            expected=int(count.inner_text().split()[0])
            expect(cards).to_have_count(expected)
            expect(main.locator(".ux137f-quote-list .ux137f-money")).to_have_count(2*expected)
            first=cards.first
            title=first.locator("strong").inner_text()
            original=first.locator(".ux137f-money").first.inner_text().removeprefix("Original: ")
            known=first.locator(".ux137f-money").last.inner_text()
            status=first.locator("small").first.inner_text()
            origin=first.locator("small").last.inner_text().split(" · consulta:",1)[0]
            choice=title+" · "+origin
        expect(main.locator(".st-key-ux137f_quote_detail").get_by_role("combobox")).to_be_visible()
        from .journey import choose
        control=main.locator(".st-key-fin05d_selected").filter(visible=True)
        choose(page,control,choice)
        detail=main.locator(".st-key-ux137f_quote_detail")
        expect(detail.get_by_text(re.compile(r"^Janela: .*noites\.$"))).to_be_visible(timeout=30_000)
        expect(detail.get_by_text("Preço original: "+original,exact=True)).to_be_visible()
        expect(detail.get_by_text(status,exact=True)).to_be_visible()
        if known=="Não disponível":
            expect(detail.get_by_text(re.compile(r"^(Valor conhecido em reais: Não disponível\.|Preço mensal exibido; total integral da estadia não confirmado\.)$"))).to_be_visible()
        else:
            expect(detail.get_by_test_id("stMetricValue")).to_have_text(known)
        expect(detail.get_by_role("link",name="Abrir fonte do imóvel")).to_be_visible()
        if grouped:
            expect(cards.filter(visible=True)).to_have_count(visible_groups)
        else:
            expect(cards).to_have_count(expected)
        # Capture the actual selected detail and the responsive inventory.
        # This is a different view from the previous unselected screenshots.
        settled(page)
    if scenario.id=="quotes-access":
        expect(main.get_by_role("button",name="Acessar minhas cotações",exact=True)).to_be_visible()
        expect(main.get_by_text("Ainda não há cotações neste planejamento.",exact=False).filter(visible=True)).to_have_count(0)
    if scenario.id=="quotes-sources":
        expect(main.get_by_text("Minhas pesquisas de hospedagem",exact=True)).to_be_visible()
        expect(main.get_by_text("Impacto líquido conhecido:",exact=False).filter(visible=True)).to_have_count(1)
    if scenario.id=="simulations-history":
        expect(main.get_by_text("Referência histórica de orçamento:",exact=True)).to_be_visible()
        expect(main.get_by_text("Total pela referência histórica:",exact=True)).to_be_visible()
    if scenario.id=="quotes-linked":
        expect(main.get_by_text("Gerenciar cotação",exact=True)).to_be_visible(timeout=30_000)
        expect(main.get_by_text("Usar cotação no roteiro",exact=True)).to_be_visible()
        expect(main.get_by_role("combobox").filter(visible=True).first).to_be_visible()
        if main.locator(".st-key-ux146_private_quote_detail").count():
            expect(main.get_by_text(re.compile(r"Pesquisa não somada")).filter(visible=True).first).to_be_visible()
    if scenario.id=="italy-review":
        wait_for_italy_editor(page,applied=True)
        expect(main.locator(".st-key-italy_starter_confirm").get_by_role("button")).to_be_enabled()
        expect(main.locator(".st-key-italy_starter_cancel").get_by_role("button")).to_be_visible()
    if scenario.id=="italy-housing":
        expect(main.locator(".st-key-ux137e_housing_summary").filter(visible=True)).to_have_count(1)
        expect(main.locator('[class*="st-key-ux137e_coast_"]').filter(visible=True)).not_to_have_count(0)
    if scenario.id=="italy-costs":
        summary=main.locator(".st-key-ux137e_cost_summary").filter(visible=True)
        expect(summary).to_have_count(1)
        expect(summary.get_by_text("Subtotal conhecido — não é o custo total",exact=True)).to_be_visible()
    if scenario.id in {"compare-catalog","comparison-summary","comparison-five","comparison-logistics","comparison-costs","comparison-routine"}:
        caveat=main.locator(".st-key-ux137d_comparison_caveat")
        expect(caveat).to_have_count(1)
        expect(caveat.get_by_text("Os dados mostram mínimos de ida pesquisados. Retorno, última milha, horários e custos de 2027 não confirmados.",exact=True)).to_be_visible()
    if scenario.subtab and page.evaluate("matchMedia('(prefers-color-scheme: dark)').matches"):
        # Paired dark screenshots exposed white-on-white text that the
        # previous overflow-only gate could not detect. Measure actual
        # composited backgrounds for representative visible text.
        contrast=page.evaluate("""() => {
            const selectors=['.ux136d-name','.ux152-matrix thead th','.ux152-matrix tbody th','.ux152-matrix tbody td strong','.ux152-matrix tbody td small','.ux138a-highlight-title','.ux138a-direction-label',
                '.ux138b-destination-title','.ux138b-base-name','.ux138b-time small','.ux138b-pair-label',
                '.ux138b-direction-status','.ux138b-not-displayed',
                '.ux138a-duration strong','.ux137c-routine-card h3','.ux137c-routine-card dd',
                '.ux138a-delta','.ux138a-shared-delta',
                '.journey-header h1','.journey-header .journey-header__eyebrow',
                '.journey-header .ui-page-header__description',
                '[class*="st-key-ux111-selection-toolbar"] button',
                '.ux137c-logistics-matrix .ux97-section-title','.ux137c-logistics-matrix .ux97-subtle',
                '.ux137c-logistics-matrix .ux97-footnote',
                '.ux137c-logistics-matrix .ux97-table th[scope="row"]',
                '.ux137c-logistics-matrix .ux138a-effort',
                '.ux137c-logistics-matrix .ux97-table tbody td strong',
                '.ux137c-logistics-matrix .ux97-table tbody td .ux97-cell-time',
                '.ux137c-logistics-matrix .ux97-table tbody td .ux97-cell-note',
                '.st-key-ux138a_cost_scope [data-testid="stCaptionContainer"] p',
                '.st-key-ux137d_comparison_caveat [data-testid="stCaptionContainer"] p',
                '[data-testid="stSidebar"] .stRadio [role="radiogroup"] > label p',
                '[data-testid="stSidebar"] .sidebar-brand small',
                '[data-testid="stSidebar"] [data-testid="stExpander"] summary p'];
            // Normalize CSS colors (including color(srgb ...) from color-mix)
            // to RGBA using the browser, not a regex that assumes 0–255.
            const ctx=document.createElement('canvas').getContext('2d',{willReadFrequently:true});
            const rgba=s=>{ctx.clearRect(0,0,1,1);ctx.fillStyle=s;ctx.fillRect(0,0,1,1);
                const [r,g,b,a]=ctx.getImageData(0,0,1,1).data;return [r,g,b,a/255];};
            const blend=(front,back)=>front.slice(0,3).map((v,i)=>v*(front[3]??1)+back[i]*(1-(front[3]??1)));
            const lum=rgb=>rgb.slice(0,3).map(v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4})
                .reduce((a,v,i)=>a+v*[.2126,.7152,.0722][i],0);
            const results=[];
            for(const selector of selectors){
                for(const el of [...document.querySelectorAll(selector)].filter(e=>e.getClientRects().length&&e.innerText.trim()).slice(0,4)){
                    const ancestors=[];for(let p=el;p;p=p.parentElement)ancestors.unshift(p);
                    let bg=[255,255,255];
                    for(const p of ancestors){const c=rgba(getComputedStyle(p).backgroundColor);if(c&&c.length>=3)bg=blend(c,bg);}
                    const fg=blend(rgba(getComputedStyle(el).color),bg);
                    const l=[lum(fg),lum(bg)].sort((a,b)=>a-b);
                    results.push({selector,text:el.innerText.slice(0,90),ratio:(l[1]+.05)/(l[0]+.05)});
                }
            }
            return results;
        }""")
        if not contrast or any(x["ratio"]<4.5 for x in contrast):
            raise AssertionError(f"UX138A dark contrast: {contrast}")
    if scenario.subtab=="Resumo" and scenario.id.startswith("comparison-"):
        matrix=main.locator(".ux152-matrix")
        if scenario.id in {"comparison-summary","comparison-three","comparison-five","comparison-partial","comparison-dense-two","comparison-dense-three"}:
            expect(matrix).to_have_count(1)
            expect(matrix.locator("thead th[data-city]")).to_have_count(scenario.base_count)
            region=main.locator(".ux152-matrix-region")
            expect(region).to_have_attribute("tabindex","0")
            expect(main.locator(".ux138a-essential-limits")).to_be_visible()
            expect(main.locator(".ux152-city-details")).not_to_have_attribute("open","")
            city_order=matrix.locator("thead th[data-city]").evaluate_all("els => els.map(e => e.dataset.city)")
            for row in matrix.locator("tr[data-criterion]").all():
                expect(row.locator("td[data-city]")).to_have_count(scenario.base_count)
                if row.locator("td[data-city]").evaluate_all("els => els.map(e => e.dataset.city)")!=city_order:
                    raise AssertionError("UX152 criterion/city association changed")
            if page.viewport_size["width"]==390:
                region.focus()
                expect(region).to_be_focused()
                scroll=region.evaluate("""el => {
                    const header=el.querySelector('thead th:first-child');
                    const row=el.querySelector('tr[data-criterion] th');
                    const last=el.querySelector('thead th:last-child');
                    const start=[header.getBoundingClientRect().left,row.getBoundingClientRect().left];
                    el.scrollLeft=el.scrollWidth;
                    const end=[header.getBoundingClientRect().left,row.getBoundingClientRect().left];
                    const box=el.getBoundingClientRect(), target=last.getBoundingClientRect();
                    const result={left:el.scrollLeft,width:el.clientWidth,total:el.scrollWidth,
                        pinned:start.every((x,i)=>Math.abs(x-end[i])<=2),
                        lastVisible:target.right<=box.right+2 && target.left>=header.getBoundingClientRect().right-2};
                    el.scrollLeft=0;return result;
                }""")
                if not (scroll["total"]>scroll["width"] and scroll["left"]>0 and scroll["pinned"] and scroll["lastVisible"]):
                    raise AssertionError(f"UX152 matrix scroll/criterion context inaccessible: {scroll}")
    if scenario.id in {"comparison-dense-two","comparison-dense-three"}:
        detail_panel=main.locator(".ux152-city-details")
        expect(detail_panel).to_have_count(1)
        detail_panel.locator(":scope > summary").click()
        cards=main.locator(".ux136d-city")
        expect(cards).to_have_count(scenario.base_count)
        expect(main.locator(".ux136d-city[data-base='strasbourg']")).to_be_visible()
        expect(main.locator(".ux136d-city[data-base='mulhouse']")).to_be_visible()
        if scenario.base_count==3:
            expect(main.locator(".ux136d-city[data-base='angers']")).to_be_visible()
        for card in cards.all():
            near=card.locator('[data-field="near"]').inner_text()
            local=card.locator('[data-field="local"]').inner_text()
            if int(near.split("/")[1])+int(local.split()[0])!=16:
                raise AssertionError("Dense fixture did not reproduce the 16-destination scope")
        # Verify actual disclosure interaction, not merely the presence of
        # hidden HTML. The baseline keeps the old, fully visible presentation.
        limits=main.locator(".ux138a-essential-limits")
        expect(limits).to_be_visible()
        expect(limits).to_contain_text("não confirmam bate-volta")
        disclosure=main.locator(".ux138a-method-disclosure")
        expect(disclosure).to_have_count(1)
        expect(disclosure.locator('[data-field="financial_scope"]')).not_to_be_visible()
        disclosure.locator("summary").click()
        expect(disclosure.locator('[data-field="financial_scope"]')).to_be_visible()
        expect(disclosure.locator('[data-field="housing_scope"]')).to_be_visible()
        expect(disclosure.locator(".ux138a-method")).to_contain_text("candidatos a pernoite não são noites programadas")
        disclosure.locator("summary").click()
        expect(disclosure.locator('[data-field="financial_scope"]')).not_to_be_visible()
        expect(limits).to_be_visible()
        # UX152: the summary keeps the headline facts visible and reveals
        # the original per-city table without changing the selection.
        for card in cards.all():
            detail=card.locator(".ux152-city-proximity")
            if detail.count():
                expect(detail).to_have_count(1)
                table=detail.locator("table")
                expect(table).not_to_be_visible()
                expect(card.locator('[data-field="mandatory"]')).to_be_visible()
                expect(card.locator('[data-field="subtotal"]')).to_be_visible()
                detail.locator("summary").click()
                expect(table).to_be_visible()
                expect(detail).to_contain_text("não bate-volta confirmado")
                detail.locator("summary").click()
                expect(table).not_to_be_visible()
        expect(limits).to_be_visible()
        # A last orphan should consume the remaining row, never a half-width slot.
        geometry=cards.evaluate_all("""els => els.map(el=>{const r=el.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width}})""")
        width=main.locator(".ux136d-grid").bounding_box()["width"]
        if len(geometry)==3 and width>=900 and max(g["y"] for g in geometry)-min(g["y"] for g in geometry)>4:
            raise AssertionError(f"UX138A three cards should share a row: {geometry}")
        if len(geometry)==3 and abs(geometry[-1]["y"]-geometry[-2]["y"])>4 and abs(geometry[-2]["y"]-geometry[0]["y"])<4:
            if geometry[-1]["w"]<width-3:
                raise AssertionError(f"UX138A orphan card: {geometry}")
        detail_panel.locator(":scope > summary").click()
        expect(cards.first).not_to_be_visible()
    if scenario.id in {"compare-catalog","compare-suggestions","compare-dense-suggestions"}:
        verify_ux138b_gallery(page)
    if scenario.id in {"comparison-logistics","comparison-dense-logistics"}:
        highlights=main.locator(".ux136a-highlights")
        if highlights.count():
            expect(highlights).to_have_count(1)
            verify_ux138b_highlights(page,highlights)
        elif scenario.id=="comparison-dense-logistics":
            raise AssertionError("UX138B dense comparison missing highlights")
    if scenario.id in {"comparison-logistics","comparison-dense-logistics"}:
        # Confirm actual horizontal access instead of hiding overflow globally.
        region=main.locator(".ux137c-logistics-matrix .ux97-scroll")
        expect(region).to_have_count(1)
        expect(region).to_have_attribute("tabindex","0")
        if page.viewport_size["width"]==390:
            state=region.evaluate("""el => {
                const width=el.clientWidth, total=el.scrollWidth;
                el.scrollLeft=total;
                const right=el.scrollLeft;
                const header=el.querySelector('thead th:last-child').getBoundingClientRect();
                const box=el.getBoundingClientRect();
                const accessible=header.right<=box.right+2 && header.right>box.left;
                el.scrollLeft=0;
                return {width,total,right,accessible};
            }""")
            if not (state["total"]>state["width"] and state["right"]>0 and state["accessible"]):
                raise AssertionError(f"C04 local scroll failed: {state}")
    if scenario.id=="comparison-routine":
        expect(main.locator(".ux137c-routine-card")).to_have_count(scenario.base_count)
    if scenario.id=="organize-calendar-week":
        expect(main.locator(".ux137d-week")).to_have_count(1)
        days=main.locator(".ux137d-day")
        if not 1<=days.count()<=7:
            raise AssertionError("Weekly calendar day count invalid")
        expect(main.locator(".ux137d-day dt").filter(has_text="Situação")).to_have_count(days.count())
        expect(main.locator(".ux137d-day dt").filter(has_text="Contexto")).to_have_count(days.count())
        expect(main.locator(".ux137d-week-stage")).to_have_count(1)
        suggest=main.get_by_role("button",name="Sugerir dias",exact=True)
        expect(suggest).to_be_visible()
        if suggest.bounding_box()["y"] >= main.locator(".ux137d-week").bounding_box()["y"]:
            raise AssertionError("Weekly planning action must precede the day cards")
    if scenario.id=="organize-calendar-full":
        expect(main.get_by_text("Sugestões para sua viagem",exact=True)).to_be_visible()
        expect(main.get_by_text("Organizar meus passeios",exact=True)).to_be_visible()
        expect(main.locator(".ux137d-week")).to_have_count(0)
    if scenario.id=="organize-groups-filled":
        expect(main.get_by_text(re.compile(r"1 pernoite\(s\) hipotético\(s\)")).filter(visible=True)).to_have_count(1)
        expect(main.get_by_text("Escapada de fim de semana · QA",exact=True).first).to_be_visible()
    if scenario.fixture=="partial":
        expect(main.get_by_test_id("stAlert").filter(has_text="Prévia financeira inválida ou indisponível")).to_have_count(1)
    settled(page)
