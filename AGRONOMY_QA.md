# Fasal Dost AI — Functional, agronomy and safety audit

**Date:** 20 December 2026 (Pakistan)
**Target:** Python / Streamlit, existing three-agent architecture, wheat and tomato, English and Roman Urdu.
**Repository inspected:** https://github.com/SUHAN-I/Fasal-Dost-AI
**GitHub baseline inspected:** `d51110b649c986bebaabfcb560d31dab6a2deeb3`. Its tracked tree is identical to the earlier pre-redesign tree at `a67074f`. The previously delivered redesign archive was recovered from the project Library; its native light/dark/System themes and responsive UI were applied before these changes. The full approved PRD was not present as a separately verifiable document in the repository; the approved scope described in the conversations was retained. The repository contains neither a complete verified pesticide label/registration/price catalog nor live credentials.

## Executive findings and root causes

| Priority | Issue (verified in reviewed code) | Root cause | Affected functions/files | Resolution |
|---|---|---|---|---|
| High | Crop Health Report shows Not assessed | `_vision_prompt()` requested only class and score, not field severity or photo quality. `_build_result()` intentionally supplied Not assessed; frontend displayed it. There was no reliable observation to classify severity, no percentage field to map, and no evidence of a provider-specific severity-response bug. | `agents/vision_agent.py`, `main.py`, `ui/result_card.py`, `ui/layout.py` | Separate possible condition, model score and field observation. JSON vision prompt now requests bounded class, score, photo quality and crop match. Poor/uncertain/mismatched responses stop diagnosis rather than bypass with a weaker classifier. Optional user-entered sample count and mean symptomatic leaf area; no fabricated severity categories. |
| High | Treatment could include unsupported recommendations | The text model rewrote unrestricted steps. A regex checked some numeric doses but could not stop invented brands, schedules, categorical claims or context-inappropriate actions. Legacy advice used generic timing and unsourced costs. | `agents/treatment_agent.py`, `data/treatment_cards.json`, `main.py` | Reviewed bilingual general IPM actions and source links for each supported condition. Optional Groq/OpenRouter text model returns only a permutation of approved indices. Invalid outputs fall back to exact local wording. No chemical product is selected; separate local extension confirmation, stage and label verification required. |
| High | Spray advice incomplete or misleading | Previous weather request considered tomorrow's daily rain alone. No current humidity, temperature, wind, gusts, hourly rain or daylight. Generic advice sometimes overwrote card-specific logic; uncertain/healthy paths returned before rendering advice. Weather unavailable could be confused with benign weather. | `agents/weather_agent.py`, `agents/treatment_agent.py`, `main.py`, `ui/result_card.py` | Real current plus hourly forecasts, strict validation, deterministic screen with explicit reasons, guarded diagnosis/virus/healthy branches, no green from missing, stale or demo-only data. Report always has spray status. |
| High | Estimated treatment cost missing | Prior cards held unsourced team ranges. The UI deliberately withheld them when `cost_source` was missing. No verified product/rate/quote, unit conversion or labour calculation existed. | `data/treatment_cards.json`, `data/demo_cases.json`, `agents/cost_calculator.py`, `data/treatment_costs.json`, `ui/result_card.py` | Removed unsourced ranges; reviewed, dated catalog and transparent decimal arithmetic. Empty catalog is deliberate: price unavailable until all evidence can be matched. No fake current market pricing. |
| Medium | Technical panel distracting, possible exposure | Technical expander was visible by default and showed failover logs; farmer did not need them. | `ui/layout.py`, `ui/agent_panel.py`, `main.py` | Developer mode off by default. When enabled, collapsed diagnostics show stage, provider/model, session call counts, initial stage durations, available-weather state, quality and fallback/error flags using controlled status fields. No keys, uploaded bytes, raw payloads, raw response text or full exceptions displayed. |
| Medium | Label misclassification | `normalize_label()` accepted any string containing healthy, including unhealthy; vision response accepted normalized aliases, clamped arbitrary scores. | `config.py`, `agents/vision_agent.py` | Exact healthy matching; crop allowlist, bounded finite model score; invalid response rejected; classifier score bounds checked. |
| Medium | Stale result risk | New optional field data must be bound to current analysis. | `main.py`, `ui/layout.py` | Include stage/field observation in signature, invalidate previous result when inputs change; refresh price eligibility on rerun; weather screen rechecks freshness. Language and theme changes preserve report without repeating vision calls. |

**What is not established:** No actual farmer photo, authenticated provider response or deployment logs were supplied. It is not possible to diagnose the quality of a particular photo, guarantee live Groq schema acceptance, or prove disease/severity accuracy from mocked classifiers. The previously displayed Not Assessed was a design/data limitation, not evidence of a missing provider return value. Roboflow fallback does not report quality/crop match; the UI explicitly says Not reported. The 60-point project gate is not calibrated accuracy.

## Disease-by-disease guidance review

This is a desk review of general integrated pest management (IPM) from extension sources, not approval of agricultural chemicals. Local field conditions, varieties, crop stage, diagnostics and thresholds matter. All possible conditions are tentative photo classifications. The approved class set remains unchanged, including healthy wheat/tomato and unknown; the app does not cover every disease globally.

| Condition | Reviewed next steps and prevention | Important limitations |
|---|---|---|
| Wheat rust | Scout multiple field areas and report pustules promptly; assess upper leaves and resistant varieties with local extension. [CIMMYT Pakistan Wheat Productivity Enhancement Program](https://www.cimmyt.org/projects/wheat-productivity-enhancement-program-wpep/) | Rust type, growth stage, upper-leaf risk and local registered label must be established. No chemical selected. |
| Wheat Septoria | Confirm leaf blotches; assess flag/upper leaves; discuss non-cereal rotation and management of infected residue. [UC IPM](https://ipm.ucanr.edu/agriculture/small-grains/septoria-tritici-blotch-of-wheat/) | Distinguish similar foliar diseases and assess stage; no general chemical schedule. |
| Wheat powdery mildew | Confirm powdery coating, scout upper leaves, avoid excessive nitrogen, use locally appropriate density/resistant varieties. [UC IPM](https://ipm.ucanr.edu/agriculture/small-grains/powdery-mildew/) | Avoid recommending destruction of standing crop simply from photo. Assess growth stage and yield risk. |
| Barley yellow dwarf virus | Confirm suspected virus vs nutrient stress, scout aphids, discuss locally justified vector control, volunteer cereals, tolerant varieties and local sowing dates. [UC IPM](https://ipm.ucanr.edu/agriculture/small-grains/barley-yellow-dwarf/) | Fungicide does not cure viral infection. Vector management is separate; no curative spray or illustrative cost is shown. |
| Tomato early blight | Confirm symptoms, inspect plants/fruit, avoid excessive defoliation, sanitize tools, mulch, support plants, base watering. [University of Minnesota Extension](https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/early-blight-in-tomato-and-potato) | Distinguish other blights and nutrient issues; seek local assessment if disease progresses. |
| Tomato bacterial spot | Confirm bacterial diagnosis, avoid wet plant handling and splashing, use clean seed/transplants and rotation. [University of Minnesota Extension](https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-and-insect-management/bacterial-spot-of-tomato-and-pepper) | Do not assume a fungicide cures bacterial disease; no copper/antibiotic selection without applicable local label and local confirmation. |
| Tomato leaf mold | Inspect undersides, especially tunnels/protected culture; improve ventilation, reduce prolonged humidity, clean tools and remove debris. [University of Minnesota Extension](https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/tomato-leaf-mold) | Protected-crop microclimate may differ significantly from gridded weather; nearby forecast does not measure humidity at leaf surface. |
| Healthy / unknown | Monitor, use sound cultural care. Unknown/low-quality/failed results request clearer photo and professional assessment. | No spray indicated based solely on healthy photo; unknown never gets a specific treatment. |

### Pakistan-specific product verification

- [Department of Plant Protection — registered pesticides](https://plantprotection.gov.pk/services/pesticide-registration/list-of-registered-pesticides-in-pakistan/): authoritative registry starting point. Confirm current registration, exact formulation and applicable label.
- [Punjab Pest Warning/PPRI guidance](https://agripunjab.gov.pk/ppri-stations): useful local extension references; local recommendations must still match the exact label and current registration. A rate per litre cannot be inferred to be per acre without an applicable calibrated spray volume.
- [Example manufacturer product page](https://www.syngenta.com.pk/product/crop-protection/tilt-250-ec-01): illustrates the need to match a specific formulation, crop use, label and dated quote. A product page alone does not establish a verified current retail price, its applicability to a particular image, or the user's stage.
- International sources support general IPM practices, not Pakistan-specific pesticide approval. No exact product, chemical application rate, timing schedule or treatment decision was verified sufficiently for end-user prescribing. Confirm with the relevant provincial agriculture extension officer and an exact product label before chemical use.

## Weather screen design

Open-Meteo [API documentation](https://open-meteo.com/en/docs) describes current/hourly data, units and timestamps. Request uses farm latitude/longitude and Asia/Karachi time, two forecast days; current measurements and up to 24 upcoming hourly rows are stored. Daily tomorrow precipitation is optional context only, not the core decision. Forecast cache: 30 minutes. Current time must be within 90 minutes at fetch, and cached forecast must be at most 30 minutes old when screened. An absent key, invalid unit, invalid numeric range or nonconsecutive next-three-hour response fails closed. Null values are not zero.

| Status | Decision |
|---|---|
| Weather appears suitable — checks required | Current and next three consecutive hourly periods pass the conservative screen, with complete fresh data. No pesticide approval. |
| Postpone spraying | One or more hazards in present/next-three-hour screen and no later contiguous three-hour block in the available forecast passes. Show reasons. |
| Conditions may improve later — recheck | Present/near-term hazards, but some later consecutive three-hour block passes the weather screen; no start time or application instruction is returned. |
| Insufficient information | Missing/partial/stale forecast, or demo fixture only. Reanalyze for live data. |
| No spray indicated / Diagnosis unconfirmed / No curative spray | Healthy / uncertain-invalid-failed / suspected BYDV. No favourable weather-based endorsement. |

The conservative **project screening rules** flag calm wind below 3.2 km/h, sustained wind at or above 9.6 km/h, gusts at or above 16 km/h, temperature at or above 30°C or hot/dry combination (>25°C and <40% RH), measurable precipitation or hourly rain probability at or above 30%, and darkness. These are project risk-screen choices informed by general drift guidance—not universal validated pesticide limits. The three-hour horizon and 30% probability cutoff are deliberately conservative product-independent project rules, not labels or product-specific rainfast intervals. A product may require different thresholds or a much longer rain-free interval; no registered pesticide is selected and no safe application authorization is issued.

Drift references: [Ontario agricultural spray drift guidance](https://www.ontario.ca/page/pesticide-drift-ground-applications), [Health Canada spray drift mitigation](https://www.canada.ca/en/health-canada/services/consumer-product-safety/pesticides-pest-management/growers-commercial-users/drift-mitigation/management-pesticide-spray-drift.html), [SDSU Extension](https://extension.sdstate.edu/how-stop-drift), [Montana State Extension](https://www.montana.edu/extension/pesticides/reference/drift.html). Onsite wind/direction, nearby sensitive sites, inversion, leaf wetness, actual rainfall, exact rainfast interval, product-specific temperature/wind limits, PPE, pre-harvest and restricted-entry intervals are required checks; forecast cannot verify these. Surface weather is not necessarily canopy weather. A local agriculture expert should review and tune the screening policy before real-world release.

## Cost calculation and evidence administration

`data/treatment_costs.json` contains an empty `records` list. This is deliberate. No verified registration + full label + applicable stage-specific acres-based rate + dated regional price quote was available as a joined record. Do not enter an AI estimate or assume a listing is current. The calculator does not contact merchants or register a product; the human-reviewed catalog is a trust boundary.

For an independently verified record matching crop, disease, specific stage, and locality:
- Convert pack size and label rate to compatible base units (L/ml or kg/g); mixed mass/volume and per-litre quantities are rejected.
- Material PKR per acre per application = verified pack price × required quantity per acre / pack quantity, rounded to 2 decimals. Pro-rata consumed material; not necessarily retail cash outlay for whole packs or total seasonal cost.
- Optional application/labour PKR per acre requires its own dated source.
- Total = material + labour only when labour is verified; otherwise total is unavailable, not zero. Excludes equipment costs, transport, taxes, repeated treatments, or other charges unless explicitly included in the quote.
- Quotes must be dated within the last 90 days and human review within 365 days (project policy, not official market standard); reject future dates. Quotes scoped to the selected locality or explicitly nationwide; unknown stages do not match. Quotes are conditional budgeting comparisons, never pesticide selection or application advice.

### Catalog record schema (types and required evidence; no sample real price)

| Key | Value |
|---|---|
| crop / disease_key | Exact supported crop and internal class |
| growth_stages | List of applicable stage strings from UI; established from local evidence |
| approved | Boolean true only after qualified review |
| product / formulation / registration_id | Exact, evidenced values |
| registration_url / label_url / label_reference | HTTPS reference to registration and full label; label section |
| reviewer / review_date | Accountable human reviewer and ISO YYYY-MM-DD date |
| locality | Matching city/selected locality or explicitly Pakistan-wide quote |
| pack_size / pack_unit / pack_price_pkr | Positive decimal value, ml/L/g/kg, current PKR selling price |
| rate / rate_unit / rate_basis | Positive documented label amount, corresponding unit, literal per_acre_per_application |
| price_url / quote_reference / price_date | Verifiable HTTPS price source and quote reference, ISO date |
| labour_pkr_per_acre / labour_url / labour_date | Optional nonnegative amount and independently dated source; omit or null if unknown |

The schema enforces data validity and metadata presence, not semantic truth of a URL or reviewer's approval; only trusted maintainers may edit the file after documenting the actual evidence. Local expert reviews uncertain field diagnosis before using any label-specific rate. No operational quote is seeded. Test-only synthetic records are in the test suite and are never exposed in the app.

## Test evidence and limitations

- Python 3.12, Streamlit 1.68.0, repository-pinned requirements installed. `python -m compileall -q agents ui main.py config.py tests` passed.
- `python -m unittest discover -s tests -v`: 22 tests passed. Regression tests cover all 9 supported classes and source cards, upload formats/invalid/tiny/oversize files, Groq-first and fallback mocked HTTP, invalid schema, cross-crop and poor photo gates, healthy/failed/weather-skipped modes, bilingual three demos with 0 network calls, coordinates, stale analysis, weather null/missing/unit/order/time, heat/calm/wind/gust/rain/daylight screening, later/postpone/suitable/insufficient, viral safety, constrained AI ordering/cache and injection rejection, exact synthetic cost arithmetic/unit conversions/date/source/stage/locality gates, empty catalog, incomplete labour, field observation and developer mode.
- Real Open-Meteo API probe, Multan (30.1575, 71.5249): successfully obtained six current fields and 24 future hourly rows; deterministic screen returned postpone in the observed conditions. This establishes transport and response parsing for that request, not Pakistan-wide field accuracy or accuracy of any future forecast.
- Real Chromium browser automated checks: native theme selection and persisted reload/System preference, upload preview, crop and coordinates interactions, demo language rerun, save summary, 1366×768 / 768×1024 / 390×844 / 360×800 responsive checks. See browser test and final run log.
- Test providers were mocked; no real Groq, Roboflow, OpenRouter credentials were supplied. Production model response schema, image diagnosis accuracy, all fallback provider availability/quotas, and real wheat/tomato cases including poor quality photos need testing with your private deployment keys.
- No independent Pakistani plant pathologist has signed off on the case-specific chemical or weather guidance. Before production: validate a diverse labeled field photo set (healthy, diseases, multiple/coexisting disease, non-leaf/non-supported crops), measure crop-specific confusion matrix and false healthy rates, and compare scores and quality flags against actual observations. Collect field leaf-area samples and stage. Review Roman Urdu text with farmers and local extension. Validate a real, authorized DPP registration and full label with a dated quote and acreage units before adding a catalog record. Test actual Android and iOS Safari devices; Chromium emulation is not physical-device testing. Verify streamlit cloud deployment using real secrets.

## File inventory

This bundle includes all complete source files, not just snippets. Relative to the previous redesign, key functional changes: `agents/vision_agent.py`, `agents/weather_agent.py`, `agents/treatment_agent.py`, new `agents/cost_calculator.py`, `config.py`, `data/treatment_cards.json`, `data/demo_cases.json`, new `data/treatment_costs.json`, `main.py`, `ui/layout.py`, `ui/result_card.py`, `ui/agent_panel.py`, `README.md`, `tests/test_app.py`, `tests/browser_smoke.py`, new `tests/test_agronomy.py` and this report. The prior redesigned `.streamlit/config.toml`, `ui/styles.py`, `utils/image_utils.py`, `requirements.txt`, `.gitignore` and historical `QA_REPORT.md` are retained and included in the cumulative patch because the current GitHub tree did not contain them.

## Run, test, commit and deploy

From extracted project root or repository checkout:
```bash
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell instead: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m streamlit run main.py
```
Demo works without secrets. For live diagnosis, follow README to create ignored `.streamlit/secrets.toml` or set Streamlit Cloud secrets; never commit keys.

Apply cumulative patch to the **unmodified inspected GitHub baseline**, not on top of a separately applied redesign. If your team's repo has moved, review conflicts rather than overwrite their work:
```bash
git clone https://github.com/SUHAN-I/Fasal-Dost-AI.git
cd Fasal-Dost-AI
git switch -c fix/agronomy-safety-and-diagnostics
git rev-parse HEAD
git apply --check ../Fasal_Dost_AI_Functional_Fixes.patch
git apply ../Fasal_Dost_AI_Functional_Fixes.patch
python -m unittest discover -s tests -v
git diff --stat
git status
git add .
git commit -m "Fix agronomy safety, severity, weather screening and cost validation"
git push -u origin fix/agronomy-safety-and-diagnostics
```
Open a pull request against the main branch, review with the five-member team, and run the pre-release checks before merging. No remote push was attempted through unauthenticated GitHub. The working branch/commit is local to the task environment.
