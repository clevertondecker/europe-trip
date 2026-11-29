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
from statistics import median
from hashlib import sha256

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
    if not isinstance(url,str): raise ValueError("URL inválida.")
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


def _parse_optional_amount(v):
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
         "currency":record.get("currency","EUR"),"total":_parse_optional_amount(record.get("total")),
         "refundable_deposit":_parse_optional_amount(record.get("refundable_deposit")),
         "notes":_text(record.get("notes"),500),"provenance":"user_supplied"}
    if out["currency"] not in ("EUR","CHF","BRL","GBP","USD"):
        raise ValueError("Moeda inválida.")
    for k in (*REQUIRED,*OPTIONAL,"mandatory_fees_included"):
        v=record.get(k)
        if v is not None and type(v) is not bool: raise ValueError("Condição inválida: "+k)
        out[k]=v
    # User-supplied claims never constitute independent verification.
    for k in ("internet_verified","workspace_verified"):
        out[k]=None
    evidence=record.get("evidence_basis") or "unknown"
    if evidence not in ("unknown","advertised","host_confirmed","user_observed"):
        raise ValueError("Origem da evidência inválida.")
    out["evidence_basis"]=evidence
    for k in ("size_m2","bedrooms","rating","review_count","internet_speed_mbps"):
        v=_parse_optional_amount(record.get(k))
        if v is not None and k in ("bedrooms","review_count") and int(v)!=v:
            raise ValueError("Contagem deve ser inteira.")
        if k=="rating" and v is not None and v>5:
            raise ValueError("Avaliação deve estar entre zero e cinco.")
        out[k]=int(v) if v is not None and k in ("bedrooms","review_count") else v
    for k in ("cancellation_terms","payment_terms","commercial_terms"):
        out[k]=_text(record.get(k),500)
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


def normalize_window(value):
    if value is None: return None
    if not isinstance(value,(tuple,list)) or len(value)!=2:
        raise ValueError("Janela de mercado inválida.")
    window(*value)
    return tuple(value)


def encode(records,base_ids,research_window=None):
    raw=json.dumps({"schema_version":2,"observations":validate_collection(records,base_ids),
                    "market_window":normalize_window(research_window)},
                   ensure_ascii=False,sort_keys=True).encode()
    if len(raw)>MAX_BYTES: raise ValueError("Coleção muito grande.")
    return raw


def decode_archive(raw,base_ids):
    if not isinstance(raw,bytes) or not 0<len(raw)<=MAX_BYTES: raise ValueError("Coleção inválida.")
    try: payload=json.loads(raw)
    except (ValueError,UnicodeError) as exc: raise ValueError("JSON inválido.") from exc
    if not isinstance(payload,dict): raise ValueError("Versão incompatível.")
    version=payload.get("schema_version")
    if type(version) is not int or (version==1 and set(payload)!={"schema_version","observations"}) or (
            version==2 and set(payload)!={"schema_version","observations","market_window"}) or version not in (1,2):
        raise ValueError("Versão incompatível.")
    rows=validate_collection(payload["observations"],base_ids)
    selected=normalize_window(payload.get("market_window"))
    if version==1:
        windows={(r["checkin"],r["checkout"]) for r in rows}
        selected=next(iter(windows)) if len(windows)==1 else None
    return rows,selected


def decode(raw,base_ids):
    """Compatibility API for callers needing only the observations."""
    return decode_archive(raw,base_ids)[0]


def stable_id(row):
    return sha256(json.dumps(record_key(row)).encode()).hexdigest()[:24]


def pasted_listing(text):
    """Extract only a single unambiguous public URL; review remains mandatory."""
    if not isinstance(text,str) or len(text)>10000: raise ValueError("Texto inválido ou muito longo.")
    links=set()
    for candidate in re.findall(r"""https://[^\s<>"']+""",text):
        try: links.add(listing_identity(candidate.rstrip(".,;)"))[1])
        except ValueError: continue
    if len(links)!=1: raise ValueError("Cole texto contendo exatamente um anúncio Airbnb identificável.")
    return next(iter(links))


def sample_stats(values):
    if not values: return None
    return {"min":round(min(values),2),"median":round(median(values),2),"max":round(max(values),2)}


def market_amount_brl(value,currency):
    """Original BRL needs no conversion; foreign amounts use UX127 references."""
    if currency=="BRL":
        return float(amount(value))
    if currency in ("EUR","CHF"):
        return known_brl({currency:value},REFERENCE_EUR_BRL,REFERENCE_CHF_BRL)
    return None


def eligible_market_price(record):
    """Shared gate for a declared, inclusive price; not booking verification."""
    return (compatibility(record)["state"]=="compatible"
            and record["mandatory_fees_included"] is True
            and record["total"] is not None
            and record["currency"] in ("EUR","CHF","BRL")
            and record["available_on_dates"] is not False)


def market_projection(records,base_ids,research_window=None):
    """Only equal research dates, adults, requirements and known inclusive total.
    Separate from the REC08 documented subtotal, even for matching official dates.
    """
    rows=validate_collection(records,base_ids)
    research_window=normalize_window(research_window)
    result={}
    for base in base_ids:
        all_rows=[r for r in rows if r["base_id"]==base]
        current=[r for r in all_rows if (r["checkin"],r["checkout"])==research_window]
        counts={k:sum(compatibility(r)["state"]==k for r in current)
                for k in ("compatible","pending","incompatible")}
        priced=[]
        for r in current:
            if not eligible_market_price(r):
                continue
            brl=market_amount_brl(r["total"],r["currency"])
            eur=round(brl/REFERENCE_EUR_BRL,2)
            priced.append({**deepcopy(r),"total_brl":brl,"total_eur":eur,
                           "nightly_eur":round(eur/r["nights"],2),"monthly_eur":round(eur*30/r["nights"],2)})
        values=[r["total_brl"] for r in priced]
        result[base]={"window":list(research_window) if research_window else None,
                      "counts":counts,"researched":len(current),"other_window_count":len(all_rows)-len(current),
                      "total_stats_brl":sample_stats(values),
                      "nightly_stats_eur":sample_stats([r["total_eur"]/r["nights"] for r in priced]),
                      "monthly_stats_eur":sample_stats([r["total_eur"]*30/r["nights"] for r in priced]),
                      "priced":priced,"range_brl":[min(values),max(values)] if values else None}
    return result
