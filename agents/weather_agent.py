"""Open-Meteo forecast and conservative, product-independent screening.

Weather suitability is NOT pesticide approval. Project screening limits are
documented in AGRONOMY_QA.md; the registered label and onsite checks take priority.
"""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import math
import requests
import streamlit as st
from config import OPEN_METEO_URL, OPEN_METEO_TIMEZONE, WEATHER_CACHE_TTL, WEATHER_TIMEOUT

FIELDS = {"temperature_2m": (-50, 65), "relative_humidity_2m": (0, 100),
          "wind_speed_10m": (0, 300), "wind_gusts_10m": (0, 400),
          "precipitation": (0, 500), "precipitation_probability": (0, 100),
          "is_day": (0, 1)}
CURRENT = [f for f in FIELDS if f != "precipitation_probability"]
ZONE = ZoneInfo(OPEN_METEO_TIMEZONE)
SOURCE = "https://open-meteo.com/en/docs"

def number(v, limits):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise ValueError("missing or invalid weather measurement")
    if not limits[0] <= v <= limits[1]:
        raise ValueError("weather measurement out of range")
    return v

def local_time(value):
    return datetime.fromisoformat(value).replace(tzinfo=ZONE)

def now_local():
    return datetime.now(ZONE)

def parse_forecast(data, now=None):
    now = now or now_local()
    current = data["current"]
    current_at = local_time(current["time"])
    if abs((now-current_at).total_seconds()) > 90*60:
        raise ValueError("stale current forecast")
    units = {"temperature_2m": "°C", "relative_humidity_2m": "%",
             "wind_speed_10m": "km/h", "wind_gusts_10m": "km/h",
             "precipitation": "mm", "precipitation_probability": "%"}
    for section, fields in (("current", CURRENT), ("hourly", FIELDS)):
        for f in fields:
            if f in units and data[section+"_units"].get(f) != units[f]:
                raise ValueError("unexpected forecast unit")
    sample = {f: number(current[f], FIELDS[f]) for f in CURRENT}
    hourly = data["hourly"]
    rows = []
    for i, at in enumerate(hourly["time"]):
        dt = local_time(at)
        if now < dt <= now + timedelta(hours=24):
            row = {"time": dt.isoformat()}
            try:
                row.update({f: number(hourly[f][i], limits) for f, limits in FIELDS.items()})
            except (KeyError, IndexError, ValueError, TypeError):
                row["incomplete"] = True
            rows.append(row)
    daily = data.get("daily", {})
    try:
        tomorrow = (now.date()+timedelta(days=1)).isoformat()
        j = daily["time"].index(tomorrow)
        probability = number(daily["precipitation_probability_max"][j], (0,100))
        rain_mm = number(daily["precipitation_sum"][j], (0,500))
    except (ValueError, KeyError, IndexError, TypeError):
        probability = rain_mm = None
    return {"current": sample, "hourly": rows, "current_at": current_at.isoformat(),
            "fetched_at": now.isoformat(), "rain_probability": probability, "rain_mm": rain_mm,
            "rain_tomorrow": None if probability is None else probability >= 30 or rain_mm > 0,
            "weather_unavailable": False}

@st.cache_data(ttl=WEATHER_CACHE_TTL, show_spinner=False)
def _fetch_forecast(lat, lon):
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("invalid coordinates")
    r = requests.get(OPEN_METEO_URL, params={"latitude": lat, "longitude": lon,
        "current": ",".join(CURRENT), "hourly": ",".join(FIELDS),
        "daily": "precipitation_probability_max,precipitation_sum",
        "timezone": OPEN_METEO_TIMEZONE, "forecast_days": 2,
        "temperature_unit": "celsius", "wind_speed_unit": "kmh",
        "precipitation_unit": "mm"}, timeout=WEATHER_TIMEOUT)
    r.raise_for_status()
    return parse_forecast(r.json())

def get_weather_advice(lat, lon):
    try:
        return _fetch_forecast(round(float(lat),4), round(float(lon),4))
    except Exception:
        return {"weather_unavailable": True, "rain_tomorrow": None,
                "rain_probability": None, "rain_mm": None}

def hazards(row):
    reasons = []
    if row["wind_speed_10m"] < 3.2: reasons.append(("Very light wind: possible inversion/drift.", "Hawa bohat kam: inversion/drift ka khatra."))
    elif row["wind_speed_10m"] >= 9.6: reasons.append(("Wind exceeds the conservative screen.", "Hawa screen ki ehtiyati had se zyada hai."))
    if row["wind_gusts_10m"] >= 16: reasons.append(("Strong gusts forecast.", "Hawa ke tez jhonkay."))
    if row["temperature_2m"] >= 30 or (row["temperature_2m"] > 25 and row["relative_humidity_2m"] < 40):
        reasons.append(("Heat or hot, dry air increases drift/evaporation risk.", "Garmi ya khushk garam hawa se drift ka khatra."))
    if row["precipitation"] > 0 or row.get("precipitation_probability", 0) >= 30:
        reasons.append(("Rain or meaningful rain chance flagged.", "Barish ya barish ka imkaan."))
    if row["is_day"] != 1: reasons.append(("Darkness: inversion and visibility cannot be ruled out.", "Andhera: inversion aur kam roshni ka khatra."))
    return reasons

LABEL_CHECK = ("No product selected. Confirm the diagnosis, registered crop/disease label, growth stage, rainfast interval, PPE, PHI/REI and onsite wind/direction, leaf wetness and inversion with local extension. Weather alone never approves application.",
               "Koi dawa muntakhib nahin. Maqami extension se tashkhees, registered label, fasal ka marhala, barish ka waqfa, hifazat, PHI/REI, khet ki hawa/rukh, patton ki nami aur inversion ki tasdeeq karein. Sirf mausam spray ki ijazat nahin.")

def screen(vision, weather, now=None):
    def make(status, en, ur, reasons=()):
        return {"status":status,"label_en":en,"label_ur":ur,
                "reasons_en":[r[0] for r in reasons],"reasons_ur":[r[1] for r in reasons],
                "caution_en":LABEL_CHECK[0],"caution_ur":LABEL_CHECK[1]}
    if vision.get("api_failed") or vision.get("needs_clearer_photo") or vision.get("disease_key")=="unknown_disease":
        return make("unconfirmed","Diagnosis unconfirmed — do not spray","Tashkhees tasdeeq nahin — spray na karein")
    if vision.get("is_healthy"):
        return make("not_indicated","No spray indicated","Spray ki zaroorat nazar nahin aati")
    if vision.get("disease_key")=="wheat_barley_yellow_dwarf":
        return make("no_curative_spray","No curative spray for this virus","Is virus ka ilaji spray nahin",
                    [("Aphid management requires separate field assessment.", "Aphid control ke liye khet ki alag jaanch chahiye.")])
    now = now or now_local()
    try:
        fetched = datetime.fromisoformat(weather["fetched_at"])
        if not 0 <= (now-fetched).total_seconds() <= min(WEATHER_CACHE_TTL, 3600):
            raise ValueError("stale")
        cur = weather["current"]
        rows = [r for r in weather["hourly"] if datetime.fromisoformat(r["time"]) > now]
        def complete(block):
            return len(block)==3 and all(not r.get("incomplete") and all(f in r for f in FIELDS) for r in block) and all(
                datetime.fromisoformat(b["time"])-datetime.fromisoformat(a["time"])==timedelta(hours=1)
                for a,b in zip(block,block[1:]))
        first = rows[:3]
        if not complete(first) or datetime.fromisoformat(first[0]["time"])-now > timedelta(hours=1):
            raise ValueError("incomplete")
        reasons = hazards(cur)
        for row in first: reasons += hazards(row)
        reasons = list(dict.fromkeys(reasons))
        if reasons:
            later = any(complete(rows[i:i+3]) and not any(hazards(r) for r in rows[i:i+3]) for i in range(1,len(rows)-2))
            return make("later" if later else "postpone",
                        "Conditions may improve later — recheck" if later else "Postpone spraying",
                        "Baad mein mausam behtar ho sakta hai — dobara check karein" if later else "Spray multavi karein", reasons)
        return make("suitable","Weather appears suitable — checks required","Mausam munasib lagta hai — tasdeeq zaroori",
                    [("Current conditions and next three forecast hours pass a conservative screen, not a label-specific rainfast interval.",
                      "Abhi aur aglay teen forecast ghantay ehtiyati screen par pooray hain; yeh label ka rainfast waqfa nahin.")])
    except (ValueError, KeyError, TypeError, IndexError):
        return make("insufficient","Insufficient information to assess spraying conditions","Spray ki jaanch ke liye maloomat na-kafi",
                    [("Current/hourly data missing, incomplete, stale or demo-only. Reanalyze for live weather.",
                      "Abhi/ghantawar data na-mukammal, purana ya demo hai. Live mausam ke liye dobara jaanch karein.")])
