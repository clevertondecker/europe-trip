"""FIN06B1: private, input-only financial decisions; never public TripPlan fields."""
from copy import deepcopy
from datetime import date
from math import isfinite
import json
import re
from urllib.parse import urlsplit

VERSION = 1
KINDS = {"housing", "italy", "food", "fares", "private_quotes"}
ROW_FIELDS = {"kind", "id", "base_id", "name", "currency", "source_url", "checked_at",
              "amount", "unit", "components", "deposit", "complete_expense", "applicable",
              "limitations", "checkin", "checkout", "contract_terms", "cancellation_terms",
              "utilities_included", "utilities_excluded", "planning_window"}
ITALY_VALUES = {"rome_hotel_night", "coast_hotel_night", "naples_hotel_night",
                "food_couple_per_day", "extra_local_transport", "additional_admissions"}
FARE_FIELDS = {"couple_eur", "source_url", "observed_date", "checked_at", "basis", "brand",
               "fare_class", "source_scope", "conditions", "eligibility_verified",
               "origin_station", "destination_station"}


def canonical(value):
    return json.loads(json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True))


def _require(ok):
    if not ok:
        raise ValueError("Decisão financeira inválida no arquivo privado")


def _keys(value, required, optional=()):
    _require(isinstance(value, dict) and set(required) <= set(value)
             and set(value) <= set(required) | set(optional))


def _num(value, *, optional=False, positive=False, upper=10000000):
    if value is None and optional:
        return
    _require(type(value) in (int, float) and isfinite(value)
             and (0 < value if positive else 0 <= value) and value <= upper)


def _string(value, *, optional=False, maxlen=4000):
    if value is None and optional:
        return
    _require(isinstance(value, str) and 0 < len(value) <= maxlen)


def _date(value, optional=False):
    if value is None and optional:
        return
    _string(value, maxlen=10)
    _require(date.fromisoformat(value).isoformat() == value)


def _url(value):
    _string(value, maxlen=2000)
    parsed = urlsplit(value)
    _require(parsed.scheme in ("http", "https") and bool(parsed.hostname)
             and parsed.username is None and parsed.password is None)


def _hash(value, optional=False):
    if optional and value is None:
        return
    _require(isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None)


def _id(value):
    _string(value, maxlen=200)
    _require(re.fullmatch(r"[A-Za-z0-9_.:-]+", value) is not None)


def _strings(value):
    _require(isinstance(value, list) and len(value) <= 100)
    for item in value:
        _string(item)


def _window(value):
    _keys(value, {"checkin", "checkout", "nights", "window_basis", "travelers"})
    _require(value["window_basis"] == "plan_calendar_assumption" and type(value["travelers"]) is int)
    _date(value["checkin"])
    _date(value["checkout"])
    _require(type(value["nights"]) is int and 1 <= value["nights"] <= 100
             and (date.fromisoformat(value["checkout"])-date.fromisoformat(value["checkin"])).days == value["nights"]
             and value.get("travelers", 2) == 2)


def _scope(kind, scope):
    _require(isinstance(scope, list))
    if kind in ("housing", "food"):
        _require(len(scope) == 3 and scope[2] in ("60k", "70k"))
        _id(scope[0])
        _window(scope[1])
    elif kind == "italy":
        _require(len(scope) == 5 and type(scope[1]) is int and 8 <= scope[1] <= 15)
        _date(scope[0])
        dist = scope[2]
        if dist is not None:
            _keys(dist, {"variant", "days", "rome_nights", "coast_nights", "naples_nights",
                         "coast_base_proposed", "itinerary_place_ids"})
            _id(dist["variant"])
            _id(dist["coast_base_proposed"])
            for key in ("days", "rome_nights", "coast_nights", "naples_nights"):
                _require(type(dist[key]) is int and 0 <= dist[key] <= 15)
            _require(dist["days"] == scope[1] == 1 + sum(dist[k] for k in
                     ("rome_nights", "coast_nights", "naples_nights")))
            _strings(dist["itinerary_place_ids"])
        for visits, dated in ((scope[3], False), (scope[4], True)):
            _require(isinstance(visits, list) and len(visits) <= 100)
            for pair in visits:
                _require(isinstance(pair, list) and len(pair) == 2)
                _id(pair[0])
                if dated:
                    if pair[1] != "":
                        _date(pair[1])
                else:
                    _strings(pair[1])
    else:
        _require(len(scope) == 6)
        _id(scope[0])
        _window(scope[1])
        _id(scope[2])
        _string(scope[3], maxlen=100)
        _require(isinstance(scope[4], list) and len(scope[4]) <= 100)
        for day in scope[4]:
            _date(day)
        group = scope[5]
        if group is not None:
            _require(isinstance(group, list) and len(group) == 5)
            _strings(group[0])
            _id(group[1])
            _string(group[2], maxlen=100)
            _date(group[3], optional=True)
            _require(type(group[4]) is int and 0 <= group[4] <= 100)


def housing_inputs(inputs):
    row = inputs["row"]
    reduced = {k: deepcopy(row[k]) for k in ROW_FIELDS}
    if row["kind"] == "monthly_data47b":
        reduced["monthly_reference"] = {"utilities": deepcopy(row["monthly_reference"]["utilities"])}
    return canonical({**{k: deepcopy(inputs[k]) for k in ("window", "scenario_id", "eur_fx",
                       "chf_fx", "charged_months", "supplements", "included_fee_brl")}, "row": reduced})


def _housing(record):
    from housing_finance_model import PRICES, SUPPLEMENT_FIELDS, housing_finance_hypothesis
    inputs = record["inputs"]
    _keys(inputs, {"row", "window", "scenario_id", "eur_fx", "chf_fx", "charged_months",
                   "supplements", "included_fee_brl"})
    row = inputs["row"]
    _keys(row, ROW_FIELDS, {"monthly_reference"})
    _require(row["kind"] in ("structured", "assisted", "monthly_data47b")
             and row["currency"] in ("EUR", "CHF") and row["unit"] in ("stay", "month", "30_nights", "night")
             and row["applicable"] is True and type(row["complete_expense"]) is bool)
    for key in ("id", "base_id"):
        _id(row[key])
    _string(row["name"])
    _url(row["source_url"])
    _date(row["checked_at"])
    for key in ("checkin", "checkout"):
        _date(row[key], optional=True)
    for key in ("contract_terms", "cancellation_terms"):
        if row[key] != "":
            _string(row[key], optional=True)
    for key in ("limitations", "utilities_included", "utilities_excluded"):
        _strings(row[key])
    _num(row["amount"])
    _num(row["deposit"], optional=True)
    _keys(row["components"], set(), PRICES)
    _keys(inputs["supplements"], set(), SUPPLEMENT_FIELDS)
    for value in (*row["components"].values(), *inputs["supplements"].values()):
        _num(value, optional=True)
    if row["kind"] == "monthly_data47b":
        _keys(row.get("monthly_reference"), {"utilities"})
        utilities = row["monthly_reference"]["utilities"]
        _require(isinstance(utilities, dict) and all(k in ("water", "electricity", "heating", "internet") and
                 (v is None or type(v) is bool) for k,v in utilities.items()))
    else:
        _require("monthly_reference" not in row)
    _window(inputs["window"])
    _require([row["base_id"], inputs["window"], inputs["scenario_id"]] == record["scope"])
    _require(row["planning_window"] == [inputs["window"]["checkin"], inputs["window"]["checkout"]])
    for key in ("eur_fx", "chf_fx"):
        _num(inputs[key], positive=True, upper=1000)
    _require(inputs["charged_months"] is None or
             (type(inputs["charged_months"]) is int and 1 <= inputs["charged_months"] <= 12))
    _num(inputs["included_fee_brl"])
    _hash(record["source_version"], optional=row["kind"] == "assisted")
    _require((record["source_version"] is None) == (row["kind"] == "assisted"))
    h = housing_finance_hypothesis(row, inputs["window"], eur_fx=inputs["eur_fx"], chf_fx=inputs["chf_fx"],
                                   charged_months=inputs["charged_months"], supplements=inputs["supplements"])
    _require(inputs["included_fee_brl"] <= h["reconcilable_fee_brl"])


def _italy(record):
    inputs = record["inputs"]
    _keys(inputs, {"variant", "values", "fx", "remaining", "allocations", "days"})
    _id(inputs["variant"])
    _require(inputs["days"] == record["scope"][1] and type(inputs["days"]) is int)
    _keys(inputs["values"], set(), ITALY_VALUES)
    for value in inputs["values"].values():
        _num(value, optional=True)
    _num(inputs["remaining"])
    _num(inputs["fx"], positive=True, upper=1000)
    _require(isinstance(inputs["allocations"], dict) and len(inputs["allocations"]) <= 30)
    for k,v in inputs["allocations"].items():
        _id(k)
        _require(v in ("italy", "airfare"))
    _hash(record["source_version"])


def _food(record):
    _num(record["eur_fx"], positive=True, upper=1000)
    value = record["value"]
    _keys(value, {"groceries_eur_day", "use_budget_dining", "outings", "spend", "reference", "label"})
    _require(type(value["use_budget_dining"]) is bool and value["label"] == "Consumo do casal na etapa europeia")
    _num(value["groceries_eur_day"], optional=True)
    _num(value["outings"], upper=7)
    _num(value["spend"])
    _require(value["groceries_eur_day"] is not None or not value["use_budget_dining"])
    ref = value["reference"]
    if ref is not None:
        _keys(ref, {"weekly_eur_couple", "source_url", "checked_at", "city_specific"}, {"basket_digest"})
        if "basket_digest" in ref:
            from city_market import ROUTINE_BASKET_URL
            _hash(ref["basket_digest"])
            _require(ref["source_url"] == ROUTINE_BASKET_URL)
        _num(ref["weekly_eur_couple"])
        _url(ref["source_url"])
        _date(ref["checked_at"])
        _require(ref["city_specific"] is False and value["groceries_eur_day"] == ref["weekly_eur_couple"]/7)


def validate_financial_archive(section, plan):
    _keys(section, {"schema_version", "plan_id", "records"})
    _require(type(section["schema_version"]) is int and section["schema_version"] == VERSION
             and section["plan_id"] == plan["plan_id"])
    section = canonical(section)
    records = section["records"]
    _keys(records, set(), KINDS)
    for kind in ("housing", "italy", "food"):
        if kind not in records:
            continue
        rec = records[kind]
        _keys(rec, {"scope", "eur_fx", "value"} if kind == "food" else
              {"scope", "inputs", "source_version"})
        _scope(kind, rec["scope"])
        {"housing": _housing, "italy": _italy, "food": _food}[kind](rec)
    if "fares" in records:
        fares = records["fares"]
        _require(isinstance(fares, dict) and 0 < len(fares) <= 100)
        for dest, rec in fares.items():
            _id(dest)
            _keys(rec, {"scope", "choices"}, {"invalidated"})
            if "invalidated" in rec:
                _require(rec["invalidated"] is True)
            _scope("fares", rec["scope"])
            _require(rec["scope"][2] == dest)
            choices = rec["choices"]
            _keys(choices, {"outbound", "inbound"})
            _require(any(v is not None for v in choices.values()))
            for choice in choices.values():
                if choice is None:
                    continue
                _keys(choice, {"couple_eur", "source_url", "observed_date", "checked_at", "basis",
                               "conditions", "eligibility_verified"}, FARE_FIELDS)
                _num(choice["couple_eur"], positive=True)
                _url(choice["source_url"])
                _date(choice["observed_date"], optional=True)
                _date(choice["checked_at"])
                _require(choice["basis"] in ("calendar_from", "historical_from")
                         and choice["eligibility_verified"] is False)
                for key in FARE_FIELDS - {"couple_eur", "source_url", "observed_date", "checked_at", "eligibility_verified"}:
                    if key in choice and choice[key] != "":
                        _string(choice[key], optional=True)
    if "private_quotes" in records:
        from uuid import UUID
        choices=records["private_quotes"]
        _require(isinstance(choices,list) and 0<len(choices)<=60)
        slots=set()
        quote_ids=set()
        for rec in choices:
            _keys(rec,{"quote_id","binding_revision","scope"},{"invalidated"})
            for key in ("quote_id","binding_revision"):
                _string(rec[key],maxlen=36)
                _require(str(UUID(rec[key]))==rec[key])
            if "invalidated" in rec:
                _require(rec["invalidated"] is True)
            scope=rec["scope"]
            _require(isinstance(scope,list) and len(scope)==4 and scope[0]==plan["plan_id"])
            _id(scope[1])
            _date(scope[2])
            slot=scope[3]
            _require(isinstance(slot,list) and len(slot)==3 and slot[0] in ("ticket","rail"))
            _id(slot[1])
            _id(slot[2])
            _require(slot[0]!="rail" or slot[2] in ("outbound","inbound"))
            _require(tuple(slot) not in slots)
            slots.add(tuple(slot))
            _require(rec["quote_id"] not in quote_ids)
            quote_ids.add(rec["quote_id"])
    return section


def empty_financial_archive(plan):
    return {"schema_version": VERSION, "plan_id": plan["plan_id"], "records": {}}


def archive_records(records, plan):
    """The same input-only contract at adoption and export boundaries."""
    clean = {}
    for kind, rec in records.items():
        if kind in ("housing", "italy"):
            if "inputs" not in rec:
                raise ValueError("Hipótese anterior precisa ser reconfirmada antes de salvar")
            clean[kind] = {k: rec[k] for k in ("scope", "inputs", "source_version")}
        elif kind in ("food", "fares", "private_quotes"):
            clean[kind] = rec
        else:
            raise ValueError("Categoria financeira desconhecida")
    return validate_financial_archive({**empty_financial_archive(plan), "records": clean}, plan)


def export_financial_decisions(state, plan):
    from financial_adoption_model import decisions
    return archive_records(decisions(state, plan), plan)


def restore_financial_records(section, plan, *, local_backup=False):
    """Rehydrate input-only decisions without consulting a source or requiring current scope."""
    records = validate_financial_archive(section, plan)["records"]
    for kind in ("housing", "italy"):
        if kind in records:
            rec = records[kind]
            rec["eur_fx"] = rec["inputs"]["eur_fx" if kind == "housing" else "fx"]
            if kind == "housing":
                rec["chf_fx"] = rec["inputs"]["chf_fx"]
    if local_backup:
        # A historical backup must never reactivate a revoked choice.
        for rec in records.get("private_quotes",[]):
            rec["invalidated"]=True
    return records


def publish_restored(state, plan, records):
    from financial_adoption_model import KEY, _owner
    if records:
        state[KEY] = {"owner": _owner(state, plan), "records": deepcopy(records)}
    else:
        state.pop(KEY,None)


def materialize_record(kind, record, plan, tax_provision):
    """Only called after scope/source checks. Reuse the adoption entry point."""
    from financial_adoption_model import (adopt_housing, adopt_italy, decisions, _italian_visits)
    state = {}
    inputs = deepcopy(record["inputs"])
    if kind == "housing":
        from financial_quote_handoff import load_housing_references
        _, rows = load_housing_references(inputs["window"], plan["plan_id"])
        row = next((r for r in rows if r["id"] == inputs["row"]["id"] and r["base_id"] == plan["base_city"]),None)
        if row is None or housing_inputs({**inputs,"row":row}) != inputs:
            raise ValueError("Referência de moradia não corresponde à fonte atual")
        adopt_housing(state, plan, {**inputs,"row":row}, tax_provision)
    elif kind == "italy":
        adopt_italy(state, plan, {**inputs, "snapshot": plan.get("italy_proposal"), "visits": _italian_visits(plan)})
    else:
        raise ValueError("Hipótese não reconstruível")
    return decisions(state, plan)[kind]
