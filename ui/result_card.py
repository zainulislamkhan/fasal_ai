"""Bilingual responsive diagnosis Bento Grid; no fabricated live metrics."""
import html
import math
import streamlit as st
from agents.treatment_agent import get_card
from agents.weather_agent import screen
from config import DEFAULT_DISCLAIMER_EN, DEFAULT_DISCLAIMER_UR
from ui.layout import tr


def safe(value) -> str:
    return html.escape(str(value if value is not None else ""))


def list_html(items, ordered=False):
    tag = "ol" if ordered else "ul"
    return f'<{tag}>'+''.join(f'<li>{safe(item)}</li>' for item in items or [])+f'</{tag}>'


def tile(title, body, size=""):
    return f'<section class="fd-card {size}"><h3>{safe(title)}</h3>{body}</section>'


def render_result_card(result: dict, language: str) -> None:
    t = lambda en, ur: tr(language, en, ur)
    suffix = "ur" if language == "Roman Urdu" else "en"
    card = get_card(result.get("disease_key", "unknown_disease"))
    demo = result.get("mode") == "demo"
    mode = t("Illustrative demo — not live", "Misaali demo — live nahin") if demo else t("Live photo assessment", "Live tasveer ki jaanch")
    st.subheader(t("Crop health report", "Fasal ki sehat ki report"))
    st.caption(f"{mode} • {t('Wheat','Gandum') if result.get('crop')=='Wheat' else t('Tomato','Tamatar')} • {result.get('city','')}")
    disclaimer = result.get(f"disclaimer_{suffix}") or (DEFAULT_DISCLAIMER_UR if suffix == 'ur' else DEFAULT_DISCLAIMER_EN)
    failed = result.get("api_failed")
    unknown = result.get("needs_clearer_photo") or result.get("disease_key") == "unknown_disease"
    if failed:
        st.error(t("Live analysis could not be completed. Try again or load a clearly labelled demo.", "Live jaanch mukammal nahin hui. Dobara koshish karein ya demo dekhein."))
    elif unknown:
        st.warning(t("No reliable diagnosis. Upload a clearer photo or seek local confirmation. Do not spray based on this result.", "Bharosaymand tashkhees nahin. Saaf tasveer dein ya maqami tasdeeq lein. Is natijay par spray na karein."))
    healthy = bool(result.get("is_healthy"))
    title = t("Diagnosis unavailable","Tashkhees dastiyab nahin") if failed or unknown else t("Crop appears healthy","Fasal sehatmand nazar aati hai") if healthy else card.get(f"disease_name_{suffix}") or result.get("disease_name")
    quality = result.get("image_quality","unreported")
    match = result.get("crop_match","unreported")
    quality_labels={"usable":t("Usable","Munasib"),"poor":t("Poor","Kharab"),"uncertain":t("Uncertain","Ghair yaqini"),"unreported":t("Not reported","Report nahin")}
    match_labels={"matches":t("Matches","Milti hai"),"mismatch":t("Mismatch","Nahin milti"),"uncertain":t("Uncertain","Ghair yaqini"),"unreported":t("Not reported","Report nahin")}
    note = t("Illustrative demo, not a live diagnosis.","Misaali demo, live tashkhees nahin.") if demo else t("Tentative photo classification; confirm locally. Photo checks are model-reported, not independent validation.","Tasveer ki mumkinah tashkhees; maqami tasdeeq karein. Photo checks model ne report kiye hain.")
    intro=f'<div class="fd-title">{safe(title)}</div><p>{safe(note)}</p>'
    if not demo and not failed:
        intro+=f'<p>{safe(t("Photo quality","Tasveer ka mayar"))}: {safe(quality_labels.get(quality,quality_labels["unreported"]))} · {safe(t("Crop match","Fasal ki pehchan"))}: {safe(match_labels.get(match,match_labels["unreported"]))}</p>'
    try:
        score=float(result.get("confidence"))
        score=score if math.isfinite(score) and 0<=score<=100 and not failed else None
    except (TypeError,ValueError): score=None
    score_text=f"{score:.0f}/100" if score is not None else t("Not supplied","Dastiyab nahin")
    meter=f'<div class="fd-meter" role="meter" aria-label="Model score" aria-valuemin="0" aria-valuemax="100" aria-valuenow="{score:.0f}"><span style="width:{score:.0f}%"></span></div>' if score is not None else ""
    obs=result.get("field_observation")
    if obs:
        severity=f'<div class="fd-value">{safe(obs["percent"])}%</div><p>{safe(t("User-reported mean symptomatic area across sampled leaves","Aap ki paimaish: sample patton ka ausat mutasir raqba"))} ({safe(obs["count"])} {safe(t("leaves","patte"))}). {safe(t("Not field-wide severity or confirmed disease area.","Pooray khet ki shiddat ya tasdeeq-shuda bimari ka raqba nahin."))}</p>'
    else:
        severity=f'<div class="fd-pill">{safe(t("Not measured","Paimaish nahin hui"))}</div><p>{safe(t("A photo cannot establish field-wide severity. Sample multiple leaves and record a measurement in Advanced options if available.","Tasveer se khet ki shiddat maloom nahin hoti. Mukhtalif patton ka sample lein aur paimaish ho to Mazeed options mein dein."))}</p>'
    out=[tile(t("Possible condition","Mumkinah tashkhees"),intro,"fd-wide"),tile(t("Model score","Model ka score"),f'<div class="fd-score">{safe(score_text)}</div>{meter}<p class="fd-note">{safe(t("Not a calibrated probability of correctness.","Durust tashkhees ki tasdeeq-shuda probability nahin."))}</p>',"fd-compact"),
         tile(t("Severity / field observation","Shiddat / khet ki paimaish"),severity)]
    if not failed and not unknown and not healthy and card.get(f"symptoms_{suffix}"):
        out.append(tile(t("Associated symptoms (reference)","Aam alamat (hawala)"),list_html(card[f"symptoms_{suffix}"])))
    weather=result.get("weather") or {}
    current=weather.get("current") or {}
    if current:
        values=[(t("Temperature","Darja hararat"),"temperature_2m","°C"),(t("Humidity","Nami"),"relative_humidity_2m","%"),(t("Wind","Hawa"),"wind_speed_10m"," km/h"),(t("Gusts","Jhonkay"),"wind_gusts_10m"," km/h"),(t("Precipitation","Barish"),"precipitation"," mm")]
        body=list_html([f"{label}: {current[key]}{unit}" for label,key,unit in values if key in current])
        rows=weather.get("hourly",[])
        if rows and rows[0].get("precipitation_probability") is not None:
            body+=f'<p>{safe(t("First forecast hour rain chance","Pehlay forecast ghantay ki barish"))}: {safe(rows[0]["precipitation_probability"])}%</p>'
        body+=f'<p class="fd-note">{safe(weather.get("current_at",""))} · Open-Meteo</p>'
    elif demo and weather.get("rain_probability") is not None:
        body=f'<p>{safe(t("Demo tomorrow rain chance","Demo kal barish"))}: {safe(weather["rain_probability"])}% · {safe(weather["rain_mm"])} mm</p><p>{safe(t("No live current or hourly data.","Live ghantawar data nahin."))}</p>'
    else:
        body=f'<p>{safe(t("Forecast unavailable or not checked.","Forecast dastiyab nahin ya check nahin hua."))}</p>'
    out.append(tile(t("Weather","Mausam"),body))
    if result.get(f"steps_{suffix}"):
        label=t("Source-reviewed next steps","Hawalay par mabni aglay qadam")
        body=list_html(result[f"steps_{suffix}"],True)
        body+=f'<p class="fd-note">{safe(t("AI may reorder approved wording; it cannot write chemical advice.","AI approved alfaaz ki tarteeb badal sakta hai; dawa ka mashwara nahin likh sakta."))}</p>'
        out.append(tile(label,body,"fd-full"))
    if result.get(f"prevention_{suffix}"):
        out.append(tile(t("Prevention","Bachao"),list_html(result[f"prevention_{suffix}"])))
    stage=result.get("growth_stage","Unknown")
    stage_ur={"Unknown":"Maloom nahin","Tillering":"Shakhain","Stem extension":"Tana barhna","Heading":"Bali","Grain filling":"Dana bharna","Seedling":"Paneeri","Vegetative":"Patte barhna","Flowering":"Phool","Fruiting":"Phal"}
    out.append(tile(t("Crop growth stage","Fasal ka marhala"),f'<div class="fd-value">{safe(t(stage,stage_ur.get(stage,stage)))}</div><p>{safe(result.get(f"stage_{suffix}",""))}</p>'))
    guidance=screen(result,weather)
    css={"suitable":"fd-green","postpone":"fd-red","later":"fd-amber","insufficient":"fd-amber"}.get(guidance["status"],"")
    body=f'<span class="fd-pill {css}">{safe(guidance[f"label_{suffix}"])}</span>'+list_html(guidance[f"reasons_{suffix}"])+f'<p>{safe(guidance[f"caution_{suffix}"])}</p>'
    out.append(tile(t("Spray guidance — weather screen","Spray ka mashwara — mausam"),body,"fd-full"))
    cost=result.get("cost",{"status":"unavailable"})
    messages={"not_indicated":t("No treatment indicated; no estimate.","Ilaaj ki zaroorat nazar nahin aati; lagat nahin."),
        "unconfirmed":t("Confirm the diagnosis before estimating treatment.","Lagat se pehle tashkhees tasdeeq karein."),
        "no_curative_spray":t("No curative chemical treatment for this virus.","Is virus ka ilaji spray nahin."),
        "demo":t("No real treatment quote in demo mode.","Demo mein asli lagat nahin."),
        "unavailable":t("No current, reviewed local quote matched to a registered label, per-acre rate and known growth stage. No price is invented.","Registered label, per-acre rate aur fasal ke marhalay se milti tasdeeq-shuda maqami qeemat dastiyab nahin. Qeemat nahin banayi gayi.")}
    body=f'<p>{safe(messages.get(cost["status"],t("Conditional material comparison only; not a treatment recommendation.","Sirf mashroot lagat; ilaaj ka mashwara nahin.")))}</p>'
    for q in cost.get("quotes",[]):
        body+=f'<p><strong>{safe(q["product"])} · {safe(q["formulation"])}</strong></p>'
        body+=f'<p>{safe(t("Quote calculation: pack price × label rate ÷ pack size (matching units, per application).","Lagat: pack qeemat × label rate ÷ pack size (milti units, aik application)."))}</p>'
        body+=list_html([f'{t("Pack quote","Pack qeemat")}: PKR {q["pack_price_pkr"]} / {q["pack_size"]} {q["pack_unit"]}',f'{t("Reviewed label rate (costing only)","Reviewed label rate (sirf lagat)")}: {q["rate"]} {q["rate_unit"]}/acre · {q["label_reference"]}',f'{t("Material","Dawa")}: PKR {q["material"]}',f'{t("Labour","Mazdoori")}: '+(f'PKR {q["labour"]}' if q["labour"] is not None else t("Not available","Dastiyab nahin")),f'{t("Total","Kul")}: '+(f'PKR {q["total"]}' if q["total"] is not None else t("Not available","Dastiyab nahin")),f'{q["locality"]} · {q["price_date"]} · {q["quote_reference"]}'])
    out.append(tile(t("Estimated cost / acre / application","Taqribi lagat / acre / application"),body,"fd-full"))
    st.html('<div class="fd-grid">'+''.join(out)+'</div>')
    st.caption(disclaimer)
    with st.expander(t("Guidance and verification sources","Rehnumai aur tasdeeq ke hawalay")):
        for source in result.get("sources",[]):
            st.markdown(f'[{source["title"]}]({source["url"]})')
        st.markdown(t("International extension references support general IPM, not local pesticide approval.","International extension aam IPM ke liye hai, maqami dawa ki ijazat nahin."))
        st.markdown("[Pakistan DPP pesticide registry](https://plantprotection.gov.pk/services/pesticide-registration/list-of-registered-pesticides-in-pakistan/) · [Punjab PPRI](https://agripunjab.gov.pk/ppri-stations) · [Open-Meteo](https://open-meteo.com/en/docs) · [Ontario spray drift guidance](https://www.ontario.ca/page/pesticide-drift-ground-applications)")
        for q in cost.get("quotes",[]):
            st.markdown(f'[{q["product"]} price source]({q["price_url"]}) · [Label]({q["label_url"]}) · [Registration]({q["registration_url"]})')
            if q.get("labour_url"): st.markdown(f'[Labour quote ({q["labour_date"]})]({q["labour_url"]})')
    summary=result.get(f'summary_text_{suffix}')
    if summary:
        with st.expander(t('Copy or save summary','Khulasa copy ya save karein')):
            st.code(str(summary),language=None,wrap_lines=True)
            st.download_button(t('Save text summary','Khulasa save karein'),str(summary),'fasal-dost-summary.txt',mime='text/plain',on_click='ignore')


def render_footer(language: str) -> None:
    st.html(f'<div class="fd-footer">{safe(tr(language,"AI-assisted guidance, not a laboratory diagnosis. Always confirm with a local agriculture officer.","AI rehnumai hai, lab tashkhees nahin. Mukami agriculture officer se tasdeeq karein."))}<br>Weather: <a href="https://open-meteo.com/">Open-Meteo</a> · CC BY 4.0</div>')
