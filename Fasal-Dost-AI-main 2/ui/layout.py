"""Compact farmer-facing controls, using actual Streamlit widgets.

Sample photographs illustrate existing offline fixtures; their reports are never
presented as fresh diagnoses. Explicit widget keys keep state through reruns.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path
import hashlib

import streamlit as st

from config import CROPS, LANGUAGES
from utils.image_utils import validate_image

ASSETS = Path(__file__).resolve().parents[1] / "assets"
DEMO_OPTIONS = {
    "wheat_yellow_rust": ("Wheat rust", "Gandum zang", "sample-wheat-rust.jpg"),
    "tomato_early_blight": ("Tomato early blight", "Tamatar early blight", "sample-tomato-blight.jpg"),
    "healthy_leaf": ("Healthy wheat leaf", "Sehatmand gandum ka patta", "sample-healthy-wheat.jpg"),
}


def tr(language: str, en: str, ur: str) -> str:
    return ur if language == "Roman Urdu" else en


def render_header() -> str:
    busy = bool(st.session_state.get("fd_analysis_pending"))
    with st.container(key="fd_header", gap="small"):
        left, right = st.columns([2.3, 1], gap="medium", vertical_alignment="center")
        with right:
            language = st.radio("Language / Zaban", LANGUAGES, horizontal=True,
                                key="fd_language", disabled=busy)
            st.caption(tr(language, "Theme: ⋮ → System / Light / Dark.",
                          "Theme: ⋮ → System / Light / Dark."))
        with left:
            st.html(f'''<header class="fd-header">
                <div class="fd-brand"><span class="fd-mark" aria-hidden="true">🌾</span>Fasal Dost AI</div>
                <h1>{tr(language, "Crop Health Analysis", "Fasal ki sehat ki jaanch")}</h1>
                <p>{tr(language, "Upload a clear leaf photo, select your crop and farm location.", "Saaf patte ki tasveer, fasal aur khet ka ilaqa chunein.")}</p>
            </header>''')
    return language


def _queue_analysis() -> None:
    """One queued request per session while the synchronous pipeline is busy."""
    if not st.session_state.get("fd_analysis_pending"):
        st.session_state["fd_analysis_pending"] = True


def _preview(preview: bytes | Path | None, language: str, *, sample=False, error=False) -> None:
    t = lambda en, ur: tr(language, en, ur)
    with st.container(key="fd_photo_preview", gap="xsmall"):
        st.html(f'<div class="fd-field-label">{t("Image preview", "Tasveer ka preview")}</div>')
        if preview is not None:
            st.image(preview if isinstance(preview, bytes) else str(preview),
                     width="stretch", alt=t("Sample leaf photograph" if sample else "Uploaded leaf photograph",
                                            "Misaali patte ki tasveer" if sample else "Upload ki hui patte ki tasveer"))
            if sample:
                st.html(f'<div class="fd-preview-status"><span class="fd-pill">{t("Offline example", "Misaali demo")}</span></div>')
            else:
                st.html(f'<div class="fd-preview-status"><span class="fd-pill fd-green">✓ {t("Photo ready for analysis", "Tasveer jaanch ke liye tayyar")}</span></div>')
        else:
            title = t("Preview unavailable", "Preview dastiyab nahin") if error else t("No photo yet", "Abhi tasveer nahin")
            detail = t("Choose a valid image.", "Durust tasveer chunein.") if error else t("Your leaf image will appear here.", "Aap ki tasveer yahan nazar aayegi.")
            st.html(f'<div class="fd-photo-empty"><span aria-hidden="true" class="fd-photo-symbol">▧</span><strong>{title}</strong><small>{detail}</small></div>')


def _farm_location(cities: Sequence[dict], language: str, busy: bool) -> dict | None:
    t = lambda en, ur: tr(language, en, ur)
    location_mode = st.segmented_control(
        t("Location method", "Ilaqa chunne ka tareeqa"), ["city", "coords"], default="city",
        required=True, format_func=lambda k: t("City", "Shehar") if k == "city" else "Coordinates",
        key="fd_location_mode", persist_state="session", width="stretch", disabled=busy,
        label_visibility="collapsed")
    city_data = None
    if location_mode == "city":
        names = [c["name"] for c in cities]
        city = st.selectbox(t("Nearest city", "Qareebi shehar"), names, key="fd_city",
                            persist_state="session", disabled=busy)
        city_data = next((c for c in cities if c["name"] == city), None)
    else:
        lat_col, lon_col = st.columns(2, gap="small")
        with lat_col:
            lat = st.number_input("Latitude", min_value=-90., max_value=90., value=30.1575,
                                  format="%.5f", step=.0001, key="fd_lat", persist_state="session",
                                  disabled=busy)
        with lon_col:
            lon = st.number_input("Longitude", min_value=-180., max_value=180., value=71.5249,
                                  format="%.5f", step=.0001, key="fd_lon", persist_state="session",
                                  disabled=busy)
        # Approximate national envelope, not a precise national boundary polygon.
        if 23 <= lat <= 38 and 60 <= lon <= 80:
            name = st.text_input(t("Farm or village name (optional)", "Khet ya gaon ka naam (optional)"),
                                 max_chars=80, key="fd_place", persist_state="session", disabled=busy).strip()
            city_data = {"name": name or f"{lat:.4f}, {lon:.4f}", "lat": lat, "lon": lon}
        else:
            st.warning(t("Enter coordinates in Pakistan's approximate geographic range.",
                         "Pakistan ke ilaqay ke coordinates dein."))
    if city_data:
        st.html(f'<div class="fd-coordinate"><span aria-hidden="true">📍</span> {city_data["lat"]:.4f}°, {city_data["lon"]:.4f}°</div>')
    return city_data


def render_controls(cities: Sequence[dict], language: str, demos: Mapping[str, dict]) -> dict:
    """Return the existing orchestrator payload, without changing any agent contract."""
    t = lambda en, ur: tr(language, en, ur)
    busy = bool(st.session_state.get("fd_analysis_pending"))
    mode = st.segmented_control(
        t("Photo mode", "Tasveer ka tareeqa"), ["live", "sample"], default="live", required=True,
        format_func=lambda k: t("Live Photo", "Apni tasveer") if k == "live" else t("Sample Image", "Misaali tasveer"),
        key="fd_photo_mode", width="content", disabled=busy, label_visibility="visible")
    demo_id = None
    sample_mode = mode == "sample"
    uploaded_bytes = fingerprint = city_data = crop = None
    error = ""
    preview = None

    # The native uploader stays mounted (hidden/disabled in sample mode).
    # Streamlit does not allow setting an uploader value programmatically;
    # keeping this one widget alive preserves the actual upload on mode changes.
    if sample_mode:
        st.html('<style>.st-key-fd_live_uploader {display:none !important;}</style>')
    with st.container(border=True, key="fd_leaf_panel", gap="small"):
        st.subheader(t("Leaf Photo", "Pattay ki tasveer"))
        left, right = st.columns([1.65, 1], gap="medium", vertical_alignment="top")
        with left:
            with st.container(key="fd_live_uploader", gap="small"):
                photo = st.file_uploader(
                    t("Upload or drag a clear photo", "Saaf tasveer upload karein"),
                    type=["jpg", "jpeg", "png", "webp"], max_upload_size=12,
                    key="fd_leaf_uploader", disabled=busy or sample_mode)
                if not sample_mode:
                    st.caption(t("One leaf in daylight, in focus · minimum 128 × 128 px.",
                                 "Din ki roshni mein aik saaf patta · kam az kam 128 × 128 px."))
                    if photo is not None:
                        raw = photo.getvalue()
                        error, preview = validate_image(raw)
                        if error:
                            st.error(t(error, "Tasveer durust nahin. JPG, PNG ya WEBP mein saaf, bari tasveer upload karein."))
                            preview = None
                        else:
                            uploaded_bytes = raw
                            fingerprint = hashlib.sha256(raw).hexdigest()
            if sample_mode:
                available = [k for k in DEMO_OPTIONS if k in demos]
                if available:
                    demo_id = st.selectbox(t("Choose a sample image", "Misaali tasveer chunein"), available,
                                           format_func=lambda k: t(*DEMO_OPTIONS[k][:2]), key="fd_mode_selector",
                                           persist_state="session", disabled=busy)
                    sample = demos[demo_id]
                    path = ASSETS / DEMO_OPTIONS[demo_id][2]
                    preview = path if path.is_file() else None
                    st.info(t("Prepared example report only. No live diagnosis, weather check or API calls.",
                              "Sirf tayyar misaali report. Live tashkhees, mausam ya API call nahin."))
                else:
                    st.error(t("Sample reports are unavailable. Choose Live Photo.", "Misaali reports dastiyab nahin. Apni tasveer chunein."))
        with right:
            _preview(preview, language, sample=sample_mode, error=bool(error))

    with st.container(key="fd_context", gap="small"):
        crop_col, loc_col = st.columns(2, gap="small", border=True)
        with crop_col:
            st.subheader(t("Select Crop", "Fasal chunein"))
            if not sample_mode:
                crop = st.radio(t("Which crop is in the photo?", "Tasveer mein kaunsi fasal hai?"), CROPS,
                                format_func=lambda c: t("Wheat", "Gandum") if c == "Wheat" else t("Tomato", "Tamatar"),
                                horizontal=True, key="fd_crop", persist_state="session", width="stretch",
                                label_visibility="collapsed", disabled=busy)
            elif demo_id:
                crop = demos[demo_id]["crop"]
                # A separate disabled radio reflects fixture metadata without mutating live choices.
                with st.container(key="fd_sample_crop_panel"):
                    st.radio(t("Sample crop", "Misaali fasal"), CROPS, index=CROPS.index(crop),
                             format_func=lambda c: t("Wheat", "Gandum") if c == "Wheat" else t("Tomato", "Tamatar"),
                             horizontal=True, key=f"fd_sample_crop_{demo_id}", width="stretch",
                             label_visibility="collapsed", disabled=True)
                st.caption(t("Crop fixed by the sample.", "Fasal misaal ke mutabiq hai."))
        with loc_col:
            st.subheader(t("Farm Location", "Khet ka ilaqa"))
            if not sample_mode:
                city_data = _farm_location(cities, language, busy)
            elif demo_id:
                city = demos[demo_id].get("city", "")
                st.markdown(f"**{city}**")
                match = next((c for c in cities if c["name"] == city), None)
                if match:
                    st.html(f'<div class="fd-coordinate"><span aria-hidden="true">📍</span> {match["lat"]:.4f}°, {match["lon"]:.4f}°</div>')
                st.caption(t("Fixed sample location; no live weather lookup.",
                             "Misaali ilaqa; live mausam check nahin hoga."))

    valid = bool(demo_id or (not sample_mode and uploaded_bytes and crop and city_data))
    if not valid and not busy:
        missing = []
        if sample_mode:
            missing.append(t("Choose an available sample.", "Dastiyab misaal chunein."))
        else:
            if not uploaded_bytes:
                missing.append(t("Upload a valid leaf photo.", "Durust patte ki tasveer upload karein."))
            if not crop:
                missing.append(t("Select a crop.", "Fasal chunein."))
            if not city_data:
                missing.append(t("Select a valid farm location.", "Durust khet ka ilaqa chunein."))
        st.caption(" ".join(missing))
    st.button(t("Analyze Crop Health", "Fasal ki sehat check karein"), type="primary", width="stretch",
              icon=":material/psychiatry:", key="fd_analyze_button", disabled=busy or not valid,
              on_click=_queue_analysis)
    stage = "Unknown"
    observation = None
    with st.expander(t("Advanced options", "Mazeed options")):
        if not sample_mode:
            stages = ["Unknown", "Tillering", "Stem extension", "Heading", "Grain filling"] if crop == "Wheat" else ["Unknown", "Seedling", "Vegetative", "Flowering", "Fruiting"]
            names = {"Unknown":"Maloom nahin","Tillering":"Shakhain","Stem extension":"Tana barhna","Heading":"Bali","Grain filling":"Dana bharna","Seedling":"Paneeri","Vegetative":"Patte barhna","Flowering":"Phool","Fruiting":"Phal"}
            stage = st.selectbox(t("Crop growth stage (optional)", "Fasal ka marhala (optional)"), stages,
                                 format_func=lambda x: t(x, names[x]), key=f"fd_stage_{crop}",
                                 persist_state="session", disabled=busy)
            if st.checkbox(t("I have a field leaf-area measurement", "Meray paas khet ke patton ki paimaish hai"),
                           key="fd_field_observation", persist_state="session", disabled=busy):
                st.caption(t("Enter mean symptomatic leaf area across sampled leaves, including unaffected leaves. This is your observation, not AI or field-wide severity.",
                             "Sample kiye patton ka ausat mutasir raqba dein, sehatmand patton samait. Yeh aap ki paimaish hai, AI ya pooray khet ki nahin."))
                count = st.number_input(t("Number of sampled leaves", "Sample patton ki tadaad"),
                                        min_value=1, max_value=10000, value=None, key="fd_leaf_count",
                                        persist_state="session", disabled=busy)
                pct = st.number_input(t("Mean symptomatic leaf area (%)", "Ausat mutasir patta (%)"),
                                      min_value=0., max_value=100., value=None, step=1., key="fd_leaf_pct",
                                      persist_state="session", disabled=busy)
                if count is not None and pct is not None:
                    observation = {"count": count, "percent": pct}
                else:
                    st.caption(t("Both measurements are required; incomplete values are not used.",
                                 "Dono paimaishain chahiye; na-mukammal values istemal nahin hotin."))
        developer = st.toggle(t("Developer mode", "Developer mode"), value=False, key="fd_developer",
                              disabled=busy)
        use_llm_polish = st.toggle(t("Prioritize reviewed actions with AI", "AI se tasdeeq-shuda qadam tarteeb dein"),
                                   value=False, key="fd_llm_polish", disabled=busy,
                                   help=t("Optional: AI can only reorder approved steps, not generate treatment.",
                                          "Optional: AI sirf approved qadam ki tarteeb badal sakta hai."))
        st.caption(t("Photo credits — cropped crop thumbnails and illustrative samples:",
                     "Tasveeron ke hawalay — crop thumbnails aur misaali photos:"))
        st.markdown(
            "[Wheat — Bärbel Miemietz, CC BY-SA 4.0](https://commons.wikimedia.org/wiki/File:2022-07-13_reifer_Weizen_03.jpg) · "
            "[Tomato — Shixart1985, CC BY 2.0](https://commons.wikimedia.org/wiki/File:Ripe_tomato_on_the_plant.jpg) · "
            "[Rust — Yue Jin / USDA ARS, public domain](https://commons.wikimedia.org/wiki/File:Stripe_rust_on_wheat.jpg) · "
            "[Blight — Dwight Sipler, CC BY 2.0](https://commons.wikimedia.org/wiki/File:Early_blight_on_tomato_leaves_(7871930010).jpg) · "
            "[Wheat seedlings — Victor M. Vicente Selvas, CC BY-SA 3.0](https://commons.wikimedia.org/wiki/File:Blat_tres_fulles.JPG)"
        )

    return {"demo_case_id": demo_id, "uploaded_bytes": uploaded_bytes, "crop": crop,
            "city": city_data["name"] if city_data else None, "city_data": city_data,
            "language": language, "use_llm_polish": use_llm_polish,
            "analyze_clicked": busy and valid, "pending": busy,
            "fingerprint": fingerprint, "growth_stage": stage, "field_observation": observation,
            "developer": developer}
