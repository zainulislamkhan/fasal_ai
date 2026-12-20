# Fasal Dost AI 🌾

A mobile-first agricultural advisory assistant for Pakistani wheat and tomato farmers. Upload a leaf photo, choose the crop and farm coordinates, and get a possible diagnosis, a current and hourly weather screen, and practical English or Roman Urdu guidance.

## Run locally

Use Python 3.11 or 3.12. From the repository root:

```bash
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell (instead of the command above): .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run main.py
```

Open the URL printed by Streamlit (normally `http://localhost:8501`). Sample Image mode needs no API keys. Use the top-right **⋮ menu → System / Light / Dark**. This is Streamlit's actual theme selector: native widgets and the responsive report use the same theme, and the browser remembers the selection across reloads. No fake theme toggle or JavaScript theme hack.

### Local and Streamlit Cloud secrets

Create `.streamlit/secrets.toml` locally (ignored by Git), or enter the values in Streamlit Community Cloud's **Settings → Secrets**. Only enable providers you have credentials for. The example values below are empty on purpose.

```toml
GROQ_API_KEY = ""
ROBOFLOW_API_KEY = ""
OPENROUTER_API_KEY = ""
# Optional: override the default Groq vision model with a verified image-capable model.
GROQ_VISION_MODEL = "qwen/qwen3.8-27b"
```

Never paste real keys into Git, logs, issues, screenshots, or source code. Leaf images submitted for live analysis are sent to configured vision providers; the chosen coordinates are sent to Open-Meteo for weather. Sample Image mode shows local, attributed illustrative photographs and pre-existing offline result fixtures. No image or API request is sent for sample reports. These photographs are not evidence supporting a real diagnosis, severity, weather or cost. See [photo attribution](assets/ATTRIBUTION.md).

## User workflow

1. Choose **Live Photo** or **Sample Image** using the segmented control. In Sample Image mode select one of the three offline examples (wheat rust, tomato early blight, healthy wheat leaf); sample crop and location are fixed. Returning to Live Photo within the same session restores its upload and previous selections.
2. In the **Leaf Photo** card, upload a clear still JPG/PNG/WEBP (12 MB, at least 128 px per side, at most 25 megapixels), choose Wheat or Tomato and select a predefined city or enter farm/village coordinates. The approximate coordinate range is validated; boundaries are not geocoded.
3. Select English or Roman Urdu and optionally enter the growth stage and your own measured mean symptomatic leaf area under Advanced options; optionally enable AI prioritization of reviewed actions.
4. Click **Analyze Crop Health**. The button and input controls are locked during processing, with an animated spinner and existing agent stages. The Vision, Weather and Treatment agents show real processing, completion, skipped and fallback states. The report identifies the analyzed crop and location and is invalidated when inputs change.
5. Review the likely condition, model-reported score, available weather, steps, prevention, spray guidance and cost only if documented. Download a plain-text summary. Enable Developer mode inside Advanced options to reveal the collapsed technical diagnostics panel.

## Architecture

`main.py` orchestrates Python + Streamlit. `ui/` handles layout, visual design, report and progress. `agents/` implements the three original agents. `utils/` handles defensive image and JSON processing. `config.py` retains supported label mappings, model selection, timeouts and safety thresholds. `data/` contains city shortcuts, bilingual conservative guidance and clearly illustrative offline demo fixtures.

### Sequential failover

| Agent | Order |
|---|---|
| Vision | Groq `qwen/qwen3.8-27b` first → configured crop-specific Roboflow models → configured OpenRouter vision models. One provider/model at a time. |
| Weather | Open-Meteo (5-second timeout, cached 30 minutes) → unavailable status and conservative advice. |
| Treatment | Local bilingual guidance cards → optional Groq ordering of approved action indices → configured OpenRouter text fallbacks → original reviewed local cards. |

Existing model IDs and timeouts remain in `config.py`; provider availability is not guaranteed and should be tested with actual keys. The native Streamlit theme config is in `.streamlit/config.toml`. `ui/styles.py` uses scoped CSS, native theme foreground inheritance and labelled status colors.

### Trust and limitations

- The app covers the repository's existing five wheat classes (rust, Septoria, barley yellow dwarf, powdery mildew, healthy) and four tomato classes (early blight, bacterial spot, leaf mold, healthy), plus unknown. This is not a comprehensive global disease classifier.
- A model-reported score is **not** calibrated diagnostic accuracy. Below 60, unknown, or failed vision results receive no treatment or spray recommendation. A healthy assessment skips weather and text LLM calls; the local monitoring advice remains available.
- A photo/model score cannot establish field severity. The report explains why severity is not measured; optional user-reported sample mean symptomatic leaf area is shown separately, never as AI-measured disease severity.
- The weather agent retrieves current temperature, humidity, wind/gusts, precipitation/daylight, hourly rain probability and precipitation. A conservative three-hour screen is not a product label, recommendation, or rainfast window. Missing/stale or demo forecasts never produce a favourable live status.
- Source-reviewed bilingual IPM cards in `data/treatment_cards.json` are the sole wording source. AI outputs only a validated permutation of existing steps. Local agricultural extension must confirm the actual diagnosis, stage, and any chemical need.
- The empty, deliberately unseeded `data/treatment_costs.json` catalog requires a human-reviewed full local registration and label, per-acre rate, stage, dated matching regional quote and sources. Material cost = pack price × rate / package quantity after unit normalization; total is withheld if labour is unknown. See `AGRONOMY_QA.md` for record schema and review controls. No numeric price is fabricated.
- The native theme preference persists in browser settings. Refresh may clear the current analysis and input session; no account or farmer history is implemented.

## Quality assurance

```bash
python -m compileall -q .
python -m unittest discover -s tests -v
```

Optional real-browser checks (development-only dependency):

```bash
python -m pip install playwright
python -m playwright install chromium
# Terminal 1:
python -m streamlit run main.py --server.port 8502
# Terminal 2:
python tests/browser_smoke.py
```

Provide `FD_CHROMIUM` if a specific existing Chromium executable is needed. Browser test screenshots go to the ignored `artifacts/` directory. See `QA_REPORT.md` for the historical UI audit, `AGRONOMY_QA.md` for the preserved functional/safety audit, and `COMPACT_UI_QA.md` for the latest input-redesign verification and GitHub-only update procedure. For the delayed simulated response test, start `streamlit run tests/mock_browser_app.py --server.port 8508`, then run `python tests/browser_loading.py` in another terminal. Never deploy the test fixture entry point; the actual app entry point is `main.py`.

## Deploy to Streamlit Community Cloud

1. Review the changes on a feature branch and open a pull request to `main`.
2. On <https://share.streamlit.io>, choose the GitHub repository, branch and **Main file path: `main.py`**.
3. Add the real secrets in Advanced settings/Secrets; deploy. Restart the app if a theme configuration edit does not take effect automatically.
4. Validate both themes, all demos, and live provider calls with test credentials before merging or deploying to a real farmer audience.

Weather data: [Open-Meteo](https://open-meteo.com/) (CC BY 4.0). AI-assisted guidance is not a laboratory diagnosis. Always follow the product label and confirm with a local agriculture officer.
