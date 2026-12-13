"""FIN06B: explicitly adopted estimates, scoped to one account and TripPlan.

Runtime decisions, never a booking. Private archive stores original inputs. Price calculations
remain in FIN02/FIN03B and scenario_total. Incompatible records stay reviewable.
"""
from copy import deepcopy
from math import isfinite
from hashlib import sha256
import json

from rec08_economic_comparison_model import housing_window
from housing_finance_model import housing_finance_hypothesis, housing_reconciliation_limit
from italy_honeymoon_model import italy_budget_preview, load_honeymoon, priced_visit_scope

KEY = "fin06b_adoptions"
KINDS = ("housing", "italy", "food")
LABELS = {"housing": "Moradia", "italy": "Itália", "food": "Alimentação"}


def _owner(state, plan):
    return (state.get("rec03a_identity"), plan["plan_id"])


def _italian_visits(plan):
    return [v for v in plan.get("flexible_visits", []) if v["stage"] == "Itália"]


def _scope(plan, kind):
    if kind in ("housing", "food"):
        return (plan["base_city"], housing_window(plan), plan["budget_scenario"])
    if kind == "italy":
        snapshot = plan.get("italy_proposal")
        distribution = None if snapshot is None else {
            k: deepcopy(snapshot.get(k)) for k in (
                "variant", "days", "rome_nights", "coast_nights", "naples_nights",
                "coast_base_proposed", "itinerary_place_ids")
        }
        return (plan["departure_date"], plan["italy_days"], distribution,
                priced_visit_scope(_italian_visits(plan)),
                sorted((v["destination_id"], v.get("exact_date") or "")
                       for v in _italian_visits(plan)))
    raise ValueError("Categoria de hipótese não suportada")


def italy_financial_scope(plan):
    """Same pricing scope as FIN06B, without creating a decision."""
    return _scope(plan, "italy")


def decisions(state, plan):
    """Return only this identity/plan's records; no cross-plan inheritance."""
    saved = state.get(KEY)
    if not isinstance(saved, dict) or saved.get("owner") != _owner(state, plan):
        return {}
    return deepcopy(saved["records"])


def _save(state, plan, kind, record):
    records = decisions(state, plan)
    records[kind] = {"scope": _scope(plan, kind), **deepcopy(record)}
    from financial_adoption_archive import archive_records
    archive_records({kind: records[kind]}, plan)
    _publish(state, plan, records)


def _publish(state, plan, records):
    if records != decisions(state, plan):
        state["ux36_cloud_dirty"] = True
    state[KEY] = {"owner": _owner(state, plan), "records": records}


def remove_adoption(state, plan, kind):
    records = decisions(state, plan)
    records.pop(kind, None)
    _publish(state, plan, records)


def _fx(value):
    if type(value) not in (float, int) or not isfinite(value) or value <= 0:
        raise ValueError("Câmbio inválido")
    return value


def _digest(value):
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def housing_source_version():
    # Conservative invalidation of public references; no private collection read.
    from data26a_housing_evidence_model import PATH
    from base_research_expanded_model import DATA
    return sha256(PATH.read_bytes() + DATA.read_bytes()).hexdigest()


def adopt_housing(state, plan, inputs, tax_provision):
    """Only use the reviewed FIN02 inputs, re-evaluate the existing contract."""
    row = inputs["row"]
    window = housing_window(plan)
    if row["base_id"] != plan["base_city"] or inputs["window"] != window:
        raise ValueError("Moradia não corresponde à cidade e janela do roteiro")
    if inputs["scenario_id"] != plan["budget_scenario"]:
        raise ValueError("Selecione a referência financeira do roteiro atual")
    # These FIN02 adapters have an entire-unit eligibility gate. The remaining
    # historical/simple records can still be simulated, not adopted by default.
    if row["kind"] not in ("structured", "monthly_data47b", "assisted"):
        raise ValueError("Imóvel inteiro e capacidade ainda não comprovados nesta referência")
    eur, chf = _fx(inputs["eur_fx"]), _fx(inputs["chf_fx"])
    h = housing_finance_hypothesis(row, window, eur_fx=eur, chf_fx=chf,
                                   charged_months=inputs["charged_months"],
                                   supplements=inputs["supplements"])
    covered = inputs["included_fee_brl"]
    if type(covered) not in (float, int) or not isfinite(covered) or not 0 <= covered <= housing_reconciliation_limit(h, tax_provision):
        raise ValueError("Dedução de taxas incompatível")
    h.update(included_fee_brl=covered, name=row["name"], kind=row["kind"],
             source_url=row["source_url"], checked_at=row["checked_at"],
             currency=row["currency"], unit=row["unit"],
             charged_months=inputs["charged_months"])
    from financial_adoption_archive import housing_inputs
    _save(state, plan, "housing", {"inputs": housing_inputs(inputs), "value": h, "eur_fx": eur, "chf_fx": chf,
        "source_version": housing_source_version() if row["kind"] != "assisted" else None,
        "source_id": row["id"], "source_fingerprint": _digest({k:v for k,v in row.items() if k != "related_observations"}),
        "conditions": {"limitations": row["limitations"], "contract_terms": row["contract_terms"],
                       "cancellation_terms": row["cancellation_terms"],
                       "utilities_included": row["utilities_included"],
                       "utilities_excluded": row["utilities_excluded"],
                       "original_amount": row["amount"], "original_components": row["components"],
                       "original_deposit": row["deposit"], "supplements": inputs["supplements"]}})


def adopt_italy(state, plan, inputs):
    """Rebuild only from the confirmed FIN03B editor, not an alternative route."""
    snapshot = plan.get("italy_proposal")
    visits = _italian_visits(plan)
    if inputs["snapshot"] != snapshot or inputs["days"] != plan["italy_days"]:
        raise ValueError("Distribuição italiana não corresponde ao roteiro atual")
    if priced_visit_scope(inputs["visits"]) != priced_visit_scope(visits):
        raise ValueError("Seleção italiana alterada; revise a hipótese")
    if snapshot is None and visits:
        raise ValueError("Adote uma distribuição italiana antes de incluir seus bilhetes")
    payload = load_honeymoon()
    preview = italy_budget_preview(payload, inputs["variant"], inputs["values"],
        _fx(inputs["fx"]), italy_days=plan["italy_days"],
        remaining_allowance_eur=inputs["remaining"], airport_allocations=inputs["allocations"],
        snapshot=snapshot, visits=visits)
    if not preview["eligible"]:
        raise ValueError("Hipótese italiana incompleta")
    _save(state, plan, "italy", {"inputs": {k: deepcopy(inputs[k]) for k in ("variant", "values", "fx", "remaining", "allocations", "days")}, "value": preview, "eur_fx": inputs["fx"], "source_version": _digest(payload)})


def common_grocery_reference():
    from city_market import project_market_evidence
    market = project_market_evidence()["market"]
    common = market["common_costs"]
    return {"weekly_eur_couple": common["groceries_eur_week_couple"],
            "source_url": common["source_url"], "checked_at": market["checked_at"],
            "city_specific": False}


def grocery_origin(origin, reference):
    if reference.get("basket_digest"):
        return ("Cesta ilustrativa FIN06C1", origin[1] +
                f' Cesta pesquisada: €{reference["weekly_eur_couple"]:g}/semana/casal; '
                f'{reference["checked_at"]} · {reference["source_url"]}. '
                "Hipótese não local, proporcional aos dias de consumo; exclui compra inicial e refeições fora.")
    return ("Cesta histórica comum REC08", origin[1] +
            f' Cesta histórica comum: €{reference["weekly_eur_couple"]:g}/semana/casal; '
            f'{reference["checked_at"]} · {reference["source_url"]}. '
            "Não representa preço local confirmado; proporcional aos dias de consumo, não às noites.")


def adopt_food(state, plan, *, base_id, window, scenario_id, fx,
               groceries_eur_day=None, common_basket=False, researched_basket=False,
               use_budget_dining=True, outings=0, spend=0):
    """Reuse existing consumption inputs; the REC08 basket is explicitly historical."""
    if base_id != plan["base_city"] or window != housing_window(plan) or scenario_id != plan["budget_scenario"]:
        raise ValueError("Alimentação não corresponde ao roteiro atual")
    rate = _fx(fx)
    if common_basket and researched_basket:
        raise ValueError("Escolha apenas uma cesta de supermercado")
    if researched_basket:
        from city_market import routine_grocery_reference
        reference = routine_grocery_reference()
    else:
        reference = common_grocery_reference() if common_basket else None
    if reference is not None:
        groceries_eur_day = reference["weekly_eur_couple"] / 7
    if groceries_eur_day is None and use_budget_dining:
        raise ValueError("Nenhuma hipótese de alimentação selecionada")
    values = (outings, spend) if groceries_eur_day is None else (outings, spend, groceries_eur_day)
    if any(type(v) not in (int, float) or not isfinite(v) or v < 0 for v in values) or outings > 7:
        raise ValueError("Consumo ou frequência inválidos")
    _save(state, plan, "food", {"eur_fx": rate, "value": {
        "groceries_eur_day": groceries_eur_day, "use_budget_dining": use_budget_dining,
        "outings": outings, "spend": spend, "reference": reference,
        "label": "Consumo do casal na etapa europeia",
    }})


def resolve_adoptions(plan, records, tax_provision):
    """Fixed BRL amounts at the explicitly reviewed FX; never reconvert them.

    A changed historical tax provision can invalidate a housing deduction.
    Scope mismatches keep the record visible but never apply its value.
    """
    active, status = {}, {}
    for kind in KINDS:
        record = (records or {}).get(kind)
        if record is None:
            continue
        from financial_adoption_archive import canonical, materialize_record
        value = record.get("value")
        reason = None
        if canonical(record["scope"]) != canonical(_scope(plan, kind)):
            reason = ("Cidade, período ou referência financeira alterados"
                      if kind in ("housing", "food") else "Datas, duração, distribuição ou visitas italianas alteradas")
        elif kind in ("housing", "italy", "food"):
            try:
                if kind == "housing" and record.get("source_version") is not None and record["source_version"] != housing_source_version():
                    # A change elsewhere in the inventory is not a price change.
                    # Revalidate the exact original row against the current adapter.
                    try:
                        if "inputs" not in record:
                            raise ValueError("Entrada original indisponível")
                        record = materialize_record(kind, record, plan, tax_provision)
                        value = record["value"]
                    except (ValueError, KeyError, TypeError, OSError):
                        reason = "Referência pública de moradia alterada ou indisponível; revise a hipótese"
                elif kind == "italy" and record.get("source_version") != _digest(load_honeymoon()):
                    reason = "Pesquisa italiana atualizada; revise a hipótese"
                elif kind == "housing" and value is None and record.get("source_version") is None:
                    reason = "Referência privada recuperada; reconfirme no editor de moradia"
                elif kind == "food" and value["reference"] is not None:
                    from city_market import routine_grocery_reference
                    current = routine_grocery_reference() if value["reference"].get("basket_digest") else common_grocery_reference()
                    if value["reference"] != current:
                        reason = "Cesta de supermercado atualizada; revise a hipótese"
            except (OSError, ValueError, KeyError, TypeError):
                reason = "Fonte da hipótese indisponível; revise antes de reutilizar"
        if reason is None:
            try:
                if value is None:
                    record = materialize_record(kind, record, plan, tax_provision)
                    value = record["value"]
                if kind == "housing" and value["included_fee_brl"] > housing_reconciliation_limit(value, tax_provision):
                    reason = "Provisão de taxas alterada; revise a dedução"
            except (ValueError, KeyError, TypeError, OSError):
                reason = "Não foi possível reconstruir a hipótese; revise suas premissas"
        if reason is None:
            active[kind] = record
        value = value or {}
        status[kind] = {"state": "review" if reason else "adopted", "reason": reason,
                        "name": value.get("name" if kind == "housing" else "label") or record.get("inputs", {}).get("row", {}).get("name") or LABELS[kind],
                        "eur_fx": record["eur_fx"], "chf_fx": record.get("chf_fx"),
                        "conditions": deepcopy(record.get("conditions")),
                        "amount_brl": value.get("known_expense_brl") if kind == "housing" else value.get("replacement_brl")}
    return active, status



def simulation_adoptions(plan, records, tax_provision, *, use_adopted):
    """Resolve against the hypothetical plan, without writing session decisions."""
    return resolve_adoptions(plan, records, tax_provision) if use_adopted else ({}, {})


def group_signature(plan, dest, groups=None):
    """Only financial fields of the existing UX48 sidecar, never notes or title."""
    if not groups or groups.get("plan_id") != plan["plan_id"]:
        return None
    for group in groups["groups"]:
        ids = tuple(_canonical(d) for d in group["destinations"])
        if dest in ids:
            return (ids, group["base_city"], group["period"], group["start_date"], group["nights"])
    return None


def grouped_journey(plan, dest, groups=None):
    signature = group_signature(plan, dest, groups)
    return signature is not None and (len(signature[0]) > 1 or signature[1] != plan["base_city"])


def _fare_scope(plan, dest, reference, groups=None):
    return (plan["base_city"], housing_window(plan), dest, reference["kind"],
            sorted(day for day, value in plan.get("assignments", {}).items()
                   if _canonical(value) == dest), group_signature(plan, dest, groups))


def _canonical(value):
    from destination_identity import outing_destination_id
    return outing_destination_id(value)


def adopt_fare(state, plan, dest, choices):
    """Choose one actual historical observation per direction, never a midpoint."""
    from attractions_model import load_attractions
    from itinerary_flow_model import selected_rows_for_stage, FRANCE_STAGE
    from log01d_fare_planning_model import itinerary_fare_references
    ids = [row["id"] for row in selected_rows_for_stage(plan, load_attractions(), FRANCE_STAGE)]
    dest = _canonical(dest)
    if dest not in ids:
        raise ValueError("Selecione o destino no roteiro antes de adotar tarifa")
    groups = state.get("ux48_weekend_groups")
    if grouped_journey(plan, dest, groups):
        raise ValueError("Viagem agrupada: revise o percurso antes de adotar bilhetes independentes")
    reference = itinerary_fare_references(plan, ids).get(dest)
    if not reference or reference["kind"] == "grouping_unresolved" or reference["status"] == "local_intercity_only":
        raise ValueError("Escopo de deslocamento incompatível")
    if set(choices) != {"outbound", "inbound"} or not any(choices.values()):
        raise ValueError("Escolha pelo menos uma referência direcional")
    for direction, selected in choices.items():
        if selected is not None and selected not in (reference.get(direction) or {}).get("references", []):
            raise ValueError("Referência direcional não disponível; revise a fonte")
    records = decisions(state, plan)
    fares = records.setdefault("fares", {})
    fares[dest] = {"scope": _fare_scope(plan, dest, reference, groups), "choices": deepcopy(choices)}
    from financial_adoption_archive import archive_records
    # Explicit historical selection supersedes only the chosen private direction.
    # Keep its research and revoked pointer for review, not automatic reactivation.
    for pointer in records.get("private_quotes",[]):
        kind,target,direction=pointer["scope"][3]
        if kind=="rail" and target==dest and choices.get(direction) is not None:
            pointer["invalidated"]=True
    archive_records({k:records[k] for k in ("fares","private_quotes") if k in records},plan)
    _publish(state, plan, records)


def remove_fare(state, plan, dest):
    records = decisions(state, plan)
    records.get("fares", {}).pop(_canonical(dest), None)
    if not records.get("fares"):
        records.pop("fares", None)
    _publish(state, plan, records)


def adopt_private_quote(state, plan, catalog, collection, quote_id, revision, *, confirmed=False):
    """Record only an explicitly reviewed pointer; the caller reads private storage."""
    if not confirmed:
        raise ValueError("Confirme a adoção da cotação")
    if not state.get("rec03a_identity"):
        raise ValueError("A adoção exige identidade privada")
    from quote_research_model import reviewed_bound_quote
    from financial_adoption_archive import archive_records, canonical
    q, occurrence = reviewed_bound_quote(collection, plan, catalog, quote_id, revision,
                                         state.get("ux48_weekend_groups"))
    records=decisions(state,plan)
    pointer={"quote_id":q["id"],"binding_revision":q["binding_revision"],
             "scope":canonical(occurrence["scope"])}
    choices=[r for r in records.get("private_quotes",[])
             if r["scope"][3]!=pointer["scope"][3] and r["quote_id"]!=q["id"]]
    choices.append(pointer)
    records["private_quotes"]=choices
    kind,dest,service=occurrence["slot"]
    # Replace historical choice for precisely this direction. Removing the
    # private adoption later returns to automatic pricing, not the old decision.
    if kind=="rail" and dest in records.get("fares",{}):
        fare=records["fares"][dest]
        fare["choices"][service]=None
        if not any(fare["choices"].values()):
            records["fares"].pop(dest)
        if not records["fares"]:
            records.pop("fares")
    archive_records({k:records[k] for k in ("fares","private_quotes") if k in records},plan)
    _publish(state,plan,records)


def remove_private_quote_adoption(state, plan, quote_id):
    records=decisions(state,plan)
    choices=[r for r in records.get("private_quotes",[]) if r["quote_id"]!=quote_id]
    if choices:
        records["private_quotes"]=choices
    else:
        records.pop("private_quotes",None)
    _publish(state,plan,records)


def _private_scope_compatible(plan, scope, groups, catalog):
    from itinerary_flow_model import selected_rows_for_stage, FRANCE_STAGE
    pid,base,day,slot=scope
    kind,dest,service=slot
    if pid!=plan["plan_id"] or base!=_canonical(plan["base_city"]):
        return False
    window=housing_window(plan)
    if not window["checkin"]<=day<window["checkout"] or group_signature(plan,dest,groups) is not None:
        return False
    row=next((r for r in selected_rows_for_stage(plan,catalog,FRANCE_STAGE)
              if r["id"]==dest),None)
    return bool(row and row["exact_dates"]==[day] and
                (service in row["attractions"] if kind=="ticket" else base!=dest))


def resolve_private_quote_adoptions(plan, records, collection, catalog, groups=None):
    """No source read or writes. Missing or stale evidence never supplies a price."""
    from quote_research_model import reviewed_bound_quote
    from financial_adoption_archive import canonical
    choices=[]
    status={}
    for record in (records or {}).get("private_quotes",[]):
        quote_id=record["quote_id"]
        try:
            if record.get("invalidated"):
                raise ValueError("Adoção invalidada; confirme novamente")
            q,occurrence=reviewed_bound_quote(collection,plan,catalog,quote_id,
                                              record["binding_revision"],groups)
            if canonical(occurrence["scope"])!=canonical(record["scope"]):
                raise ValueError("Escopo da adoção alterado")
            choices.append((q["id"],q["binding_revision"]))
            status[quote_id]={"state":"adopted","reason":None}
        except (ValueError,KeyError,TypeError):
            status[quote_id]={"state":"review","reason":"Cotação ou escopo indisponível; reconfirme a adoção"}
    return choices,status


def invalidate_private_quote_revisions(records, collection):
    """Prepare revocation after an authoritative, confirmed collection edit."""
    from quote_research_model import validate_collection
    current={q["id"]:q.get("binding_revision")
             for q in validate_collection(collection)["quotes"]}
    result=deepcopy(records or {})
    for record in result.get("private_quotes",[]):
        if current.get(record["quote_id"])!=record["binding_revision"]:
            record["invalidated"]=True
    return result


def reconcile_private_quote_adoptions(before, candidate, records, groups, catalog):
    """Invalidate at the mutation boundary, including removal then reinsertion."""
    result=deepcopy(records or {})
    if before["plan_id"]!=candidate["plan_id"]:
        raise ValueError("Não transferir adoções entre roteiros")
    for record in result.get("private_quotes",[]):
        if not record.get("invalidated") and not _private_scope_compatible(
                candidate,record["scope"],groups,catalog):
            record["invalidated"]=True
    return result


def reconcile_fare_adoptions(before, candidate, records, before_groups=None,
                             candidate_groups=None, *, catalog=None):
    """Permanently invalidate a materially changed independent fare choice.

    Pure preparation shared by preview and confirmed mutations. Retain the
    historical choice for review; only an explicit new adoption clears it.
    Never infer a change from the TripPlan revision or from editorial text.
    """
    result = deepcopy(records or {})
    fares = result.get("fares", {})
    if not fares and not result.get("private_quotes"):
        return result
    if before["plan_id"] != candidate["plan_id"]:
        raise ValueError("Não transferir adoções entre roteiros")
    from attractions_model import load_attractions
    from itinerary_flow_model import selected_rows_for_stage, FRANCE_STAGE
    catalog = load_attractions() if catalog is None else catalog
    old_ids = {r["id"] for r in selected_rows_for_stage(before, catalog, FRANCE_STAGE)}
    new_ids = {r["id"] for r in selected_rows_for_stage(candidate, catalog, FRANCE_STAGE)}
    for dest, saved in fares.items():
        if saved.get("invalidated"):
            continue
        reference = {"kind": saved["scope"][3]}
        if ((dest in old_ids) != (dest in new_ids)
                or (dest in old_ids and dest in new_ids and (
                    _digest(_fare_scope(before, dest, reference, before_groups))
                    != _digest(_fare_scope(candidate, dest, reference, candidate_groups))
                    or grouped_journey(before, dest, before_groups)
                    != grouped_journey(candidate, dest, candidate_groups)))):
            saved["invalidated"] = True
    return reconcile_private_quote_adoptions(before,candidate,result,candidate_groups,catalog)


def reconcile_session_fares(state, before, candidate, before_groups=None,
                            candidate_groups=None):
    """Apply the pure reconciliation only at an explicit mutation boundary."""
    records = decisions(state, before)
    reconciled = reconcile_fare_adoptions(before, candidate, records,
                                         before_groups, candidate_groups)
    if records != reconciled:
        from financial_adoption_archive import archive_records
        archive_records({k:reconciled[k] for k in ("fares","private_quotes") if k in reconciled}, candidate)
        _publish(state, candidate, reconciled)


def resolve_fares(plan, destination_ids, references, records, groups=None):
    active, status = {}, {}
    for dest in destination_ids:
        saved = (records or {}).get(dest)
        if saved is None:
            continue
        current = references.get(dest)
        if (saved.get("invalidated") or current is None or grouped_journey(plan, dest, groups)
                or _digest(saved["scope"]) != _digest(_fare_scope(plan, dest, current, groups))
                or any(choice is not None and choice not in (current.get(direction) or {}).get("references", [])
                       for direction, choice in saved["choices"].items())):
            status[dest] = "review"
        else:
            active[dest] = deepcopy(saved["choices"])
            status[dest] = "adopted"
    return active, status
