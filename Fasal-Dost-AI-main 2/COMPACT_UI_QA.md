# Fasal Dost AI — Compact Crop Health Analysis input redesign

**Revision date:** 20 December 2026 (Pakistan time).

## Provenance and scope

- Repository: https://github.com/SUHAN-I/Fasal-Dost-AI
- Inspected GitHub default HEAD: `d51110b649c986bebaabfcb560d31dab6a2deeb3`.
- Starting local functional-fixes commit: `fdcae5eb02aa09fa888a9405569cacfac29de69a`, matching the previously delivered Fasal Dost AI functional fixes. The remote did not yet include this revision.
- Design reference: the user's `Code_Generated_Image.webp` from the previous project conversation. The visible screenshot shows a leaf upload and preview side by side and a compact crop/location row. This iteration separates the latter into equal-width cards and adds a real segmented selector, actual crop photography, a compact header and a full-width action.
- The standalone approved PRD was not present as a separately verifiable file; implementation follows the established scope and current instructions. No backend rewrite or new production dependency.
- Existing `AGRONOMY_QA.md` and `QA_REPORT.md` describe the prior functional and safety work. Those files and the diagnosis, weather, treatment, cost, schema, image-validation, pricing and configuration modules are preserved.

## Design and interaction changes

| Component | Implementation |
|---|---|
| Header | Compact brand, Crop Health Analysis heading, simple photo instructions; English / Roman Urdu control. Native Streamlit System/Light/Dark menu remains at top right; precise short instruction. |
| Mode | Required native segmented control with Live Photo and Sample Image. A sample selector exposes all three existing offline reports. |
| Leaf | Single bordered container, 62.3%/37.7% columns (excluding gap), real uploader, format/size labels, minimum dimension instructions, file validation, aspect-preserving preview and valid/error/empty states. |
| Sample | Three attributed local images. Fixed crop/city come from the fixture. Image and report are illustrative; zero live inference, weather or treatment-provider calls. No real sample diagnosis is implied. |
| Crop | Whole native radio labels are selectable cards with separately licensed crop photos, native checked indicator and subtle green selection accent. Keyboard and touch interaction supported by actual native widget. |
| Farm | Native City/Coordinates segments, nearest-city dropdown or coordinate fields, optional farm/village name, coordinate display and existing approximate-Pakistan-envelope validation. No precise national boundary claim. |
| Action | Analyze Crop Health, seedling icon, full-width green CTA, disabled with explained missing requirements. While queued/running the inputs and CTA are disabled, real spinner and agent progress render, flag resets in finally. Completed and error states allow a new intentional request. |
| Advanced | Growth stage, user-reported sample leaf-area measurement, optionally reviewed-step AI prioritization, image credits and the developer-mode toggle stay inside a collapsed accordion. Technical diagnostics are hidden unless enabled and appear in their original collapsed panel. |
| Response | Existing diagnosis report and dashboard unchanged. Native Streamlit widgets and scoped styles use existing theme config, no fake theme JS and no additional runtime packages. |
| State | Same-session live upload kept mounted (hidden + disabled on Sample Image mode); native widget persistence restores crop/location/field values. Changing inputs hides stale analysis. Browser refresh can reset the upload/session; theme preference persists. |

Photos are bundled locally; no runtime image CDN calls. See [assets/ATTRIBUTION.md](assets/ATTRIBUTION.md) for authors, license URLs, source URLs and modifications. Photographs are decorative crop identifications and illustrative sample images; they do not support product recommendations or numerical diagnoses. The healthy-wheat sample is illustrative wheat seedlings, not a certified healthy leaf diagnosis.

## Files changed relative to functional-fixes commit

- `ui/layout.py`: header, segments, photo card including native uploader retention, sample selection, selected crop cards, farm location, action callback, retained advanced options and bilingual copy.
- `ui/styles.py`: shared design tokens, scoped accessible native-widget styling, local crop thumbnail backgrounds, breakpoint rules, contained photo preview and action style. No hashed/generated CSS classes. Native radio option values and test IDs are pinned to Streamlit 1.68.0 and covered by browser QA.
- `main.py`: minimal orchestration change to pass the existing sample data into the UI and handle queued requests, spinner/lock, exception/reset, rerun and stale results. Agent execution functions and language cache retained.
- `assets/`: wheat.jpg, tomato.jpg, three sample photos, ATTRIBUTION.md.
- `tests/test_app.py`: updated widget selection tests and added mode restoration + error/release/no-recall test.
- `tests/browser_smoke.py`: actual Chromium workflow, photo assets, mode restoration, five viewport widths, three native theme options, input validation, reports, language, downloads and diagnostics.
- `tests/mock_browser_app.py`, `tests/browser_loading.py`: isolated test-only delayed mocked response, double-click/lock test; **do not deploy the mock entry point**.
- `README.md`, `COMPACT_UI_QA.md`: usage, attribution, validation and update instructions.

The following are unchanged byte-for-byte relative to `fdcae5e`: all `agents/`, `data/`, `utils/`, `config.py`, `ui/result_card.py`, `ui/agent_panel.py`, `.streamlit/config.toml`, `requirements.txt` and the two prior QA reports. The cumulative release necessarily includes these previous functional changes compared with the older GitHub commit.

## Test results (executed in this iteration)

| Check | Result | Test method |
|---|---|---|
| Python syntax | PASS | compileall |
| Full offline suite | 24/24 PASS | unittest + Streamlit AppTest, including existing 22 tests and 2 additional tests; test network responses mocked as appropriate |
| Native segmented mode and sample selection | PASS | Chromium; all three demo fixtures AppTest |
| Valid/invalid file, real upload and aspect ratio, crop photographs and radio state | PASS | Chromium; validation formats and size limits also unit tests |
| Return to live after sample | PASS | Chromium + AppTest: original real upload, selected Tomato and selected Coordinates restored |
| City/default and custom coordinates; invalid coordinates | PASS | Native dropdown + coordinates in browser; invalid-envelope and exact selected location in AppTest |
| Both themes, native System theme, dark preference persisted in refresh | PASS | Real Chromium renders; no fake selector |
| English / Roman Urdu, summaries, stale results, sample reports | PASS | Chromium + AppTest; no inference/weather re-call on language rerun |
| Request lock, real spinner, duplicate suppression, re-enable | PASS | Real Chromium with deliberately delayed mock vision; rapid double-click resulted in exactly one mock call; no additional call on language rerun. Error reset tested with AppTest. |
| Desktop/laptop/tablet/mobile widths | PASS | 1366×768, 1024×768, 768×1024, 390×844, 360×800; asserted column placement + no main/document horizontal overflow. Dark/mobile sample additionally checked. |
| Developer mode hidden then available, collapsed panel | PASS | Chromium + AppTest |
| Groq first, validated response and fallback/uncertainty | PASS (mocked APIs) | Prior regression suite repeated, no authenticated inference |
| Validated guidance, weather safety, pricing calculator | PASS (fixture/synthetic input) | All prior regression tests repeated; no fabricated cost |
| Open-Meteo live endpoint | PASS (live network call for Multan) | 24 hourly rows, six current-condition fields; `weather_unavailable=False` |
| Visual inspection | PASS | Actual browser screenshots inspected visually in light, dark and mobile. Corrected a CSS radio wrapper mismatch and header clipping; final screenshot confirmed distinct crop photos, selected states and contained portrait image. |

### Independent QA limitations

- Browser emulation is not certification on physical Android/iPhone hardware or Safari. CSS grid/selection uses modern browser features; check target iOS/Safari before release.
- No credentials were available for authenticated Groq/Roboflow/OpenRouter calls; the provider logic was exercised with mocks and preserved, but disease recognition accuracy has not been clinically/agronomically verified.
- Pricing remains deliberately unseeded unless verified local registration, rates and quotes are provided. The sample report is not a new inference. No field-wide severity is inferred from a single photograph. Field-level evidence and local agronomy approval remain release prerequisites.
- Theme switching is the native top-right menu, not a custom decorative toggle. Preferences persist where the browser and Streamlit support it; refresh may reset current file and result.
- GitHub is readable but authenticated push access was unavailable; no remote commit or deployment was made.

## Browser-only GitHub update (no local VS Code)

**Do not upload the ZIP itself.** GitHub's Upload files UI does not extract archives. Download the complete ZIP to your device and extract it. Open the extracted inner `Fasal-Dost-AI` folder; it contains `main.py`, `requirements.txt` and the directories listed below. Never upload the outer wrapper folder, an existing clone, or credentials.

1. Open the [repository](https://github.com/SUHAN-I/Fasal-Dost-AI) in your browser and sign into your GitHub account with write permission. Inspect the latest commit and ensure you are not replacing teammates' newer work.
2. Choose the branch dropdown and create a branch named `feat/compact-crop-health-inputs` from the repository's current default branch. If a branch with that name exists, choose a new descriptive name. Switch to the new branch.
3. At repository root, choose **Add file → Upload files**. GitHub permits drag/drop of folders as well as files. Drag the **contents inside** the extracted folder onto the upload area, preserving all directory names. Select the root-level files and folders shown below, not the outer folder. The repository root must still contain `main.py`.
4. Ensure hidden items are included: `.streamlit/config.toml` and `.gitignore`. On macOS Finder use Command+Shift+. to show hidden items; on Windows enable Hidden items in Explorer. If a folder cannot be dragged as a unit, upload its files from the corresponding repository path, or use GitHub's Add file → Create new file with the exact path (e.g., `.streamlit/config.toml`). Do not overwrite private Streamlit Cloud secrets or add secrets files to Git.
5. Review file paths, then use commit message `Compact responsive crop health inputs and preserve functional fixes`. Commit to the feature branch. If doing several directory uploads, commit to the same feature branch each time.
6. Open the new pull request to the default branch. Review changes and verify the restored UI and prior functional-fixes files are present; avoid overwriting independent teammate changes. Merge only when satisfied.
7. Streamlit Community Cloud: choose this branch in a test deployment if available. Confirm entry point `main.py` (NOT `tests/mock_browser_app.py`), existing secure secrets and requirements. Validate both live and sample mode, then merge/deploy. If the existing app is connected to the default branch, it should pick up merged changes; use the app's reboot option if necessary. Private API keys belong only in Cloud Secrets, not the repository.

Expected root contents (the ZIP contains these items, excluding repo history, secret files, caches and virtual environments):

```
.streamlit/config.toml
.gitignore
agents/
assets/
data/
tests/
ui/
utils/
main.py
config.py
requirements.txt
README.md
LICENSE
QA_REPORT.md
AGRONOMY_QA.md
COMPACT_UI_QA.md
```

Official GitHub documentation: https://docs.github.com/en/repositories/working-with-files/managing-files/adding-a-file-to-a-repository

### Patch alternatives

The **cumulative** patch is from inspected GitHub `d51110b` and includes all prior functional fixes and this redesign. The **incremental** patch starts from the exact `fdcae5e` functional-fixes tree and adds only the compact input release. Do not apply both. GitHub's simple upload UI cannot apply a .patch file or unpack the ZIP. If you prefer GitHub Codespaces in a browser (subject to account access/quota), upload the appropriate patch to an open codespace, then from its repository root:

```bash
git status --short
git rev-parse HEAD
git switch -c feat/compact-crop-health-inputs
git apply --check /path/to/downloaded.patch
git apply /path/to/downloaded.patch
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
git status --short
git add .
git commit -m "Compact responsive crop health inputs and preserve functional fixes"
git push -u origin feat/compact-crop-health-inputs
```

Do not leave the PATCH file inside the repository when staging; move it to /tmp first, or stage only the listed source files. If `git apply --check` fails, stop and review the current tree. The web-upload ZIP method is preferable if you do not want any terminal or VS Code interaction.
