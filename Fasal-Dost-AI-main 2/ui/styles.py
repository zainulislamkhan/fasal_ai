"""Native Streamlit theme + scoped presentation styles.

The app's real theme selector is in the Streamlit ⋮ menu (System/Light/Dark).
Both palettes live in .streamlit/config.toml. Custom HTML inherits native text
color and uses transparent/color-mixed surfaces, so no rerun or JS is needed.
"""
import base64
from pathlib import Path
import streamlit as st


ASSETS = Path(__file__).resolve().parents[1] / "assets"


def inject_styles() -> None:
    # Local licensed crop imagery; no runtime third-party image requests.
    crop_images = []
    for index, name in enumerate(("wheat.jpg", "tomato.jpg"), 1):
        asset = ASSETS / name
        if asset.is_file():
            data = base64.b64encode(asset.read_bytes()).decode("ascii")
            crop_images.append(
                f'.st-key-fd_crop [role="radiogroup"] label:has(input[value="{index-1}"])::before, '
                f'.st-key-fd_sample_crop_panel [role="radiogroup"] label:has(input[value="{index-1}"])::before '
                f'{{background-image:url("data:image/jpeg;base64,{data}");}}'
            )
    st.html("<style>" + "".join(crop_images) + "</style>")
    st.html("""
    <style>
    :root {
      --fd-radius: .95rem; --fd-gap: .75rem; --fd-focus: #CA9A08;
      --fd-border: color-mix(in srgb,currentColor 21%,transparent);
      --fd-surface: color-mix(in srgb,currentColor 3%,transparent);
      --fd-selection: color-mix(in srgb,#22C55E 13%,transparent);
      --fd-action: #166534; --fd-action-hover: #14532D; --fd-highlight: #22C55E;
    }
    [data-testid="stMainBlockContainer"] { max-width: 1060px; padding-top: 3.85rem; padding-bottom: 1.5rem; }
    .fd-header h1 { font-size:clamp(1.75rem,3.25vw,2.35rem); line-height:1.12; letter-spacing:-.045em; margin:.3rem 0; padding:0; color:inherit; }
    .fd-header p { margin:0; font-size:.94rem; line-height:1.5; }
    .fd-brand { display:flex; align-items:center; gap:.55rem; font-size:1rem; font-weight:750; letter-spacing:-.02em; }
    .fd-mark { display:grid; place-items:center; width:2rem; height:2rem; border-radius:.6rem; background:var(--fd-action); color:white; flex:none; }
    .st-key-fd_header { padding:.1rem 0 .3rem; }
    .st-key-fd_header [data-testid="stCaptionContainer"] { margin-top:-.2rem; }
    .st-key-fd_leaf_panel { border-radius:var(--fd-radius); background:var(--fd-surface); }
    .st-key-fd_leaf_panel h3, .st-key-fd_context h3 { font-size:1.2rem; letter-spacing:-.025em; padding:0; margin:0; }
    .fd-field-label { font-weight:650; font-size:.85rem; }
    .fd-photo-empty { min-height:142px; display:grid; justify-items:center; align-content:center; gap:.35rem; padding:1rem; border:1px dashed var(--fd-border); border-radius:.75rem; background:var(--fd-surface); text-align:center; }
    .fd-photo-empty small { opacity:.85; }
    .fd-photo-symbol { font-size:2rem; line-height:1; opacity:.7; }
    .st-key-fd_photo_preview [data-testid="stImage"] { width:100%; }
    .st-key-fd_photo_preview [data-testid="stImage"] img { width:100%; height:clamp(145px,16vw,172px); max-width:100%; object-fit:contain; background:var(--fd-surface); border-radius:.7rem; }
    .fd-preview-status { display:flex; justify-content:center; }
    .st-key-fd_context [data-testid="stHorizontalBlock"] { align-items:stretch; }
    .fd-coordinate { font-size:.86rem; font-variant-numeric:tabular-nums; border:1px solid var(--fd-border); border-radius:.65rem; padding:.5rem .65rem; background:var(--fd-surface); overflow-wrap:anywhere; }
    /* Accessible native radio labels are the entire clickable crop cards.
       The known two-option order pairs each option with its decorative photo. */
    .st-key-fd_crop [role="radiogroup"], .st-key-fd_sample_crop_panel [role="radiogroup"] {display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.65rem;width:100%;}
    .st-key-fd_crop [role="radiogroup"] label, .st-key-fd_sample_crop_panel [role="radiogroup"] label {display:grid; grid-template-columns:auto 1fr; align-items:center; justify-items:start; min-width:0; gap:.5rem .35rem; padding:.5rem; border:1px solid var(--fd-border); border-radius:.8rem; margin:0; background:var(--fd-surface); min-height:44px; }
    .st-key-fd_crop [role="radiogroup"] label::before, .st-key-fd_sample_crop_panel [role="radiogroup"] label::before {content:""; grid-column:1/-1; width:100%; height:clamp(76px,10vw,118px); background-color:var(--fd-surface); background-size:cover; background-position:center; border-radius:.5rem; }
    .st-key-fd_crop [role="radiogroup"] label:has(input:checked), .st-key-fd_sample_crop_panel [role="radiogroup"] label:has(input:checked) {border-color:var(--fd-highlight); box-shadow:0 0 0 1px var(--fd-highlight); background:var(--fd-selection);}
    .st-key-fd_crop [role="radiogroup"] label:focus-within {outline:2px solid var(--fd-focus);outline-offset:2px;}
    .st-key-fd_photo_mode button, .st-key-fd_location_mode button { min-height:44px; }
    .fd-grid { display:grid; grid-template-columns:repeat(12,minmax(0,1fr)); gap:var(--fd-gap); align-items:stretch; }
    .fd-card { grid-column:span 6; min-width:0; padding:1.1rem 1.2rem; border:1px solid color-mix(in srgb,currentColor 22%,transparent); border-radius:var(--fd-radius); background:color-mix(in srgb,currentColor 3%,transparent); color:inherit; overflow-wrap:anywhere; }
    .fd-wide { grid-column:span 8; } .fd-compact { grid-column:span 4; } .fd-full { grid-column:1/-1; }
    .fd-card h3 { color:inherit; font-size:1rem; margin:0 0 .65rem; padding:0; font-weight:700; }
    .fd-title { font-size:clamp(1.5rem,3vw,2.1rem); line-height:1.16; font-weight:800; letter-spacing:-.04em; margin:.5rem 0; }
    .fd-kicker { font-size:.76rem; font-weight:650; text-transform:uppercase; letter-spacing:.07em; margin-bottom:.45rem; }
    .fd-meta { font-size:.86rem; line-height:1.5; } .fd-note { font-size:.79rem; line-height:1.5; margin:.6rem 0 0; }
    .fd-pill { display:inline-flex; align-items:center; padding:.3rem .65rem; border-radius:99px; border:1px solid currentColor; font-size:.76rem; font-weight:700; }
    .fd-green { background:#166534; color:#fff; border-color:#166534; } .fd-amber { background:#FACC15; color:#302402; border-color:#A16207; } .fd-red { background:#991B1B; color:#fff; border-color:#991B1B; }
    .fd-score { font-weight:800; font-size:1.65rem; font-variant-numeric:tabular-nums; }
    .fd-meter { height:.65rem; border-radius:99px; overflow:hidden; background:color-mix(in srgb,currentColor 15%,transparent); margin:.5rem 0; }
    .fd-meter span { display:block; height:100%; background:#22C55E; border-radius:99px; }
    .fd-values { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:.75rem; margin:.5rem 0; }
    .fd-value {font-size:1.6rem; font-weight:750; line-height:1.1; font-variant-numeric:tabular-nums;}
    .fd-card ol,.fd-card ul { padding-left:1.3rem; margin:.5rem 0 0; } .fd-card li { margin:.5rem 0; line-height:1.5; color:inherit; }
    .fd-card p { color:inherit; line-height:1.55; margin:.45rem 0; }
    .fd-agent-grid { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:.65rem; margin:.25rem 0; }
    .fd-agent { min-width:0; border:1px solid color-mix(in srgb,currentColor 20%,transparent); border-radius:.85rem; padding:.75rem; overflow-wrap:anywhere; }
    .fd-agent strong {display:block;font-size:.91rem;margin-bottom:.45rem;}
    .fd-footer { font-size:.78rem; margin:1rem 0; text-align:center; line-height:1.55; }
    [data-testid="stFileUploaderDropzone"] { min-height:6.2rem; border:1px dashed color-mix(in srgb,currentColor 32%,transparent); border-radius:.8rem; }
    [data-testid="stButton"] button, [data-testid="stDownloadButton"] button { min-height:44px; }
    [data-testid="stBaseButton-primary"]:not(:disabled) {background:var(--fd-action);color:#FFFFFF;border-color:var(--fd-highlight);font-weight:700;}
    [data-testid="stBaseButton-primary"]:not(:disabled):hover {background:var(--fd-action-hover);color:#FFFFFF;}
    [data-testid="stBaseButton-primary"]:not(:disabled) p {color:inherit;}
    [data-testid="stMetric"] {min-width:0;}

    button:focus-visible, input:focus-visible, [role="combobox"]:focus-visible {outline:3px solid var(--fd-focus); outline-offset:2px;}
    .st-key-fd_analyze_button button { min-height:50px; font-size:1rem; }
    @media(max-width:800px) {
      .fd-wide,.fd-compact {grid-column:span 6;}
      .st-key-fd_leaf_panel [data-testid="stHorizontalBlock"],
      .st-key-fd_context [data-testid="stHorizontalBlock"] {flex-direction:column;}
      .st-key-fd_leaf_panel [data-testid="stHorizontalBlock"] > [data-testid="stColumn"],
      .st-key-fd_context [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {width:100% !important;flex:1 1 100% !important;}
      .st-key-fd_photo_preview [data-testid="stImage"] img {height:180px;}
    }
    @media(max-width:640px) {
      [data-testid="stMainBlockContainer"] {padding:3.75rem .85rem 1.5rem;}
      .st-key-fd_header [data-testid="stHorizontalBlock"] {flex-direction:column;}
      .st-key-fd_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {width:100% !important;flex:1 1 100% !important;}
      .fd-header h1 {font-size:1.72rem;}
      .fd-grid {grid-template-columns:1fr;} .fd-card {grid-column:1/-1;padding:1rem;}
      .fd-agent-grid {grid-template-columns:1fr;} .fd-agent {display:flex;align-items:center;justify-content:space-between;gap:.5rem;}
      .fd-agent strong {margin:0;}
    }
    @media(prefers-reduced-motion:reduce) { .fd-card,.fd-header {animation:none;transition:none;} }
    </style>
    """)
