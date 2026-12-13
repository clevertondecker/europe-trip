"""UX3.8: bounded, exploratory travel quotes; not payments, reservations or commitments.

Money is serialized as Decimal strings. Quotes never mutate the TripPlan,
published evidence, budget spreadsheet or financial baseline.
"""
from __future__ import annotations
import json
import re
from copy import deepcopy
from datetime import date,datetime,timezone
from decimal import Decimal,InvalidOperation,ROUND_HALF_UP
from uuid import UUID,uuid4


CATEGORIES=("housing","flight","intercity_train","local_transport","outing","ticket")
UNITS=("stay","person_oneway","person_roundtrip","couple_roundtrip",
       "person","couple","night","month","visit")
CURRENCIES=("BRL","EUR","CHF")
LIMIT=60
MAX_BYTES=350_000


def _money(value:str, *, allow_zero=False)->Decimal:
    if not isinstance(value,str) or not value or len(value)>24:
        raise ValueError("Valor deve ser decimal em texto")
    try:amount=Decimal(value)
    except (InvalidOperation,ValueError) as exc:
        raise ValueError("Valor monetário inválido") from exc
    if not amount.is_finite() or amount<0 or (amount==0 and not allow_zero) or amount>Decimal("10000000"):
        raise ValueError("Valor fora dos limites")
    return amount


def normalize_input_amount(value: str, *, allow_zero=False) -> str:
    """Accept pt-BR input without changing the persisted Decimal contract."""
    if not isinstance(value, str):
        raise ValueError("Informe um valor monetário")
    value = value.strip()
    if "," in value:
        if not re.fullmatch(r"(?:[0-9]+|[0-9]{1,3}(?:\.[0-9]{3})+),[0-9]{1,2}", value):
            raise ValueError("Valor inválido; use 2.850,00 ou 2850.00")
        value = value.replace(".", "").replace(",", ".")
    elif not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", value):
        raise ValueError("Valor inválido; use 2.850,00 ou 2850.00")
    return format(_money(value, allow_zero=allow_zero), "f")


def _day(value):
    if value is None:return None
    if not isinstance(value,str):raise ValueError("Data inválida")
    return date.fromisoformat(value)


def _service_id(value):
    return isinstance(value,str) and re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,79}",value) is not None


def _validate_binding(quote):
    """Only one explicitly dated ticket or independent rail direction.

    A binding identifies the researched service, not an active adoption.
    Catalog membership and actual itinerary compatibility are separate gates.
    """
    binding=quote["binding"]
    category=quote["category"]
    if not isinstance(binding,dict) or category not in ("ticket","intercity_train"):
        raise ValueError("Vínculo de serviço não suportado")
    common={"conditions"}
    if category=="ticket":
        if (set(binding)!=common|{"destination_id","attraction_id","documented_free"}
                or not _service_id(binding["destination_id"])
                or not _service_id(binding["attraction_id"])
                or quote["city_id"]!=binding["destination_id"]
                or type(binding["documented_free"]) is not bool
                or quote["unit"] not in ("person","couple")):
            raise ValueError("Identifique o ingresso específico e sua unidade")
    else:
        if (set(binding)!=common|{"origin_id","destination_id","direction","fare_class"}
                or not _service_id(binding["origin_id"])
                or not _service_id(binding["destination_id"])
                or binding["origin_id"]==binding["destination_id"]
                or binding["direction"] not in ("outbound","inbound")
                or binding["fare_class"] not in ("first","second")
                or quote["city_id"]!=binding["destination_id" if binding["direction"]=="outbound" else "origin_id"]
                or quote["unit"] not in ("person_oneway","couple")):
            raise ValueError("Identifique uma direção ferroviária independente")
    conditions=binding["conditions"]
    if not isinstance(conditions,str) or not 1<=len(conditions.strip())<=700:
        raise ValueError("Informe condições materiais do serviço")
    if not quote["source_url"]:
        raise ValueError("Cotação vinculada exige fonte")
    if (quote["travelers"]!=2 or quote["quantity"]!=(1 if quote["unit"]=="couple" else 2)
            or not quote["start_date"] or quote["start_date"]!=quote["end_date"]):
        raise ValueError("Informe ocorrência de um dia e unidades para dois viajantes")
    free=category=="ticket" and binding["documented_free"]
    amount=_money(quote["amount"],allow_zero=free)
    if free and amount!=0:
        raise ValueError("Gratuidade documentada exige valor zero")


def validate_quote(quote:dict)->dict:
    required={"id","plan_id","name","category","city_id","amount","currency","unit",
              "quantity","travelers","start_date","end_date","source_url",
              "researched_at","notes","favorite"}
    if not isinstance(quote,dict) or not required<=set(quote) or set(quote)-required-{"binding","binding_revision"}:
        raise ValueError("Formato da cotação inválido")
    try:
        ident=UUID(quote["id"])
        if str(ident)!=quote["id"]:raise ValueError()
    except (ValueError,AttributeError,TypeError) as exc:
        raise ValueError("Identificador de cotação inválido") from exc
    pid=quote["plan_id"]
    if not isinstance(pid,str) or not pid.startswith("trip-") or len(pid)>100:
        raise ValueError("Plano associado inválido")
    if not isinstance(quote["name"],str) or not 1<=len(quote["name"].strip())<=90:
        raise ValueError("Descrição da cotação inválida")
    if quote["category"] not in CATEGORIES or quote["unit"] not in UNITS or quote["currency"] not in CURRENCIES:
        raise ValueError("Categoria, unidade ou moeda inválida")
    city=quote["city_id"]
    if city is not None and (not isinstance(city,str) or len(city)>80 or
                            not city.replace("_","").replace("-","").isalnum()):
        raise ValueError("Cidade inválida")
    if "binding" not in quote:
        _money(quote["amount"])
    if type(quote["quantity"]) is not int or not 1<=quote["quantity"]<=120:
        raise ValueError("Quantidade inválida")
    if type(quote["travelers"]) is not int or not 1<=quote["travelers"]<=10:
        raise ValueError("Viajantes inválidos")
    start,end=_day(quote["start_date"]),_day(quote["end_date"])
    if (start is None)!=(end is None) or (start and (end<start or (end==start and "binding" not in quote))):
        raise ValueError("Período inválido; fim deve ser posterior ao início")
    if (quote["category"]=="housing" and quote["unit"]=="stay" and start is None):
        raise ValueError("Estadia completa exige período")
    link=quote["source_url"]
    if link is not None and (not isinstance(link,str) or len(link)>400 or
                             not link.startswith("https://")):
        raise ValueError("Fonte inválida")
    researched=quote["researched_at"]
    if not isinstance(researched,str) or date.fromisoformat(researched)>date.today():
        raise ValueError("Data de pesquisa inválida")
    if not isinstance(quote["notes"],str) or len(quote["notes"])>700:
        raise ValueError("Observações inválidas")
    if type(quote["favorite"]) is not bool:
        raise ValueError("Favorito inválido")
    if "binding" in quote:
        _validate_binding(quote)
        try:
            revision=quote["binding_revision"]
            if str(UUID(revision))!=revision:
                raise ValueError()
        except (KeyError,ValueError,AttributeError,TypeError) as exc:
            raise ValueError("Revisão do vínculo inválida") from exc
    elif "binding_revision" in quote:
        raise ValueError("Revisão sem vínculo")
    return deepcopy(quote)


def new_quote(plan_id:str,name:str,category:str,amount:str,currency:str,unit:str,
              *,city_id:str|None=None,quantity:int=1,travelers:int=2,
              start_date:str|None=None,end_date:str|None=None,
              source_url:str|None=None,notes:str="",favorite:bool=False,
              researched_at:str|None=None,binding:dict|None=None)->dict:
    raw={"id":str(uuid4()),"plan_id":plan_id,"name":name,"category":category,
         "city_id":city_id,"amount":amount,"currency":currency,"unit":unit,
         "quantity":quantity,"travelers":travelers,"start_date":start_date,
         "end_date":end_date,"source_url":source_url,"researched_at":researched_at or date.today().isoformat(),
         "notes":notes,"favorite":favorite}
    if binding is not None:
        raw["binding"]=binding
        raw["binding_revision"]=str(uuid4())
    return validate_quote(raw)


def empty_collection()->dict:
    return {"schema_version":1,"revision":0,"quotes":[]}


def validate_collection(data:dict)->dict:
    if not isinstance(data,dict) or set(data)!={"schema_version","revision","quotes"} or data["schema_version"]!=1:
        raise ValueError("Coleção de cotações incompatível")
    if type(data["revision"]) is not int or data["revision"]<0:
        raise ValueError("Revisão inválida")
    quotes=data["quotes"]
    if not isinstance(quotes,list) or len(quotes)>LIMIT:
        raise ValueError("Limite de cotações excedido")
    seen=set()
    for quote in quotes:
        valid=validate_quote(quote)
        if valid["id"] in seen:raise ValueError("Cotação duplicada")
        seen.add(valid["id"])
    return deepcopy(data)


def encode_collection(data:dict)->bytes:
    raw=json.dumps(validate_collection(data),ensure_ascii=False,sort_keys=True).encode("utf-8")
    if len(raw)>MAX_BYTES:raise ValueError("Coleção muito grande")
    return raw


def decode_collection(raw:bytes)->dict:
    if not isinstance(raw,bytes) or not 0<len(raw)<=MAX_BYTES:
        raise ValueError("Arquivo de cotações inválido")
    try:return validate_collection(json.loads(raw.decode("utf-8")))
    except (UnicodeError,json.JSONDecodeError) as exc:
        raise ValueError("JSON de cotações inválido") from exc


def _binding_material(quote):
    """Only structured commercial fields affect the private quote revision."""
    if "binding" not in quote:
        return None
    keys=("plan_id","category","city_id","currency","unit","quantity","travelers",
          "start_date","end_date","source_url","researched_at","binding")
    return tuple(quote[k] for k in keys)+(_money(quote["amount"],allow_zero=True),)


def upsert_quote(collection:dict,quote:dict)->dict:
    data=validate_collection(collection)
    quote=validate_quote(quote)
    idx=next((i for i,q in enumerate(data["quotes"]) if q["id"]==quote["id"]),None)
    if idx is None:
        if len(data["quotes"])>=LIMIT:raise ValueError("Limite atingido")
        if "binding" in quote:
            quote["binding_revision"]=str(uuid4())
        data["quotes"].append(quote)
    else:
        if data["quotes"][idx]["plan_id"]!=quote["plan_id"]:
            raise ValueError("Não transferir cotação entre planos")
        old=data["quotes"][idx]
        if "binding" in quote:
            quote["binding_revision"]=(old["binding_revision"]
                if _binding_material(old)==_binding_material(quote)
                else str(uuid4()))
        data["quotes"][idx]=quote
    data["revision"]+=1
    return data


def remove_quote(collection:dict,quote_id:str)->dict:
    data=validate_collection(collection)
    remain=[q for q in data["quotes"] if q["id"]!=quote_id]
    if len(remain)==len(data["quotes"]):raise ValueError("Cotação ausente")
    data["quotes"]=remain
    data["revision"]+=1
    return data


def comparable_quotes(a:dict,b:dict)->bool:
    """Avoid pretending disparate prices refer to the same item or trip."""
    a,b=validate_quote(a),validate_quote(b)
    keys=("plan_id","category","currency","unit","quantity",
          "travelers","start_date","end_date")
    if not all(a[k]==b[k] for k in keys):
        return False
    if a["category"]=="housing":
        try:
            housing_quote_amount(a)
            housing_quote_amount(b)
        except ValueError:
            return False
        return True
    # Contextual legacy records remain incomparable. Only exact explicit
    # service identity and commercial conditions permit arithmetic.
    return "binding" in a and "binding" in b and a["binding"]==b["binding"]


def quote_difference(a:dict,b:dict)->Decimal|None:
    if not comparable_quotes(a,b):return None
    if a["category"]=="housing":
        return (housing_quote_amount(b)-housing_quote_amount(a)).quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)
    return ((_money(b["amount"],allow_zero=True)-_money(a["amount"],allow_zero=True))*a["quantity"]).quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)


def independent_dated_occurrence(plan,dest,day,groups=None):
    """Reuse the producer's calendar basket; adjacent different cities may share travel."""
    from rec08_economic_comparison_model import comparison_basket
    from financial_adoption_model import group_signature
    visit=comparison_basket([dest],plan)["visits"][0]
    return (visit["kind"]=="dated_day" and visit["dates"]==[day]
            and group_signature(plan,dest,groups) is None)


def bound_occurrence(quote, plan, catalog, groups=None):
    """Resolve only unambiguous, explicitly dated canonical occurrences.

    Return a stable service slot and its material scope. A research binding
    alone does not prove selection, date, group coverage or current adoption.
    The first producer integration is limited to the European stay, independent
    day outings, and native EUR/CHF; other research remains contextual.
    """
    q=validate_quote(quote)
    if q["plan_id"]!=plan["plan_id"] or "binding" not in q:
        raise ValueError("Pesquisa sem vínculo com este roteiro")
    if q["currency"] not in ("EUR","CHF"):
        raise ValueError("Moeda ainda não suportada na projeção vinculada")
    from itinerary_flow_model import selected_rows_for_stage, FRANCE_STAGE
    from destination_identity import outing_destination_id
    b=q["binding"]
    direction=b.get("direction")
    dest=b["origin_id"] if direction=="inbound" else b["destination_id"]
    if outing_destination_id(dest)!=dest:
        raise ValueError("Utilize a identidade canônica do destino")
    row=next((r for r in selected_rows_for_stage(plan,catalog,FRANCE_STAGE)
              if r["id"]==dest),None)
    day=q["start_date"]
    if row is None or row["exact_dates"]!=[day] or not independent_dated_occurrence(plan,dest,day,groups):
        raise ValueError("Ocorrência independente, única e datada não encontrada no roteiro")
    base=outing_destination_id(plan["base_city"])
    if q["category"]=="ticket":
        aid=b["attraction_id"]
        if aid not in row["attractions"]:
            raise ValueError("Experiência não selecionada")
        from ux62_supplemental_outings import supplemental_attractions
        item=next((a for a in (*catalog["attractions"],*supplemental_attractions())
                   if a["id"]==aid),None)
        if item is None or outing_destination_id(item["destination_id"])!=dest:
            raise ValueError("Experiência fora do destino")
        if item["ticket"]["status"]=="not_applicable":
            raise ValueError("Ingresso não aplicável à experiência selecionada")
        slot=("ticket",dest,aid)
    else:
        pair=(base,dest) if direction=="outbound" else (dest,base)
        if base==dest or pair!=(b["origin_id"],b["destination_id"]):
            raise ValueError("Trecho incompatível com a base e o sentido selecionados")
        # Existing ordinary independent fare producer has no first-class
        # eligibility contract. Keep those quotes as research for now.
        if b["fare_class"]!="second":
            raise ValueError("Classe ainda não suportada para adoção")
        slot=("rail",dest,direction)
    return {"slot":slot,"scope":(plan["plan_id"],base,day,slot)}


def reviewed_bound_quote(collection, plan, catalog, quote_id, revision, groups=None):
    """Pure admission gate. The caller must supply a current authoritative read.

    No collection (or a different revision) means no active private price.
    This does not assert that an arbitrary caller's cache is authoritative.
    """
    if collection is None:
        raise ValueError("Coleção privada indisponível; reconfirme a pesquisa")
    data=validate_collection(collection)
    q=next((q for q in data["quotes"] if q["id"]==quote_id),None)
    if q is None or q.get("binding_revision")!=revision or not revision:
        raise ValueError("Cotação removida ou alterada; revise a escolha")
    return q,bound_occurrence(q,plan,catalog,groups)


def housing_quote_amount(quote, *, charged_months=None):
    """Normalize a validated housing quote for its own dated window.

    Quantity 1 for monthly means a unit rate; >1 is explicitly billed
    monthly units. No extrapolation to a different window.
    """
    q=validate_quote(quote)
    if q["category"]!="housing" or q["travelers"]!=2 or not q["city_id"] or not q["start_date"]:
        raise ValueError("Informe cidade, datas e dois viajantes")
    nights=(date.fromisoformat(q["end_date"])-date.fromisoformat(q["start_date"])).days
    qty=q["quantity"]
    if q["unit"]=="stay" and qty==1 and charged_months is None:
        multiplier=Decimal(1)
    elif q["unit"]=="night" and qty in (1,nights) and charged_months is None:
        multiplier=Decimal(nights)
    elif q["unit"]=="month" and 1<=qty<=12:
        if charged_months is not None and (type(charged_months) is not int or not 1<=charged_months<=12):
            raise ValueError("Quantidade de mensalidades inválida")
        if qty>1 and charged_months not in (None,qty):
            raise ValueError("Preserve as mensalidades informadas na cotação")
        multiplier=Decimal(qty if qty>1 else charged_months) if qty>1 or charged_months is not None else Decimal(nights)/30
    else:
        raise ValueError("Unidade ou quantidade incompatível com a hospedagem")
    return _money(q["amount"])*multiplier


def housing_budget_whatif(quote:dict,plan:dict,allowance_brl,*,fx_brl_per_unit:str|None=None)->dict:
    """Estimate a dated housing alternative without modifying the plan.

    A different period gets a standalone estimate, never a full-plan delta.
    Monthly rates are illustrative 30-day prorations, not booking terms.
    """
    q=validate_quote(quote)
    def unavailable(reason):
        return {"delta_brl":None,"estimated_cost_brl":None,"reason":reason}
    if q["plan_id"]!=plan["plan_id"] or q["category"]!="housing":
        return unavailable("Cotação não pertence à hospedagem deste roteiro")
    if not q["city_id"]:
        return unavailable("Informe a cidade da hospedagem")
    if q["travelers"]!=2:
        return unavailable("A comparação exige dois viajantes")
    if q["start_date"] is None or q["end_date"] is None:
        return unavailable("Informe o período da hospedagem")
    nights=(date.fromisoformat(q["end_date"])-date.fromisoformat(q["start_date"])).days
    try:
        total=housing_quote_amount(q)
    except ValueError as exc:
        return unavailable(str(exc))
    basis=("Valor informado para a estadia" if q["unit"]=="stay" else
           "Tarifa por noite × noites" if q["unit"]=="night" else
           "Mensalidades informadas na cotação" if q["quantity"]>1 else
           "Estimativa proporcional a meses de 30 dias; cobrança real não confirmada")
    if q["currency"]=="BRL":
        rate=Decimal("1")
    elif fx_brl_per_unit is None:
        return unavailable("Câmbio de simulação não informado")
    else:
        rate=_money(fx_brl_per_unit)
    try:allowance=Decimal(str(allowance_brl))
    except (ValueError,InvalidOperation,TypeError) as exc:
        raise ValueError("Provisão inválida") from exc
    if not allowance.is_finite() or allowance<0:raise ValueError("Provisão inválida")
    actual=total*rate
    from rec08_economic_comparison_model import housing_window
    window=housing_window(plan)
    same_window=(q["start_date"],q["end_date"])==(window["checkin"],window["checkout"])
    result={"delta_brl":None,"estimated_cost_brl":str(actual.quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)),
            "nights":nights,"same_plan_window":same_window,
            "alternative_base":q["city_id"]!=plan["base_city"],
            "reason":basis+"; taxas não discriminadas podem estar ausentes"}
    if not same_window:
        result["reason"]+=". Período diferente do plano: sem substituição da provisão integral"
        return result
    result["delta_brl"]=str((actual-allowance).quantize(Decimal("0.01"),rounding=ROUND_HALF_UP))
    result["reason"]+=". Substituição hipotética da verba de moradia, não despesa adicional"
    return result


def cloud_load(store)->tuple[dict,int|None]:
    result=store.load()
    if result is None:return empty_collection(),None
    raw,gen=result
    return decode_collection(raw),gen


def cloud_save(store,collection,generation:int|None)->int:
    return store.save(encode_collection(collection),generation)
