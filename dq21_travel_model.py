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
    return j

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
