"""HOUSING01: private, user-supplied observations; not live quotes or a price engine.

The strict DATA26A v1 historical contract remains unchanged. This adapter
extends the same evidence vocabulary for flexible, declared market samples.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from urllib.parse import urlsplit, quote, urlencode
from copy import deepcopy
import json
import re

from money_units import amount, known_brl
from official_budget_model import REFERENCE_EUR_BRL, REFERENCE_CHF_BRL

REQUIRED=("private_entire_unit","private_bathroom","wifi_advertised",
          "workspace_suitable_declared","two_adults_supported")
OPTIONAL=("kitchen","heating","laundry","separate_workspace","internet_verified",
          "workspace_verified","available_on_dates")
LABELS=dict(zip(REQUIRED,("Imóvel inteiro","Banheiro privativo","Wi-Fi",
    "Espaço adequado para duas pessoas (pode ser compartilhado)","Capacidade para dois adultos")))
MAX_RECORDS=100
MAX_BYTES=300000
HOSTS={"airbnb.com","www.airbnb.com","airbnb.com.br","www.airbnb.com.br",
       "airbnb.fr","www.airbnb.fr","airbnb.de","www.airbnb.de","airbnb.ch","www.airbnb.ch"}


def window(checkin,checkout):
    a,b=date.fromisoformat(checkin),date.fromisoformat(checkout)
    if a.isoformat()!=checkin or b.isoformat()!=checkout or not (2026<=a.year<=b.year<=2028):
        raise ValueError("Datas de pesquisa devem estar entre 2026 e 2028.")
    n=(b-a).days
    if not 1<=n<=100:
        raise ValueError("A estadia deve ter entre 1 e 100 noites.")
    return n


def search_url(city,country,checkin,checkout):
    window(checkin,checkout)
    if not all(isinstance(v,str) and v.strip() and len(v)<=100 for v in (city,country)):
        raise ValueError("Cidade e país obrigatórios.")
    return ("https://www.airbnb.com/s/"+quote(city.strip()+"--"+country.strip(),safe="")+
            "/homes?"+urlencode({"checkin":checkin,"checkout":checkout,"adults":2}))


def listing_identity(url):
    p=urlsplit(url.strip())
    if p.scheme!="https" or p.netloc.lower() not in HOSTS or not re.fullmatch(r"/rooms/[0-9]{1,24}/?",p.path):
        raise ValueError("Use o link público individual do anúncio Airbnb (/rooms/…).")
    ident=p.path.strip("/").split("/")[-1]
    return ident,"https://www.airbnb.com/rooms/"+ident


def _text(v,maxlen=500,required=False):
    if v is None or v=="":
        if required: raise ValueError("Campo textual obrigatório.")
        return None
    if not isinstance(v,str) or not v.strip() or len(v)>maxlen:
        raise ValueError("Texto inválido.")
    return v.strip()


def _money(v):
    if v is None or v=="": return None
    if isinstance(v,bool): raise ValueError("Valor inválido.")
    d=amount(v)
    if d>10000000: raise ValueError("Valor fora do limite.")
    return float(d.quantize(Decimal("0.01"),rounding=ROUND_HALF_UP))


def compatibility(record):
    missing=[k for k in REQUIRED if record.get(k) is None]
    negative=[k for k in REQUIRED if record.get(k) is False]
    return {"state":"incompatible" if negative else "pending" if missing else "compatible",
            "missing":missing,"negative":negative}


def normalize(record,base_ids):
    if not isinstance(record,dict) or record.get("base_id") not in base_ids:
        raise ValueError("Cidade-base inválida.")
    ident,url=listing_identity(record["source_url"])
    checkin,checkout=record["checkin"],record["checkout"]
    nights=window(checkin,checkout)
    checked=date.fromisoformat(record["checked_at"])
    if checked.isoformat()!=record["checked_at"] or checked>date.fromisoformat(checkin):
        raise ValueError("Consulta deve preceder ou coincidir com check-in.")
    if type(record.get("travelers")) is not int or record["travelers"]!=2:
        raise ValueError("Pesquisa para dois adultos.")
    if record.get("platform","airbnb")!="airbnb":
        raise ValueError("Plataforma inválida.")
    out={"platform":"airbnb","listing_id":ident,"source_url":url,"base_id":record["base_id"],
         "name":_text(record.get("name"),150,True),"checkin":checkin,"checkout":checkout,
         "checked_at":checked.isoformat(),"travelers":2,"nights":nights,
         "currency":record.get("currency","EUR"),"total":_money(record.get("total")),
         "refundable_deposit":_money(record.get("refundable_deposit")),
         "notes":_text(record.get("notes"),500),"provenance":"user_supplied"}
    if out["currency"] not in ("EUR","CHF","BRL","GBP","USD"):
        raise ValueError("Moeda inválida.")
    for k in (*REQUIRED,*OPTIONAL,"mandatory_fees_included"):
        v=record.get(k)
        if v is not None and type(v) is not bool: raise ValueError("Condição inválida: "+k)
        out[k]=v
    # A total already includes applicable discounts and any declared fees.
    # No inferred components, deposit, availability, or independent verification.
    return out


def record_key(r):
    return (r["platform"],r["listing_id"],r["checkin"],r["checkout"],r["travelers"])


def validate_collection(records,base_ids):
    if not isinstance(records,list) or len(records)>MAX_RECORDS:
        raise ValueError("Limite de observações inválido.")
    clean=[normalize(r,base_ids) for r in records]
    if len({record_key(r) for r in clean})!=len(clean):
        raise ValueError("Anúncio duplicado no mesmo período.")
    return clean


def upsert(records,record,base_ids,*,replace=False):
    row=normalize(record,base_ids)
    rows=validate_collection(records,base_ids)
    key=record_key(row)
    if any(record_key(r)==key for r in rows) and not replace:
        raise ValueError("Anúncio já registrado neste período; use edição.")
    return validate_collection([r for r in rows if record_key(r)!=key]+[row],base_ids)


def encode(records,base_ids):
    raw=json.dumps({"schema_version":1,"observations":validate_collection(records,base_ids)},
                   ensure_ascii=False,sort_keys=True).encode()
    if len(raw)>MAX_BYTES: raise ValueError("Coleção muito grande.")
    return raw


def decode(raw,base_ids):
    if not isinstance(raw,bytes) or not 0<len(raw)<=MAX_BYTES: raise ValueError("Coleção inválida.")
    try: payload=json.loads(raw)
    except (ValueError,UnicodeError) as exc: raise ValueError("JSON inválido.") from exc
    if not isinstance(payload,dict) or set(payload)!={"schema_version","observations"} or payload["schema_version"]!=1:
        raise ValueError("Versão incompatível.")
    return validate_collection(payload["observations"],base_ids)


def market_projection(records,base_ids,research_window=None):
    """Only equal research dates, adults, requirements and known inclusive total.
    Separate from the REC08 documented subtotal, even for matching official dates.
    """
    rows=validate_collection(records,base_ids)
    if research_window is not None:
        if not isinstance(research_window,(tuple,list)) or len(research_window)!=2:
            raise ValueError("Janela de mercado inválida.")
        research_window=tuple(research_window)
        window(*research_window)
    result={}
    for base in base_ids:
        all_rows=[r for r in rows if r["base_id"]==base]
        current=[r for r in all_rows if (r["checkin"],r["checkout"])==research_window]
        counts={k:sum(compatibility(r)["state"]==k for r in current)
                for k in ("compatible","pending","incompatible")}
        priced=[]
        for r in current:
            if (compatibility(r)["state"]!="compatible" or r["mandatory_fees_included"] is not True
                    or r["total"] is None or r["currency"] not in ("EUR","CHF")
                    or r["available_on_dates"] is False):
                continue
            brl=known_brl({r["currency"]:r["total"]},REFERENCE_EUR_BRL,REFERENCE_CHF_BRL)
            eur=round(brl/REFERENCE_EUR_BRL,2)
            priced.append({**deepcopy(r),"total_brl":brl,"total_eur":eur,
                           "monthly_eur":round(eur*30/r["nights"],2)})
        values=[r["total_brl"] for r in priced]
        result[base]={"window":list(research_window) if research_window else None,
                      "counts":counts,"other_window_count":len(all_rows)-len(current),
                      "priced":priced,"range_brl":[min(values),max(values)] if values else None}
    return result
