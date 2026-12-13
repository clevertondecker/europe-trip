"""QA02B first integrated journey slice: discover → prioritize → compare → confirm base.

All domain changes are made through real controls in a single browser session.
The QA-only observer reads synthetic state after reruns; no model calls mutate
the plan, scope or comparison in the runner. Further slices extend this same
journey only after this initial path is verified in CI.
"""
from __future__ import annotations
import argparse
import json
import re
from pathlib import Path
import subprocess
import time
import traceback

from playwright.sync_api import sync_playwright, expect
from .capture import server
from .isolation import require_isolation
from .navigation import (open_public_area, segment, settled, set_slider_value,
                          wait_for_italy_editor, verify_simulation_mode)

def require(condition, message):
    if not condition:
        raise AssertionError(message)

def wait_checkpoint(output, predicate=lambda row:True, *, after=0, timeout=45):
    until=time.monotonic()+timeout
    last=None
    while time.monotonic()<until:
        try:
            last=json.loads((output/"checkpoint.json").read_text(encoding="utf-8"))
            if last["sequence"]>after and predicate(last):
                return last
        except (FileNotFoundError,json.JSONDecodeError):
            pass
        time.sleep(.1)
    raise AssertionError("Synthetic checkpoint not reached; last="+repr(last))

def same_plan(before, after):
    require(before["plan_id"]==after["plan_id"] and before["plan_hash"]==after["plan_hash"],
            "TripPlan changed without confirmation")

def base_only(before, after, expected):
    require(after["plan_id"]==before["plan_id"] and after["base_city"]==expected
            and before["base_city"]!=expected and after["revision"]>before["revision"]
            and after["non_base_hash"]==before["non_base_hash"],
            "Official base confirmation changed unexpected plan fields")

def widget(page,key):
    return page.locator(".st-key-"+key).filter(visible=True)

def choose(page, control, label=None):
    combo=control.get_by_role("combobox")
    expect(combo).to_have_count(1)
    expect(combo).to_be_visible()
    combo.scroll_into_view_if_needed()
    settled(page)
    # Current Streamlit uses React Aria (data-rac). Prefer its actual
    # dropdown trigger, not a click on the editable input. A transient
    # rerender can close a menu; retry opening only when still closed.
    # Never retry selection itself or inject DOM/session values.
    try:
        for attempt in range(3):
            if combo.get_attribute("aria-expanded")=="true":
                break
            trigger=control.locator("button").filter(visible=True)
            named=control.get_by_role("button",name=re.compile(r"show suggestions|open|expand|mostrar|abrir",re.I)).filter(visible=True)
            if named.count()==1:
                named.click()
            elif trigger.count()==1:
                trigger.click()
            else:
                combo.focus()
                combo.press("ArrowDown")
            try:
                expect(combo).to_have_attribute("aria-expanded","true",timeout=2500)
                break
            except AssertionError:
                settled(page)
        expect(combo).to_have_attribute("aria-expanded","true",timeout=10_000)
        options=page.get_by_role("option").filter(visible=True)
        option=options.first if label is None else page.get_by_role(
            "option", name=label, exact=isinstance(label,str)).filter(visible=True)
        expect(options.first).to_be_visible(timeout=15_000)
        # Search long virtualized menus with the real editable combobox.
        if isinstance(label,str) and not option.is_visible():
            combo.fill(label)
        expect(option).to_be_visible(timeout=15_000)
        chosen=option.inner_text().strip()
        option.click()
        settled(page)
        return chosen
    except Exception as exc:
        # Synthetic fixture only. Record the exact widget and menu DOM
        # for diagnosis instead of guessing another selector on failure.
        try:
            details=control.evaluate("(el)=>el.outerHTML.slice(0,12000)")
            menu=page.get_by_role("listbox").filter(visible=True).all_text_contents()
        except Exception:
            details,menu="Unavailable",[]
        raise AssertionError(f"Native selectbox failed for {label!r}; widget={details}; visible menus={menu}") from exc

def run_path(page, output, report):
    def action(label, fn):
        entry={"label":label,"status":"started"}
        report["actions"].append(entry)
        try:
            result=fn()
            settled(page)
            entry["status"]="completed"
            return result
        except Exception:
            entry["status"]="failed"
            raise

    def click(key,label):
        action(label,lambda:widget(page,key).get_by_role("button").click())

    def select(key,label):
        return action("Selecionar "+label,lambda:choose(page,widget(page,key),label))

    def capture(name, state):
        settled(page)
        page.screenshot(path=output/(name+".png"),animations="disabled",caret="hide")
        report["checkpoints"].append({"name":name,"state":state,"image":name+".png",
                                       "completed_action_calls":sum(x["status"]=="completed" for x in report["actions"])})

    expect(widget(page,"ux64_sidebar_nav_0").get_by_role("button")).to_have_count(1,timeout=120_000)
    settled(page)
    initial=wait_checkpoint(output)
    require(initial["base_city"]=="mulhouse","Unexpected fixture base")
    capture("00-initial",initial)
    action("Abrir Explorar",lambda:open_public_area(page,"Explorar"))
    action("Descobrir",lambda:segment(page,"ux64_public_task","Descobrir"))
    main=page.get_by_test_id("stMain")
    expect(main.get_by_text("Descobrir destinos",exact=True).first).to_be_visible()
    action("Temporada europeia",lambda:segment(page,"ux501_stage_selector","Temporada europeia"))
    search=widget(page,"ux501_search").get_by_role("textbox")
    def search_destination():
        search.fill("Freiburg")
        search.press("Enter")
    action("Buscar Freiburg",search_destination)
    add=main.get_by_role("button",name="Quero conhecer",exact=True)
    expect(add).to_have_count(1,timeout=35_000)
    action("Quero conhecer Freiburg",add.click)
    saved=wait_checkpoint(output,lambda s:len(set(s["interests"])-set(initial["interests"]))==1,
                          after=initial["sequence"])
    added=(set(saved["interests"])-set(initial["interests"])).pop()
    require(saved["interests"][added]=="interested","Unexpected initial priority")
    same_plan(initial,saved)
    expect(main.get_by_text("✓ Na minha lista",exact=True)).to_be_visible()
    capture("01-destination-selected",saved)
    action("Minha lista",lambda:segment(page,"ux64_public_task","Minha lista"))
    listed=wait_checkpoint(output,lambda s:s["public_task"]=="Minha lista",after=saved["sequence"])
    same_plan(initial,listed)
    settled(page)
    priority=main.locator('[class*="st-key-ux502_priority_'+added+'_"]').filter(visible=True)
    action("Priorizar destino como imperdível",lambda:choose(page,priority,"Imperdível"))
    prioritized=wait_checkpoint(output,lambda s:s["interests"].get(added)=="must_visit",
                                after=listed["sequence"])
    same_plan(initial,prioritized)
    capture("02-priority",prioritized)
    click("rec03a_open_from_wishlist","Comparar cidades-base a partir de Minha lista")
    expect(main.get_by_text("Comparar cidades-base",exact=True).first).to_be_visible()
    click("rec03a_confirm_subset","Confirmar destinos e analisar")
    scope=wait_checkpoint(output,lambda s:s["scope_confirmed"],after=prioritized["sequence"])
    from destination_identity import outing_destination_id
    require(outing_destination_id(added) in {outing_destination_id(x) for x in scope["scope"]},
            "New prioritized destination missing from confirmed research scope")
    require(not scope["selection"],"Comparison was seeded without manual selection")
    same_plan(initial,scope)
    capture("03-scope-confirmed",scope)
    action("Todas as cidades",lambda:segment(page,"rec03a_catalog_mode","Todas as cidades"))
    for name,base in (("Mulhouse","mulhouse"),("Strasbourg","strasbourg")):
        select("rec03a_city",name)
        control=widget(page,"rec03a_pick_"+base)
        box=control.get_by_role("checkbox",name="Selecionar para comparar",exact=True)
        expect(box).to_have_count(1)
        expect(box).to_be_enabled()
        expect(box).not_to_be_checked()
        before_pick=wait_checkpoint(output)
        require(base not in before_pick["selection"],"City selected before explicit action")
        # React Aria renders a visually hidden input inside a clickable label.
        # Click the real visible label, not the intercepted input hitbox.
        # Playwright evaluates has= relative to each candidate label.
        # Use an unscoped descendant locator, not the widget-rooted box.
        label=control.locator("label").filter(has=page.get_by_role("checkbox",name="Selecionar para comparar",exact=True))
        expect(label).to_have_count(1)
        expect(label).to_be_visible()
        action("Selecionar "+name+" para comparar",label.click)
        checked=wait_checkpoint(output,lambda s:base in s["selection"],after=before_pick["sequence"])
        expect(box).to_be_checked()
        same_plan(initial,checked)
    click("ux112_open_comparison","Ver minha comparação")
    expect(main.locator('[data-base]:has([data-field="name"])')).to_have_count(2)
    compared=wait_checkpoint(output,lambda s:set(s["selection"])=={"mulhouse","strasbourg"})
    same_plan(initial,compared)
    capture("04-two-bases",compared)

    def open_review():
        selectbox=widget(page,"ux114_preferred_base")
        expect(selectbox).to_be_visible(timeout=30_000)
        # The current React Aria selectbox exposes its selected label as
        # the editable combobox input value, not a descendant text node.
        # Strasbourg is the only non-official eligible selected candidate.
        combo=selectbox.get_by_role("combobox")
        expect(combo).to_have_count(1,timeout=30_000)
        expect(combo).to_have_value("Strasbourg",timeout=30_000)
        click("ux114_open_review","Revisar esta cidade-base no meu plano")
        review=widget(page,"ux34_open_review").get_by_role("button")
        scope_control=widget(page,"ux114_scope_choice")
        expect(review.or_(scope_control).first).to_be_visible(timeout=45_000)
        if scope_control.is_visible():
            action("Escolher subconjunto compatível para revisão",
                   lambda:choose(page,scope_control))
            click("ux114_confirm_scope","Confirmar destinos da revisão")
        expect(review).to_be_visible()
        click("ux34_open_review","Revisar impacto da troca")
        expect(widget(page,"ux34_confirm_apply").get_by_role("button")).to_be_visible()
        pending=wait_checkpoint(output,lambda s:s["review_base"]=="strasbourg" and s["review_pending"])
        same_plan(initial,pending)
        return pending

    pending=open_review()
    capture("05-review-pending",pending)
    click("ux34_cancel_review","Cancelar revisão")
    cancelled=wait_checkpoint(output,lambda s:not s["review_base"] and not s["review_pending"],
                              after=pending["sequence"])
    same_plan(initial,cancelled)
    require(cancelled["interests"]==prioritized["interests"],"Interests changed when cancelling review")
    capture("06-review-cancelled",cancelled)
    pending=open_review()
    click("ux34_confirm_apply","Confirmar troca na sessão")
    applied=wait_checkpoint(output,lambda s:s["base_city"]=="strasbourg",
                            after=pending["sequence"])
    base_only(initial,applied,"strasbourg")
    require(applied["interests"]==prioritized["interests"],"Interest priorities changed with base confirmation")
    capture("07-base-confirmed",applied)
    # Continuity boundary, not a claim that visits or groups were edited.
    action("Abrir Planejar",lambda:open_public_area(page,"Planejar"))
    action("Meus destinos",lambda:segment(page,"ux64_public_task","Meus destinos"))
    expect(widget(page,"flow_journey_metrics")).to_be_visible()
    arrived=wait_checkpoint(output,lambda s:s["base_city"]=="strasbourg",
                            after=applied["sequence"])
    same_plan(applied,arrived)
    capture("08-planning-handoff",arrived)
    report["completed_slice"]=True

    # Keep the same page, session, and confirmed base. Calendar and group
    # are independent of the official plan until a deliberate confirmation.
    action("Organizar",lambda:segment(page,"ux64_public_task","Organizar"))
    action("Temporada europeia",lambda:segment(page,"flow_active_stage","Temporada europeia"))
    action("Calendário",lambda:segment(page,"ux120_mode","Calendário"))
    action("Semanal",lambda:segment(page,"ux120_calendar_layout","Semanal"))
    expect(main.locator(".ux137d-week")).to_be_visible(timeout=30_000)
    calendar=wait_checkpoint(output,after=arrived["sequence"])
    same_plan(arrived,calendar)
    capture("09-calendar",calendar)
    action("Viagens agrupadas",lambda:segment(page,"ux120_mode","Viagens agrupadas"))
    expect(main.get_by_text("Organizar viagens de fim de semana",exact=True)).to_be_visible()
    action("Criar viagem",lambda:main.get_by_role("button",name="+ Criar viagem",exact=True).click())
    editor=widget(page,"ux137d_group_editor")
    expect(editor).to_be_visible()
    before_group=wait_checkpoint(output)
    same_plan(arrived,before_group)
    name=widget(page,"ux49_field_name").get_by_role("textbox")
    def name_group():
        name.fill("Fim de semana · QA integrado")
        name.press("Enter")
    action("Nomear viagem",name_group)
    # Use the two real destinations in the fixture's already-selected
    # European visits; neither the plan nor group is seeded by the runner.
    from .fixtures import build_fixture
    from itinerary_flow_model import selected_rows, FRANCE_STAGE
    from attractions_model import load_attractions
    seed,_=build_fixture("filled")
    visits=[row for row in selected_rows(seed,load_attractions()) if row["stage"]==FRANCE_STAGE]
    require(len(visits)==2,"Unexpected European visit fixture")
    for visit in visits:
        action("Agrupar "+visit["name"],
               lambda visit=visit:choose(page,widget(page,"ux49_field_destinations"),visit["name"]))
    def set_nights():
        # The multiselect keeps its menu open after the last chip; dismiss
        # it through the real keyboard interaction before editing nights.
        destinations=widget(page,"ux49_field_destinations").get_by_role("combobox")
        expect(destinations).to_have_count(1)
        if destinations.get_attribute("aria-expanded")=="true":
            destinations.press("Escape")
            expect(destinations).to_have_attribute("aria-expanded","false")
        # Streamlit's current number input renders an editable input, not
        # necessarily role=spinbutton. Scope to the exact native widget and
        # assert a unique field with the actual old/new values.
        nights=widget(page,"ux49_field_nights").locator("input").filter(visible=True)
        expect(nights).to_have_count(1,timeout=30_000)
        expect(nights).to_have_value("0")
        nights.fill("1")
        nights.press("Enter")
        settled(page)
        expect(nights).to_have_value("1",timeout=30_000)
    action("Um pernoite hipotético",set_nights)
    draft=wait_checkpoint(output,after=before_group["sequence"])
    same_plan(arrived,draft)
    require(draft["groups_hash"]==before_group["groups_hash"],"Group changed before save")
    capture("10-group-draft",draft)
    action("Salvar viagem",lambda:editor.get_by_role("button",name="Salvar viagem",exact=True).click())
    click("fin12b_confirm_fin12b_group_save","Confirmar impacto da viagem")
    grouped=wait_checkpoint(output,lambda s:len(s["groups"])==1,after=draft["sequence"])
    same_plan(arrived,grouped)
    group=grouped["groups"][0]
    require(group["name"]=="Fim de semana · QA integrado" and group["nights"]==1
            and group["destinations"]==[row["id"] for row in visits],"Unexpected confirmed group")
    expect(main.get_by_text(group["name"],exact=True).first).to_be_visible()
    capture("11-group-saved",grouped)
    report["not_executed"].remove("Create weekend group")

    action("Visão geral",lambda:segment(page,"ux64_public_task","Visão geral"))
    click("ux121_italy_proposal","Configurar proposta italiana")
    wait_for_italy_editor(page)
    for days in (10,15):
        action(f"Duração italiana de {days} dias",lambda days=days:set_slider_value(page,"Duração da lua de mel",str(days)))
        # Regeneration must respect the actual draft replacement guard.
        generate=widget(page,"ita05c_apply_program").get_by_role("button")
        if days==15:
            consent=main.get_by_role("checkbox",name="Substituir meu rascunho atual por uma nova sugestão",exact=True).filter(visible=True)
            expect(consent).to_have_count(1,timeout=30_000)
            expect(consent).not_to_be_checked()
            expect(generate).to_be_disabled()
            label=main.locator("label").filter(has=page.get_by_role("checkbox",name="Substituir meu rascunho atual por uma nova sugestão",exact=True)).filter(visible=True)
            expect(label).to_have_count(1)
            action("Autorizar substituição do rascunho italiano",label.click)
            expect(consent).to_be_checked()
            expect(generate).to_be_enabled(timeout=30_000)
            approved=wait_checkpoint(output)
            same_plan(arrived,approved)
            require(approved["groups_hash"]==grouped["groups_hash"],"Italy consent changed groups")
        else:
            expect(generate).to_be_enabled()
        # Preview is not adoption; retain the plan and group assertions.
        click("ita05c_apply_program","Gerar nova sugestão" if days==15 else "Montar sugestão de roteiro")
        wait_for_italy_editor(page,applied=True)
        expect(main.locator(".ux137e-day-type").filter(visible=True)).to_have_count(days,timeout=30_000)
        proposed=wait_checkpoint(output)
        same_plan(arrived,proposed)
        require(proposed["groups_hash"]==grouped["groups_hash"],"Italy preview changed groups")
        capture(f"12-italy-{days}",proposed)
    click("italy_starter_open","Revisar proposta de 15 dias")
    expect(widget(page,"italy_starter_cancel").get_by_role("button")).to_be_visible()
    pending_italy=wait_checkpoint(output,lambda s:s["italy_review_pending"],after=proposed["sequence"])
    same_plan(arrived,pending_italy)
    capture("13-italy-review",pending_italy)
    click("italy_starter_cancel","Cancelar proposta italiana")
    cancelled_italy=wait_checkpoint(output,lambda s:not s["italy_review_pending"],after=pending_italy["sequence"])
    same_plan(arrived,cancelled_italy)
    require(cancelled_italy["groups_hash"]==grouped["groups_hash"],"Italy cancel changed group")
    capture("14-italy-cancel",cancelled_italy)
    report["not_executed"].remove("Italy draft 10/15 and cancellation")

    action("Abrir Orçamento",lambda:open_public_area(page,"Orçamento"))
    action("Visão financeira",lambda:segment(page,"ux64_public_task","Visão financeira"))
    expect(widget(page,"fin05a_dashboard")).to_be_visible(timeout=30_000)
    financial=wait_checkpoint(output,after=cancelled_italy["sequence"])
    same_plan(arrived,financial)
    require(financial["groups_hash"]==grouped["groups_hash"],"Finance changed group")
    capture("15-finance",financial)
    action("Simulações",lambda:segment(page,"ux64_public_task","Simulações"))
    def simulation_checkpoint(label):
        state=wait_checkpoint(output)
        same_plan(arrived,state)
        require(state["groups_hash"]==grouped["groups_hash"],"Simulation changed group")
        require(state["interests"]==prioritized["interests"],"Simulation changed interests")
        capture("16-simulation-"+label,state)
    # Reuse the previously validated native QA-B2 interaction with actual
    # confirmed session duration, not a fresh fixture.
    action("Alterar duração, retornar e restaurar alternativa",lambda:verify_simulation_mode(
        page,"filled",changed=True,plan=financial,on_step=simulation_checkpoint,leave_changed=False))
    report["not_executed"].remove("Budget and actual simulation change/reset")
    report["completed_extended_slice"]=True

    # Revisit the Italian draft after the financial round trip. Confirm
    # explicitly; the previous cancellation was not an adoption.
    action("Retornar ao planejamento",lambda:open_public_area(page,"Planejar"))
    action("Visão geral após simulação",lambda:segment(page,"ux64_public_task","Visão geral"))
    click("ux121_italy_proposal","Retomar proposta italiana")
    wait_for_italy_editor(page,applied=True)
    expect(main.locator(".ux137e-day-type").filter(visible=True)).to_have_count(15,timeout=30_000)
    click("italy_starter_open","Revisar novamente proposta italiana")
    pending=wait_checkpoint(output,lambda s:s["italy_review_pending"])
    same_plan(arrived,pending)
    expect(widget(page,"italy_starter_confirm").get_by_role("button")).to_be_enabled()
    click("italy_starter_confirm","Confirmar roteiro italiano de 15 dias")
    adopted=wait_checkpoint(output,lambda s:s["italy_days"]==15 and not s["italy_review_pending"],after=pending["sequence"])
    require(adopted["plan_id"]==arrived["plan_id"] and adopted["revision"]>arrived["revision"]
            and adopted["base_city"]==arrived["base_city"] and adopted["total_days"]==arrived["total_days"]
            and adopted["italy_proposal_days"]==15,"Italy adoption changed unintended plan scope")
    require(adopted["groups"]==grouped["groups"] and adopted["interests"]==prioritized["interests"]
            and adopted["europe_visits_hash"]==arrived["europe_visits_hash"],"Italy adoption changed European decisions")
    capture("17-italy-adopted",adopted)
    report["not_executed"].remove("Italy proposal adoption")

    # A confirmed day is distinct from editorial Italy timeline dates.
    from datetime import date,timedelta
    action("Organizar após adoção",lambda:segment(page,"ux64_public_task","Organizar"))
    action("Etapa Itália",lambda:segment(page,"flow_active_stage","Itália"))
    action("Calendário italiano",lambda:segment(page,"ux120_mode","Calendário"))
    action("Calendário semanal italiano",lambda:segment(page,"ux120_calendar_layout","Semanal"))
    action("Abrir revisão manual de data",lambda:main.get_by_text("Mover um passeio ou retirar a data",exact=True).click())
    select("ux35_destination","Roma")
    rome=next(v for v in adopted["visits"] if v["destination_id"]=="italy_rome")
    require(not rome.get("exact_date"),"Fixture Rome already dated")
    target=(date.fromisoformat(adopted["departure_date"])+timedelta(days=1)).isoformat()
    select("ux35_to_date",target)
    click("ux35_manual_review","Revisar data de Roma")
    reviewed=wait_checkpoint(output,lambda s:s["calendar_review_pending"],after=adopted["sequence"])
    same_plan(adopted,reviewed)
    capture("18-calendar-review",reviewed)
    ack=widget(page,"ux35_confirm_ack")
    expect(ack.get_by_role("checkbox")).not_to_be_checked()
    expect(widget(page,"ux35_confirm").get_by_role("button")).to_be_disabled()
    action("Autorizar data no roteiro",lambda:ack.locator("label").click())
    expect(widget(page,"ux35_confirm").get_by_role("button")).to_be_enabled()
    click("ux35_confirm","Revisar impacto da data de Roma")
    click("fin12b_confirm_ux35_confirm","Confirmar data de Roma")
    dated=wait_checkpoint(output,lambda s:not s["calendar_review_pending"] and
                           any(v["destination_id"]=="italy_rome" and v.get("exact_date")==target for v in s["visits"]),
                           after=reviewed["sequence"])
    require(dated["revision"]>adopted["revision"] and dated["non_visit_hash"]==adopted["non_visit_hash"],
            "Calendar changed non-visit plan fields")
    expected_visits=[{**v,"exact_date":target} if v["destination_id"]=="italy_rome" else v for v in adopted["visits"]]
    # The canonical model may reorder rows; compare by stable identity.
    require(sorted(dated["visits"],key=lambda v:v["destination_id"])==
            sorted(expected_visits,key=lambda v:v["destination_id"]),"Calendar changed unrelated visits")
    require(dated["groups"]==grouped["groups"] and dated["interests"]==prioritized["interests"],
            "Calendar changed groups or interests")
    capture("19-calendar-confirmed",dated)
    report["not_executed"].remove("Calendar date confirmation")

    # Real download/upload through the existing anonymous local backup UI.
    # Make a deliberate, reversible wishlist change to prove recovery is
    # meaningful rather than a no-op. No cloud write or state injection.
    from .journey_observer import digest
    action("Voltar à lista para backup",lambda:open_public_area(page,"Explorar"))
    action("Minha lista para backup",lambda:segment(page,"ux64_public_task","Minha lista"))
    sidebar=page.get_by_test_id("stSidebar")
    def open_backup():
        if not widget(page,"ux36_download").is_visible():
            sidebar.get_by_text("Cópia e recuperação",exact=True).click()
        expect(widget(page,"ux36_download")).to_be_visible(timeout=30_000)
    action("Abrir cópia e recuperação",open_backup)
    original=wait_checkpoint(output)
    same_plan(dated,original)
    backup_path=output/"synthetic-local-backup.json"
    def export_backup():
        with page.expect_download(timeout=30_000) as event:
            widget(page,"ux36_download").get_by_role("button").click()
        event.value.save_as(str(backup_path))
    action("Baixar cópia local",export_backup)
    archive=json.loads(backup_path.read_text(encoding="utf-8"))
    require(digest(archive["plan"])==original["plan_hash"],"Backup plan differs")
    require(digest(archive["weekend_groups"])==original["groups_hash"],"Backup groups differ")
    require({v["destination_id"]:v["priority"] for v in archive["destination_interests"]["items"]}==
            original["interests"],"Backup interests differ")
    capture("20-backup-exported",original)
    priority=main.locator('[class*="st-key-ux502_priority_'+added+'_"]').filter(visible=True)
    action("Alterar prioridade após exportar",lambda:choose(page,priority,"Quero conhecer"))
    modified=wait_checkpoint(output,lambda s:s["interests"].get(added)=="interested",after=original["sequence"])
    same_plan(original,modified)
    require(modified["groups_hash"]==original["groups_hash"],"Wishlist edit changed groups")
    action("Reabrir cópia e recuperação",open_backup)
    upload=sidebar.locator(".st-key-ux36_upload input[type=file]")
    expect(upload).to_have_count(1)
    action("Importar o arquivo baixado",lambda:upload.set_input_files(str(backup_path)))
    click("ux36_preview_button","Pré-visualizar recuperação")
    preview=wait_checkpoint(output,lambda s:s["backup_review_pending"],after=modified["sequence"])
    same_plan(modified,preview)
    require(preview["interests"]==modified["interests"],"Preview restored without confirmation")
    capture("21-backup-review",preview)
    click("ux36_restore_cancel","Cancelar recuperação")
    cancelled=wait_checkpoint(output,lambda s:not s["backup_review_pending"],after=preview["sequence"])
    same_plan(modified,cancelled)
    require(cancelled["interests"]==modified["interests"],"Cancel changed interests")
    # Re-upload if the frontend discarded its file on rerun.
    if not widget(page,"ux36_preview_button").is_visible():
        action("Reimportar o mesmo arquivo",lambda:upload.set_input_files(str(backup_path)))
    click("ux36_preview_button","Revisar a mesma cópia")
    review=wait_checkpoint(output,lambda s:s["backup_review_pending"],after=cancelled["sequence"])
    same_plan(modified,review)
    ack=widget(page,"ux36_restore_ack")
    expect(ack.get_by_role("checkbox")).not_to_be_checked()
    expect(widget(page,"ux36_restore_confirm").get_by_role("button")).to_be_disabled()
    action("Autorizar recuperação local",lambda:ack.locator("label").click())
    expect(widget(page,"ux36_restore_confirm").get_by_role("button")).to_be_enabled()
    click("ux36_restore_confirm","Confirmar recuperação local")
    restored=wait_checkpoint(output,lambda s:s["local_restored"] and not s["backup_review_pending"]
                             and s["interests"]==original["interests"],after=review["sequence"])
    same_plan(original,restored)
    require(restored["groups_hash"]==original["groups_hash"],"Restored group differs")
    require(restored["cloud_status"]=="Backup local recuperado; não salvo na nuvem","Local restore misreported as cloud save")
    capture("22-backup-restored",restored)
    report["not_executed"].remove("Local backup and recovery")
    report["completed_local_journey"]=True

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    repo,out=args.repo.resolve(),args.output.resolve()
    require_isolation(repo)
    require(out!=repo and repo not in out.parents,"Evidence output must be outside checkout")
    out.mkdir(parents=True,exist_ok=True)
    before=subprocess.check_output(["git","-C",str(repo),"status","--porcelain","--untracked-files=no"],text=True)
    require(not before,"QA requires clean tracked checkout")
    report={"sha":subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"],text=True).strip(),
            "viewport":[1440,900],"fixture":"filled","scope":"UX137F integrated journey: discovery through budget, same session",
            "actions":[],"checkpoints":[],"errors":[],"completed_slice":False,"completed_extended_slice":False,"completed_local_journey":False,
            "not_executed":["Calendar date confirmation","Create weekend group","Italy draft 10/15 and cancellation",
                            "Italy proposal adoption","Budget and actual simulation change/reset",
                            "Local backup and recovery","Authenticated persistence (isolated)"],
            "limitations":["Action log counts helper invocations, not raw clicks; no automated usability rating.",
                           "No external resources, credentials or personal plan; comparison selection is not seeded."]}
    try:
        with sync_playwright() as pw, server(repo,out,"light","filled",journey=True) as url:
            browser=pw.chromium.launch()
            context=browser.new_context(viewport={"width":1440,"height":900},device_scale_factor=1,
                 color_scheme="light",locale="pt-BR",timezone_id="America/Sao_Paulo",service_workers="block")
            def route(request):
                if request.request.url.startswith(url+"/"):
                    request.continue_()
                else:
                    request.abort()
            context.route("**/*",route)
            page=context.new_page()
            page.set_default_timeout(35_000)
            page.on("pageerror",lambda error:report["errors"].append(str(error)))
            try:
                page.goto(url+"/",wait_until="domcontentloaded")
                run_path(page,out,report)
            except Exception:
                report["errors"].append(traceback.format_exc())
                try: page.screenshot(path=out/"failure.png",timeout=5000)
                except Exception: pass
            finally:
                context.close()
                browser.close()
    except Exception:
        report["errors"].append(traceback.format_exc())
    if subprocess.check_output(["git","-C",str(repo),"status","--porcelain","--untracked-files=no"],text=True)!=before:
        report["errors"].append("Tracked checkout mutated")
    (out/"journey.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"completed_slice":report["completed_slice"],"actions":len(report["actions"]),
                      "checkpoints":len(report["checkpoints"]),"errors":report["errors"]},ensure_ascii=False),flush=True)
    return int(not report["completed_local_journey"] or bool(report["errors"]))

if __name__=="__main__":
    raise SystemExit(main())
