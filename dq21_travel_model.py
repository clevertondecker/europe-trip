"""Data Quality 2.1 C: conditional Italy/airport access, sourced examples only.

Airline route examples from official carrier websites are not flight offers for
Sep–Nov 2027. Train time from city station to airport station != door to door.
"""
from __future__ import annotations
import json
from pathlib import Path
from copy import deepcopy
from dq20_trip_logistics_model import compare_airport_access
from italy_honeymoon_model import load_honeymoon

FILE=Path(__file__).resolve().parent/"data"/"dq21_airport_evidence_2026_11.json"
BASES=("mulhouse","strasbourg","freiburg")

def load_travel_extension(path:Path=FILE)->dict:
    j=json.loads(path.read_text(encoding="utf-8"))
    if j.get("schema_version")!=1:raise ValueError("Dados de viagens inválidos")
    codes={r["airport_code"] for r in j["longhaul_examples"]}
    if codes!={"ZRH","FRA"}:raise ValueError("Aeroportos sem fonte")
    if any(r["published_for_trip_date_2027"] or r["quote_for_couple_2027"] is not None
           for r in j["longhaul_examples"]):
        raise ValueError("Disponibilidade 2027 não confirmada")
    if any(not r["source_url"].startswith("https://") for r in j["longhaul_examples"]+j["ground_samples"]):
        raise ValueError("Fonte de rota inválida")
    for sample in j["ground_samples"]:
        if sample["base_id"] not in BASES or sample["full_door_to_door"] or sample["minutes"]<=0:
            raise ValueError("Trecho de acesso inválido")
    # FIN06C3: fare advertisements outside the trip scope are context only.
    from evidence_validation import is_https_url, parse_iso_date
    from math import isfinite
    seen=set()
    for row in j.get("fare_context", []):
        if (not row["id"] or row["id"] in seen or row["direction"]!="roundtrip"
                or row["unit"]!="person_roundtrip" or row["currency"]!="BRL"
                or type(row["amount"]) not in (int,float) or not isfinite(row["amount"]) or row["amount"]<=0
                or not is_https_url(row["source_url"]) or not row["conditions"]
                or (row["end"] is not None and parse_iso_date(row["start"])>=parse_iso_date(row["end"]))
                or (row["end"] is None and (type(row.get("duration_days")) is not int or row["duration_days"]<=0))):
            raise ValueError("Referência aérea contextual inválida")
        parse_iso_date(row["checked_at"])
        parse_iso_date(row["start"])
        seen.add(row["id"])
    for row in j.get("fare_context_notes", []):
        if not is_https_url(row["source_url"]) or not row["name"] or not row["note"]:
            raise ValueError("Condições aéreas inválidas")
        parse_iso_date(row["checked_at"])
    lead_ids=set()
    for row in j.get("itinerary_leads", []):
        if (not row["id"] or row["id"] in lead_ids or not row["label"]
                or not isinstance(row["segments"],list) or len(row["segments"])<3
                or any(not isinstance(s,str) or not s.strip() for s in row["segments"])
                or not row["source_urls"] or not all(is_https_url(url) for url in row["source_urls"])
                or not row["conditions"] or row["complete_couple_total_brl"] is not None):
            raise ValueError("Itinerário exploratório inválido ou indevidamente precificado")
        lead_ids.add(row["id"])
    return j


def airfare_research_context():
    """Never substitute an incomplete/out-of-window observation for a whole trip."""
    j=load_travel_extension()
    return {"observations":deepcopy(j.get("fare_context",[])),
            "conditions":deepcopy(j.get("fare_context_notes",[])),
            "itinerary_leads":deepcopy(j.get("itinerary_leads",[])),
            "complete_couple_total_brl":None, "eligible_for_simulation":False}


def evaluate_travel_options(*,italy_variant:str|None=None,
                            italy_exit_airport:str|None=None,
                            final_brazil_airport:str|None=None)->dict:
    j=load_travel_extension()
    if italy_exit_airport not in (None,"NAP","FCO"):
        raise ValueError("Aeroporto italiano inválido")
    if final_brazil_airport not in (None,"GRU"):
        raise ValueError("Aeroporto brasileiro final ainda não pesquisado")
    old=compare_airport_access(itinerary_variant=italy_variant)
    scenarios={r["id"]:r for r in load_honeymoon()["scenarios"]}
    if italy_variant is not None and italy_variant not in scenarios:
        raise ValueError("Cenário italiano inválido")
    alloptions=[]
    for city in old["cities"]:
        base=city["base_id"]
        known=deepcopy(city["airport_options"])
        for code,name in (("ZRH","Zürich Flughafen"),("FRA","Frankfurt Flughafen")):
            samples=[dict(r) for r in j["ground_samples"]
                     if r["base_id"]==base and r["airport_code"]==code]
            known.append({"airport_code":code,"airport_name":name,
                          "known_segment_observations":samples,
                          "door_to_door_minutes":None,
                          "brazil_flight_confirmed":False,
                          "route_exists_in_2026":True,
                          "published_2027_complete_itinerary":False,
                          "ground_status":"station_partial" if samples else "not_researched",
                          "sources":[r["source_url"] for r in samples]})
        alloptions.append({"base_id":base,"airport_options":known})
    return {"cities":alloptions,"longhaul_examples":deepcopy(j["longhaul_examples"]),
            "italy_variant":italy_variant,"italy_exit_airport_hypothesis":italy_exit_airport,
            "italy_last_day_place":old["italy_scenario_last_day_location"],
            "naples_alibus_reference":deepcopy(j["naples_transfer_restriction"]),
            "final_brazil_airport_hypothesis":final_brazil_airport,
            "GRU_is_final_destination_confirmed":False,
            "flight_2027_confirmed":False,
            "full_trip_door_to_door_min":None,"price_couple_2027":None,
            "overnight_preflight_required":None,
            "missing":list(j["missing"]),"plan_changed":False}

def airport_decision_rows(result:dict)->list[dict]:
    return [{"base_id":row["base_id"],"airport_code":a["airport_code"],
             "ground_examples":len(a["known_segment_observations"]),
             "complete_door_to_door_min":None,"2027_airfare_couple":None,
             "2027_flight_confirmed":False}
            for row in result["cities"] for a in row["airport_options"]]


# LOG02B1 extends the existing DQ21 travel domain; pilot APIs above remain
# compatible for their original DQ20/21 consumers. No new routing engine.
ACCESS_FILE=Path(__file__).resolve().parent/"data"/"log02b1_airport_access_2026_12.json"
ACCESS_KINDS={"service","composed_services","dated_sample"}
DIRECTIONS={"to_airport","from_airport","both"}


def load_airport_inventory(path:Path=ACCESS_FILE)->dict:
    from evidence_validation import is_https_url,parse_iso_date
    from trip_plan_model import BASES as catalog_bases
    from math import isfinite
    data=json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema_version")!=1:
        raise ValueError("Inventário aeroportuário incompatível")
    parse_iso_date(data["checked_at"])
    airports,sources,records=data["airports"],data["sources"],data["records"]
    aliases=[alias for item in airports.values() for alias in item["aliases"]]
    if len(aliases)!=len(set(aliases)) or set(aliases)&set(airports):
        raise ValueError("Alias de aeroporto duplicado")
    for item in sources.values():
        if not is_https_url(item["url"]) or not item["note"]:
            raise ValueError("Fonte aeroportuária inválida")
        parse_iso_date(item["checked_at"])
    keys=set()
    for row in records:
        # Distinct samples of the same directed relation are legitimate.
        # Source aliases, prices and notes cannot make the same itinerary a new sample.
        if (row["base_id"] not in catalog_bases or row["airport_code"] not in airports
                or row["direction"] not in DIRECTIONS or row["kind"] not in ACCESS_KINDS
                or row["scope"]!="station_or_stop_to_airport_access"
                or len(row["path"])<2 or any(not isinstance(v,str) or not v.strip() for v in row["path"])
                or not row["sources"] or len(set(row["sources"]))!=len(row["sources"])
                or not set(row["sources"])<=set(sources) or not row["note"]
                or row.get("review_status") not in {"prior_inventory","source_checked"}):
            raise ValueError("Acesso aeroportuário inválido ou duplicado")
        duration=row.get("minutes_range")
        if duration is None and row.get("duration_basis") is not None:
            raise ValueError("Base de duração sem duração")
        if duration is not None and (not isinstance(duration,list) or len(duration)!=2 or any(type(v) is not int or v<=0 for v in duration)
                                     or duration[0]>duration[1] or row.get("duration_basis") not in
                                     {"dated_itinerary","operator_approximation","operator_advertised_minimum"}):
            raise ValueError("Duração de acesso inválida")
        if row["kind"]=="composed_services" and (duration is not None or row.get("fare") is not None
                                                or row.get("sample") is not None or len(row["path"])<3):
            raise ValueError("Não somar serviços desconectados")
        if row["kind"]=="dated_sample":
            if (duration is None or row.get("duration_basis")!="dated_itinerary" or row["direction"]=="both"
                    or not isinstance(row.get("evidence_extract"),str) or not row["evidence_extract"].strip()):
                raise ValueError("Amostra sem direção ou duração")
            from datetime import time
            sample=row["sample"]
            parse_iso_date(sample["date"])
            start=time.fromisoformat(sample["departure"])
            end=time.fromisoformat(sample["arrival"])
            if any(len(sample[field])!=5 or sample[field]!=parsed.isoformat(timespec="minutes")
                   for field,parsed in (("departure",start),("arrival",end))):
                raise ValueError("Horário deve ser local HH:MM")
            elapsed=(end.hour*60+end.minute)-(start.hour*60+start.minute)
            if duration!=[elapsed,elapsed] or type(sample["changes"]) is not int or sample["changes"]<0:
                raise ValueError("Amostra não conciliada")
        elif "sample" in row or row.get("duration_basis")=="dated_itinerary":
            raise ValueError("Amostra exige registro datado")
        sample=row.get("sample")
        # A change-count correction or extra metadata is not a new itinerary.
        # Without a train/service identifier, identical endpoints and times
        # are conservatively treated as the same observed sample.
        identity=tuple(sample[field] for field in ("date","departure","arrival")) if sample else None
        key=(row["base_id"],row["airport_code"],row["direction"],row["kind"],
             tuple(row["path"]),identity,
             None if sample else row.get("duration_basis"),
             None if sample else tuple(duration or ()))
        if key in keys:
            raise ValueError("Acesso aeroportuário duplicado")
        keys.add(key)
        if row["direction"]=="both" and (duration is not None or row.get("fare") is not None):
            raise ValueError("Não copiar duração automaticamente para sentido inverso")
        fare=row.get("fare")
        if fare is not None and (type(fare["amount"]) not in (int,float) or not isfinite(fare["amount"])
                                 or fare["amount"]<=0 or fare["currency"]!="EUR"
                                 or fare["unit"]!="person_oneway" or fare["basis"] not in
                                 {"advertised_from","published_sms_ticket"}):
            raise ValueError("Tarifa sem unidade ou base válida")
    for lead in data.get("research_leads",[]):
        if (lead["base_id"] not in catalog_bases or lead["airport_code"] not in airports
                or not is_https_url(lead["source_url"]) or not lead["note"]):
            raise ValueError("Lead aeroportuário inválido")
    if {row["base_id"] for row in records}!=catalog_bases:
        raise ValueError("Catálogo aeroportuário não cobre as bases oficiais")
    return data


def airport_access_inventory(base_ids=None, *, data=None, pilot=None, extension=None):
    """Read-only per-base/per-airport inventory, not a recommendation.

    Structural observations are not a synchronized itinerary. Legacy DQ20/21
    remain separate evidence with their original scope; never add durations
    or count shared legs as independent city-to-airport samples.
    """
    from trip_plan_model import BASES as catalog_bases
    from dq20_trip_logistics_model import load_airport_links
    selected=sorted(catalog_bases) if base_ids is None else list(base_ids)
    if not selected or len(selected)!=len(set(selected)) or not set(selected)<=catalog_bases:
        raise ValueError("Seleção de bases aeroportuárias inválida")
    data=load_airport_inventory() if data is None else data
    pilot=load_airport_links() if pilot is None else pilot
    extension=load_travel_extension() if extension is None else extension
    airports=data["airports"]
    options={}
    def get(base,code):
        key=(base,code)
        if key not in options:
            options[key]={"base_id":base,"airport_code":code,"airport_name":airports[code]["name"],
                          "observations":[],"legacy_dq20":[],"legacy_dq21":[],"research_leads":[]}
        return options[key]
    for row in data["records"]:
        if row["base_id"] in selected:
            option=get(row["base_id"],row["airport_code"])
            option["observations"].append({**deepcopy(row),
                "source_details":[deepcopy(data["sources"][s]) for s in row["sources"]]})
    for city in pilot["bases"]:
        if city["base_id"] not in selected:
            continue
        for row in city["airport_options"]:
            get(city["base_id"],row["airport_code"])["legacy_dq20"].append(deepcopy(row))
        # DQ21 listed FRA and ZRH as candidates, even when no ground sample
        # existed. Retain them as research leads, not documented coverage.
        for code in ("FRA","ZRH"):
            get(city["base_id"],code)
    for row in extension["ground_samples"]:
        if row["base_id"] in selected:
            get(row["base_id"],row["airport_code"])["legacy_dq21"].append(deepcopy(row))
    for lead in data.get("research_leads",[]):
        if lead["base_id"] in selected:
            get(lead["base_id"],lead["airport_code"])["research_leads"].append(deepcopy(lead))
    for option in options.values():
        obs=option["observations"]
        legacy=option["legacy_dq20"] or option["legacy_dq21"]
        kinds={row["kind"] for row in obs}
        option["evidence_kinds"]=sorted(kinds)
        option["status"]=("dated_sample" if "dated_sample" in kinds else
                          "published_service" if "service" in kinds else
                          "composed_structure" if "composed_services" in kinds else
                          "legacy_partial" if legacy else "research_lead")
        option["directions"]=sorted({d for row in obs for d in
                                     (("to_airport","from_airport") if row["direction"]=="both" else (row["direction"],))})
        option["door_to_door_minutes"]=None
        option["complete_ground_fare_couple_eur"]=None
        option["confirmed_2027"]=False
    cities=[{"base_id":base,"airport_options":[deepcopy(v) for (b,_),v in sorted(options.items()) if b==base]}
            for base in selected]
    return {"cities":cities,"selected_bases":selected,"plan_changed":False,"ranking":None,
            "flight_2027_confirmed":False,"full_trip_door_to_door_min":None}


def airport_inventory_coverage(inventory=None):
    """Reproducible counts, with a distinct denominator for every dimension."""
    inv=airport_access_inventory() if inventory is None else inventory
    cities=inv["cities"]
    opts=[o for c in cities for o in c["airport_options"]]
    observations=[o for p in opts for o in p["observations"]]
    def bases_where(predicate):
        return len({o["base_id"] for o in opts if predicate(o)})
    arrival={o["base_id"] for o in opts if "from_airport" in o["directions"]}
    departure={o["base_id"] for o in opts if "to_airport" in o["directions"]}
    return {"bases":len(cities),"structural_bases":bases_where(lambda o:bool(o["observations"])),
            "arrival_bases":len(arrival),"departure_bases":len(departure),
            "arrival_and_departure_bases":len(arrival&departure),
            "dated_sample_bases":bases_where(lambda o:"dated_sample" in o["evidence_kinds"]),
            "published_service_bases":bases_where(lambda o:"service" in o["evidence_kinds"]),
            "composed_structure_bases":bases_where(lambda o:"composed_services" in o["evidence_kinds"]),
            "source_checked_bases":bases_where(lambda o:any(r["review_status"]=="source_checked" for r in o["observations"])),
            "timed_arrival_bases":bases_where(lambda o:any(r.get("minutes_range") and r["direction"]=="from_airport" for r in o["observations"])),
            "timed_departure_bases":bases_where(lambda o:any(r.get("minutes_range") and r["direction"]=="to_airport" for r in o["observations"])),
            "unique_airport_pairs":len(opts),
            "structural_pairs":sum(bool(o["observations"]) for o in opts),
            "legacy_only_pairs":sum(o["status"]=="legacy_partial" for o in opts),
            "research_leads":sum(o["status"]=="research_lead" for o in opts),
            "observation_count":len(observations),
            "timed_bases":bases_where(lambda o:any(r.get("minutes_range") for r in o["observations"])),
            "dated_samples":sum(o["kind"]=="dated_sample" for o in observations),
            "fare_samples":sum(o.get("fare") is not None for o in observations),
            "both_directions_same_airport_bases":bases_where(lambda o:set(o["directions"])=={"to_airport","from_airport"}),
            "door_to_door_confirmed":0,"flight_2027_confirmed":0}


# LOG02B2: directed connectivity, shared by airports; no route search or budget writes.
CONNECTIVITY_FILE=Path(__file__).resolve().parent/"data"/"log02b2_connectivity_2026_12.json"


def load_connectivity_inventory(path:Path=CONNECTIVITY_FILE)->dict:
    from evidence_validation import is_https_url,parse_iso_date
    from math import isfinite
    data=json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema_version")!=1:
        raise ValueError("Inventário de conectividade incompatível")
    checked=parse_iso_date(data["checked_at"])
    sources=data["sources"]
    for source in sources.values():
        if (not is_https_url(source["url"]) or source["kind"] not in {"operator","secondary"}
                or not source["note"] or parse_iso_date(source["checked_at"])>checked):
            raise ValueError("Fonte de conectividade inválida")
    def evidence(row):
        ids=row["source_ids"]
        if not ids or len(ids)!=len(set(ids)) or not set(ids)<=set(sources):
            raise ValueError("Evidência sem fonte válida")
    def duration(row,bases):
        v=row["minutes"]
        if v is None:
            if row["minutes_basis"] is not None:
                raise ValueError("Base de duração sem valor")
        elif type(v) is not int or v<=0 or row["minutes_basis"] not in bases:
            raise ValueError("Duração inválida")
    codes=set(load_airport_inventory()["airports"])
    identities=set()
    for row in data["routes"]:
        evidence(row)
        a,b,kind=row["origin"],row["destination"],row["kind"]
        if not ((a in {"FCO","NAP"} and b in codes) or (a in codes and b=="GRU")):
            raise ValueError("Corredor ou direção inválidos")
        key=(a,b,kind)
        if key in identities or kind not in {"published_direct","connection","announced_direct"}:
            raise ValueError("Rota duplicada ou inválida")
        identities.add(key)
        hubs=row["alternative_hubs"]
        # Each code is an independent connection possibility, never a sequence.
        if (not isinstance(hubs,list) or bool(hubs)!=(kind=="connection")
                or any(not isinstance(v,str) or len(v)!=3 or not v.isascii() or not v.isalpha()
                       or not v.isupper() or v in {a,b} for v in hubs)
                or len(set(hubs))!=len(hubs) or "via" in row):
            raise ValueError("Alternativas de conexão inválidas")
        months=row["observed_service_months"]
        note=row["seasonality_note"]
        if months is not None:
            if (not isinstance(months,list) or not months or
                    any(type(v) is not int or not 1<=v<=12 for v in months) or
                    len(set(months))!=len(months) or not isinstance(note,str) or not note.strip()):
                raise ValueError("Sazonalidade inválida")
        elif note is not None:
            raise ValueError("Nota sazonal sem meses observados")
        if kind=="announced_direct":
            parse_iso_date(row["start_month"]+"-01")
        elif row["start_month"] is not None:
            raise ValueError("Data de início sem anúncio")
        duration(row,{"advertised_minimum","published_approximation"})
        if kind=="connection" and row["minutes"] is not None:
            raise ValueError("Tempo de conexão completa não confirmado")
    rail_keys=set()
    for row in data["rail_corridors"]:
        evidence(row)
        duration(row,{"published_average","advertised_minimum"})
        key=(row["origin"],row["destination"])
        if not all(isinstance(v,str) and v.strip() for v in key) or key in rail_keys:
            raise ValueError("Corredor ferroviário inválido")
        rail_keys.add(key)
    price_keys=set()
    documented_pairs={(a,b) for a,b,_ in identities}
    documented_pairs.update((r["airport_code"],r["destination_code"])
                            for r in load_travel_extension()["longhaul_examples"])
    for row in data["price_references"]:
        evidence(row)
        key=(row["origin"],row["destination"],row["scope"],row["unit"],row["currency"],row["basis"],row["period"])
        values=row["amounts"]
        if (key in price_keys or row["scope"] not in {"airport_pair","city_market","station_pair"}
                or row["unit"] not in {"person_oneway","person_roundtrip"}
                or row["currency"] not in {"EUR","CHF","USD","BRL"} or not row["period"]
                or row["basis"] not in {"advertised_minimum","historical_typical_range","observed_offer_range"}
                or not isinstance(values,list) or len(values)!=2
                or any(type(v) not in (int,float) or not isfinite(v) or v<=0 for v in values)
                or values[0]>values[1]
                or (row["basis"]=="advertised_minimum" and values[0]!=values[1])):
            raise ValueError("Referência de preço inválida")
        if row["basis"]=="observed_offer_range":
            samples=row.get("sample_amounts")
            if (not isinstance(samples,list) or len(samples)<2 or
                    any(type(v) not in (int,float) or not isfinite(v) or v<=0 for v in samples)
                    or len(set(samples))<2 or values!=[min(samples),max(samples)]):
                raise ValueError("Faixa de ofertas sem amostras conciliadas")
        elif "sample_amounts" in row:
            raise ValueError("Amostras exigem faixa observada")
        if row["scope"]=="airport_pair" and (row["origin"],row["destination"]) not in documented_pairs:
            raise ValueError("Preço sem par aeroportuário documentado")
        price_keys.add(key)
    return data


def connectivity_by_base(base_ids=None, *, data=None, access=None, legacy=None):
    """Join only direction-qualified ground access with directed route evidence.

    Announced routes remain separate; legacy DQ21 direct references are reused.
    Railway city corridors are not automatically airport or base connections.
    """
    data=load_connectivity_inventory() if data is None else data
    access=airport_access_inventory(base_ids) if access is None else access
    legacy=load_travel_extension() if legacy is None else legacy
    routes=[]
    for row in data["routes"]:
        routes.append({**deepcopy(row),"source_details":[deepcopy(data["sources"][s]) for s in row["source_ids"]]})
    for row in legacy["longhaul_examples"]:
        # Reuse route evidence, deliberately omit exact flight number/time.
        if not any(r["origin"]==row["airport_code"] and r["destination"]==row["destination_code"]
                   and r["kind"]=="published_direct" for r in routes):
            routes.append({"origin":row["airport_code"],"destination":row["destination_code"],
                           "kind":"published_direct","carriers":[row["carrier"]],"alternative_hubs":[],
                           "observed_service_months":None,"seasonality_note":None,
                           "minutes":row["reference_2026_min_flight"],"minutes_basis":"legacy_reference",
                           "start_month":None,"source_details":[{"url":row["source_url"],"kind":"operator",
                           "checked_at":legacy["checked_at"],"note":"Referência DQ21 histórica; não cotação 2027."}]})
    cities=[]
    for city in access["cities"]:
        options=[]
        for option in city["airport_options"]:
            code=option["airport_code"]
            directions=set(option["directions"])
            arrival=[deepcopy(r) for r in routes if r["destination"]==code and r["origin"] in {"FCO","NAP"}] if "from_airport" in directions else []
            departure=[deepcopy(r) for r in routes if r["origin"]==code and r["destination"]=="GRU"] if "to_airport" in directions else []
            options.append({"airport_code":code,"airport_name":option["airport_name"],
                            "ground_directions":sorted(directions),"ground_status":option["status"],
                            "italy_arrival":arrival,"brazil_return":departure,
                            "confirmed_2027":False,"complete_cost_couple":None})
        cities.append({"base_id":city["base_id"],"airport_options":options})
    return {"cities":cities,"rail_corridors":deepcopy(data["rail_corridors"]),
            "price_references":deepcopy(data["price_references"]),"sources":deepcopy(data["sources"]),
            "plan_changed":False,"ranking":None,"confirmed_2027":False}


def route_month_context(route, month):
    """Observed season only; unknown does not mean year-round or confirmed."""
    if type(month) is not int or not 1<=month<=12:
        raise ValueError("Mês inválido")
    months=route["observed_service_months"]
    return ("unknown" if months is None else
            "observed_month" if month in months else "outside_observed_window")


def connectivity_coverage(result=None):
    result=connectivity_by_base() if result is None else result
    def count(predicate):
        return sum(any(predicate(o) for o in city["airport_options"]) for city in result["cities"])
    return {"bases":len(result["cities"]),
            "italy_arrival_bases":count(lambda o:bool(o["italy_arrival"])),
            "rome_arrival_bases":count(lambda o:any(r["origin"]=="FCO" for r in o["italy_arrival"])),
            "naples_arrival_bases":count(lambda o:any(r["origin"]=="NAP" for r in o["italy_arrival"])),
            "september_arrival_not_flagged_bases":count(lambda o:any(r["kind"]!="announced_direct" and
                 route_month_context(r,9)!="outside_observed_window" for r in o["italy_arrival"])),
            "september_naples_arrival_not_flagged_bases":count(lambda o:any(r["origin"]=="NAP" and
                 r["kind"]!="announced_direct" and route_month_context(r,9)!="outside_observed_window"
                 for r in o["italy_arrival"])),
            "brazil_return_bases":count(lambda o:any(r["kind"]!="announced_direct" for r in o["brazil_return"])),
            "announced_return_bases":count(lambda o:any(r["kind"]=="announced_direct" for r in o["brazil_return"])),
            "direct_return_bases":count(lambda o:any(r["kind"]=="published_direct" for r in o["brazil_return"])),
            "price_references":len(result["price_references"]),"rail_corridors":len(result["rail_corridors"]),
            "confirmed_2027":0}


AIRFARE_COST_FIELDS=("international_outbound","between_stages","international_return","extra_baggage","airport_ground")


def manual_airfare_delta(costs,provision_brl,*,confirmed=False):
    """Whole BRL inputs for the existing integer adjustment; not a quote.
    Explicit zero is a declaration of inclusion elsewhere or non-use.
    """
    from decimal import Decimal
    if set(costs)!=set(AIRFARE_COST_FIELDS) or type(confirmed) is not bool:
        raise ValueError("Escopo aéreo inválido")
    if type(provision_brl) not in (int,float) or not Decimal(str(provision_brl)).is_finite() or provision_brl<0:
        raise ValueError("Provisão aérea inválida")
    for value in costs.values():
        if value is not None and (type(value) is not int or not 0<=value<=100000):
            raise ValueError("Informe valores inteiros em reais para o casal")
    missing=[key for key in AIRFARE_COST_FIELDS if costs[key] is None]
    total=sum(value for value in costs.values() if value is not None)
    if not missing and (costs["international_outbound"]<=0 or costs["international_return"]<=0):
        raise ValueError("Ida e retorno internacionais exigem valor positivo; divida o bilhete compartilhado sem duplicá-lo")
    delta=round(total-provision_brl) if not missing and confirmed else None
    if delta is not None and not -int(provision_brl)<=delta<=100000:
        raise ValueError("Ajuste fora dos limites da simulação")
    return {"partial_brl":total,"missing":missing,"eligible":delta is not None,
            "delta_brl":delta,"complete_hypothesis_brl":total if delta is not None else None,
            "quote_confirmed":False}


def invalidate_airfare_handoff(state,scope):
    """Only a copied structured adjustment is scope-bound; manual edits stay manual."""
    prior=state.get("fin06c3_airfare_handoff")
    if not isinstance(prior,dict):
        return False
    if state.get("unified_flight_extra",0)!=prior.get("delta"):
        state.pop("fin06c3_airfare_handoff",None)
        return False
    if prior.get("scope")!=scope:
        state["unified_flight_extra"]=0
        state.pop("fin06c3_airfare_handoff",None)
        return True
    return False


def airfare_handoff_scope(identity,plan,italy_days,stay,base,scenario,provision,italy_hypothesis):
    """Bind to actual applied Italian expense scope, not transient widget order."""
    from hashlib import sha256
    from italy_honeymoon_model import priced_visit_scope
    relevant=None
    if italy_hypothesis is not None:
        relevant={k:italy_hypothesis.get(k) for k in ("variant","window","snapshot",
            "airport_allocations","priced_visit_scope","components_eur","fx","replacement_brl")}
    scope=(identity,plan["plan_id"],plan["departure_date"],italy_days,stay,base,scenario,provision,
           plan.get("italy_proposal"),priced_visit_scope([v for v in plan.get("flexible_visits",[]) if v["stage"]=="Itália"]),relevant)
    return sha256(json.dumps(scope,sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:20]
