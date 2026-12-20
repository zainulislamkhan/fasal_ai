"""Calculate per-application cost only from reviewed, dated local records.

The repository starts with NO verified records. Admins must review full label,
registration and local quote before adding records; no model can write them.
"""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from decimal import Decimal, InvalidOperation
from pathlib import Path
import json
from urllib.parse import urlparse

CATALOG = Path(__file__).resolve().parents[1]/"data"/"treatment_costs.json"
UNIT = {"ml":("volume",Decimal(1)), "L":("volume",Decimal(1000)),
        "g":("mass",Decimal(1)), "kg":("mass",Decimal(1000))}
MAX_QUOTE_AGE = 90

def _positive(v, zero=False):
    if isinstance(v,bool): raise ValueError("boolean")
    n = Decimal(str(v))
    if not n.is_finite() or n < 0 or (not zero and n == 0): raise ValueError("invalid number")
    return n

def _url(v):
    p = urlparse(v)
    if p.scheme != "https" or not p.netloc: raise ValueError("source URL required")
    return v

def _dated(v, today, age=None):
    d = date.fromisoformat(v)
    if d > today or (age is not None and today-d > timedelta(days=age)): raise ValueError("stale/future date")
    return d

def _calculate(r, today):
    for k in ("product","formulation","registration_id","reviewer","label_reference","quote_reference","locality"):
        if not isinstance(r[k],str) or not r[k].strip(): raise ValueError("missing review data")
    if r.get("approved") is not True: raise ValueError("not approved")
    _dated(r["review_date"],today,365)
    for k in ("registration_url","label_url","price_url"): _url(r[k])
    _dated(r["price_date"],today,MAX_QUOTE_AGE)
    pack_dim, pack_factor = UNIT[r["pack_unit"]]
    rate_dim, rate_factor = UNIT[r["rate_unit"]]
    if pack_dim != rate_dim or r.get("rate_basis") != "per_acre_per_application":
        raise ValueError("incompatible/unsupported rate")
    ratio = _positive(r["rate"])*rate_factor/(_positive(r["pack_size"])*pack_factor)
    material = (_positive(r["pack_price_pkr"])*ratio).quantize(Decimal("0.01"))
    labour = None
    if r.get("labour_pkr_per_acre") is not None:
        _url(r["labour_url"]); _dated(r["labour_date"], today, MAX_QUOTE_AGE)
        labour = _positive(r["labour_pkr_per_acre"],zero=True).quantize(Decimal("0.01"))
    return {"material":str(material),"labour":str(labour) if labour is not None else None,
            "total":str(material+labour) if labour is not None else None,
            "product":r["product"],"formulation":r["formulation"],"price_date":r["price_date"],
            "pack_size":str(r["pack_size"]),"pack_unit":r["pack_unit"],"pack_price_pkr":str(r["pack_price_pkr"]),
            "rate":str(r["rate"]),"rate_unit":r["rate_unit"],"label_reference":r["label_reference"],"review_date":r["review_date"],
            "price_url":r["price_url"],"quote_reference":r["quote_reference"],"label_url":r["label_url"],
            "registration_url":r["registration_url"],"locality":r["locality"],
            "labour_url":r.get("labour_url"),"labour_date":r.get("labour_date")}

def estimate(result, locality, records=None, today=None):
    if result.get("is_healthy"): return {"status":"not_indicated"}
    if result.get("api_failed") or result.get("needs_clearer_photo") or result.get("disease_key")=="unknown_disease":
        return {"status":"unconfirmed"}
    if result.get("disease_key")=="wheat_barley_yellow_dwarf": return {"status":"no_curative_spray"}
    if result.get("mode")=="demo": return {"status":"demo"}
    if records is None:
        try: records = json.loads(CATALOG.read_text())["records"]
        except (OSError, ValueError, KeyError, TypeError): records = []
    # Quotes are conditional comparisons only; no selection or endorsement.
    today = today or datetime.now(ZoneInfo("Asia/Karachi")).date()
    quotes = []
    for r in records if isinstance(records,list) else []:
        try:
            if (r["crop"],r["disease_key"]) != (result.get("crop"),result.get("disease_key")): continue
            if r["locality"].casefold() not in (str(locality).casefold(),"pakistan"): continue
            # Stage-specific quotes only match a known, reviewed stage.
            if result.get("growth_stage","Unknown") not in r.get("growth_stages",[]) or result.get("growth_stage","Unknown")=="Unknown": continue
            quotes.append(_calculate(r,today))
        except (ValueError, KeyError, TypeError, InvalidOperation, ArithmeticError, AttributeError):
            continue
    return {"status":"available" if quotes else "unavailable","quotes":quotes}
