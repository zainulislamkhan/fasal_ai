"""Treatment agent: local cards first, optional LLM polish for ONE language.

Failover order (ONE model at a time, 7s timeout, blank keys skipped):
  Groq gpt-oss-20b -> Groq gpt-oss-120b -> Groq qwen3.8-27b
  -> OpenRouter nemotron-3-ultra -> OpenRouter nemotron-3.5-lightning
  -> local treatment_cards.json (0 LLM calls)
"""

import time

import requests
import streamlit as st

from config import (
    DEFAULT_COOLDOWN_SECONDS,
    DEFAULT_DISCLAIMER_EN,
    DEFAULT_DISCLAIMER_UR,
    GROQ_URL,
    OPENROUTER_URL,
    REQUIRED_LABEL_SENTENCE_EN,
    SECRET_GROQ,
    SECRET_OPENROUTER,
    TREATMENT_CARDS_PATH,
    TREATMENT_MODELS,
    TREATMENT_TIMEOUT,
    get_secret,
    is_model_allowed,
)
from utils.json_utils import extract_json, load_json_file

REQUIRED_LABEL_SENTENCE_UR = (
    "Product label par amal karein aur mukami agriculture officer se tasdeeq karein."
)

_FALLBACK_CARD = {
    "disease_name_en": "Unrecognized Problem",
    "disease_name_ur": "Na-maloom Masla",
    "symptoms_en": ["Symptoms could not be matched to a known disease"],
    "severity_default": "Unknown",
    "steps_en": [
        "Take a clearer, close-up photo of one affected leaf in daylight.",
        "Show the affected plants to a local agriculture officer.",
        "Do not spray anything until the problem is confirmed.",
    ],
    "steps_ur": [
        "Din ki roshni mein ek mutasir patte ki saaf, qareeb se tasveer lein.",
        "Mutasir paudhe mukami agriculture officer ko dikhayein.",
        "Masla confirm hone tak koi spray na karein.",
    ],
    "spray_advice_en": "No spray recommended until the problem is confirmed. "
    + REQUIRED_LABEL_SENTENCE_EN,
    "spray_advice_ur": "Masla confirm hone tak spray na karein. " + REQUIRED_LABEL_SENTENCE_UR,
    "cost_range_pkr": "Cost cannot be estimated until the problem is confirmed",
    "disclaimer_en": DEFAULT_DISCLAIMER_EN,
    "disclaimer_ur": DEFAULT_DISCLAIMER_UR,
}

class _LLMError(Exception):
    """One LLM attempt failed (message is safe to log)."""


# ---------------------------------------------------------------------------
# Cards
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def _load_cards() -> dict:
    cards = load_json_file(TREATMENT_CARDS_PATH, {})
    return cards if isinstance(cards, dict) else {}


def get_card(disease_key: str) -> dict:
    """Return the treatment card for disease_key (falls back to unknown_disease)."""
    cards = _load_cards()
    card = cards.get(disease_key) or cards.get("unknown_disease") or _FALLBACK_CARD
    return card


# ---------------------------------------------------------------------------
# Cooldown (HTTP 429) tracking in session_state, per model
# ---------------------------------------------------------------------------
def _cooldown_map(provider: str) -> dict:
    key = f"{provider}_cooldown_until"
    current = st.session_state.get(key)
    if not isinstance(current, dict):
        current = {}
        st.session_state[key] = current
    return current


def _retry_after_seconds(response) -> int:
    try:
        value = float(response.headers.get("Retry-After", ""))
    except Exception:
        value = float(DEFAULT_COOLDOWN_SECONDS)
    return max(1, min(int(value), 600))


# ---------------------------------------------------------------------------
# Prompt + validation
# ---------------------------------------------------------------------------
def _build_messages(card, disease_key):
    return [{"role":"system","content":"Order the approved actions by priority. Return only JSON with a permutation of zero-based indices: {\"order\":[0,1,2]}. Do not produce text or add advice."},
            {"role":"user","content":f"Condition: {disease_key}. Approved actions: {list(enumerate(card.get('steps_en',[])))}"}]

def _validate_order(parsed, count):
    if not isinstance(parsed,dict) or set(parsed) != {"order"}: return None
    order = parsed["order"]
    if not isinstance(order,list) or len(order)!=count or any(type(i) is not int for i in order): return None
    return order if sorted(order)==list(range(count)) else None

# ---------------------------------------------------------------------------
# One LLM attempt
# ---------------------------------------------------------------------------
def _call_llm(attempt: dict, api_key: str, messages: list) -> str:
    provider = attempt["provider"]
    model = attempt["model"]
    if not is_model_allowed(model):
        raise _LLMError("model is deprecated, skipped")

    url = GROQ_URL if provider == "groq" else OPENROUTER_URL
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {"model": model, "messages": messages}
    payload.update(attempt.get("extra", {}))

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=TREATMENT_TIMEOUT)
    except requests.exceptions.Timeout:
        raise _LLMError(f"timeout after {TREATMENT_TIMEOUT}s")
    except requests.exceptions.ConnectionError:
        raise _LLMError("connection error")
    except Exception as exc:
        raise _LLMError(type(exc).__name__)

    if response.status_code == 429:
        seconds = _retry_after_seconds(response)
        _cooldown_map(provider)[model] = time.time() + seconds
        raise _LLMError(f"HTTP 429 rate limited, cooling down {seconds}s")
    if response.status_code != 200:
        raise _LLMError(f"HTTP {response.status_code}")

    try:
        content = response.json()["choices"][0]["message"].get("content") or ""
    except Exception:
        raise _LLMError("unexpected response shape")

    if not content.strip():
        raise _LLMError("empty response")
    return content


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------
def get_treatment(vision: dict, weather: dict, language: str, use_llm_polish: bool) -> dict:
    from agents.weather_agent import screen
    disease = vision.get("disease_key","unknown_disease")
    unknown = vision.get("needs_clearer_photo") or vision.get("api_failed")
    card = get_card("unknown_disease" if unknown else disease)
    out = {"steps_en":list(card.get("steps_en",[])), "steps_ur":list(card.get("steps_ur",[])),
           "prevention_en":card.get("prevention_en",[]),"prevention_ur":card.get("prevention_ur",[]),
           "sources":card.get("sources",[]),
           "stage_en":card.get("stage_en","Confirm growth stage with local extension."),
           "stage_ur":card.get("stage_ur","Maqami extension se fasal ka marhala confirm karein."),
           "disclaimer_en":card.get("disclaimer_en",DEFAULT_DISCLAIMER_EN),
           "disclaimer_ur":card.get("disclaimer_ur",DEFAULT_DISCLAIMER_UR),
           "treatment_provider":"Local treatment_cards.json","failover_log":[],
           "calls":{"roboflow_calls":0,"openrouter_calls":0,"groq_calls":0},"cache_hit":False}
    stage = vision.get("growth_stage","Unknown")
    stage_note={
        "Heading":("Ask extension to inspect upper leaves and heads at this yield-sensitive stage.","Is aham marhalay par extension se upar ke patton aur baliyon ki jaanch karwayein."),
        "Grain filling":("Confirm remaining yield risk and harvest timing before considering any treatment.","Ilaaj se pehle paidawar ka baqi khatra aur katai ka waqt tasdeeq karein."),
        "Fruiting":("Inspect fruit as well as foliage and establish intended harvest date; label pre-harvest restrictions are essential.","Phal aur pattay dekhein aur katai ka waqt maloom karein; label ki katai se pehle ki pabandi zaroori hai."),
        "Seedling":("Check the nursery and transplant health; avoid spreading suspected infection to healthy plants.","Paneeri ki sehat check karein; shak wali bimari sehatmand paudhon tak na phailay.")
    }.get(stage)
    if stage_note and not unknown and disease!="unknown_disease":
        out["stage_en"]+=" "+stage_note[0]
        out["stage_ur"]+=" "+stage_note[1]
    guidance = screen(vision,weather or {})
    for lang in ("en","ur"):
        out["spray_advice_"+lang] = guidance["label_"+lang]+". "+guidance["caution_"+lang]
    log=out["failover_log"]
    if unknown or vision.get("is_healthy") or disease=="unknown_disease" or not use_llm_polish:
        log.append("Reviewed local guidance used; AI ordering skipped.")
        return out
    cache = st.session_state.setdefault("approved_order_cache",{})
    count=len(out["steps_en"])
    key=(disease,tuple(out["steps_en"]),tuple(out["steps_ur"]))
    def apply(order,provider,cached=False):
        for lang in ("en","ur"):
            out["steps_"+lang]=[out["steps_"+lang][i] for i in order]
        out["treatment_provider"]=provider
        out["cache_hit"]=cached
    if key in cache:
        order, provider=cache[key]
        if _validate_order({"order":order},count) is not None:
            apply(order,provider,True); log.append("Reviewed action order from cache."); return out
    for attempt in TREATMENT_MODELS:
        provider,model=attempt["provider"],attempt["model"]
        label=f"{'Groq' if provider=='groq' else 'OpenRouter'} {model}"
        api_key=get_secret(SECRET_GROQ if provider=="groq" else SECRET_OPENROUTER)
        if not api_key or _cooldown_map(provider).get(model,0)>time.time():
            log.append(f"Skipped {label}: unavailable or cooling down."); continue
        out["calls"][f"{provider}_calls"]+=1
        try:
            order=_validate_order(extract_json(_call_llm(attempt,api_key,_build_messages(card,disease))),count)
        except Exception:
            log.append(f"Failed {label}: request failed."); continue
        if order is None:
            log.append(f"Rejected {label}: invalid ordering."); continue
        apply(order,label); cache[key]=(order,label)
        log.append(f"Success {label}: approved actions reordered.")
        return out
    log.append("Local guidance used after AI ordering fallback.")
    return out
