# Measuring and Reducing Player Pressure in Video Games

**Author:** Aakash Reddy Udumula (`S20240010245`, `aakashreddy.u24@iiits.in`, UG — 3rd Year)  
**Scope:** Reproducible psychophysiological observational pilot analysis, replay-based statistical validation, interactive pressure-reduction intervention module, 3-tab Streamlit dashboard, automated test suite, and evaluation presentations.

---

## 1. Project Overview

Competitive games log outcomes and telemetry (wins, losses, KDA, gold), yet rarely measure the psychological pressure driving performance changes or give players structured tools to regulate stress before high-stakes matches. Grounded in **Challenge vs. Threat appraisal theory** (Porter & Goolkasian, 2019), esports choking research (2024), and biofeedback/breathing/reappraisal literature (2025), this project implements two integrated tracks:

1. **Track A — Pilot Observational Measurement & Statistical Validation:** Quantifies physiological and self-reported pressure in the public **Smerdov et al. (2020) Multimodal eSports Dataset** (`arXiv:2011.00958`, *League of Legends*: `22` matches across `10` players — `5` pros and `5` amateurs — totaling `110` player-matches: `10` vs. weak bot opponents and `12` vs. skill-matched real opponents), audits sensor quality, controls for match-length and voice-communication confounds, and checks within-player links to objective in-game performance.
2. **Track B — Pressure Reduction Techniques, Pre/Post Workflow & Dashboard:** Extends the system with three interactive pressure-reduction techniques (**Guided Breathing**, **Pre-Match Relaxation**, **Cognitive Reframing**) plus a **Control** condition, paired with SHA-256 participant anonymization, pre/post physiological and self-report capture (manual entry or uploaded CSV sensor recordings), local CSV persistence (`intervention_sessions.csv`), comparison visualizations, and sample-size-gated inferential testing.

> **Scientific Accuracy & Epistemic Boundary**  
> All reported empirical findings come strictly from **Track A** (the public Smerdov et al. dataset). **Track B** (the pressure-reduction module and 4-condition experimental evaluation framework) is fully implemented, unit-tested, and dashboard-verified, **but its clinical/experimental efficacy has not yet been tested with primary human participants**. No synthetic or fabricated trial records are included in this repository.

---

## 2. Repository Structure & Deliverables

```text
Pressure_Project_All_Files/                       # Workspace root
├── README.md                                     # Master project documentation (this file)
├── ADDITIONAL_PROJECT.pdf                        # Beginner-friendly measurement & intervention guide
├── end_term_evaluation.pptx                      # Final 10-slide End-Term Evaluation presentation (no Future Work slide)
├── mid_evaluation_presentation.pptx              # 9-slide Midterm Evaluation presentation with speaker notes
└── Pressure_Project_All_Files/
    ├── README_FIRST.md                           # Quick navigation guide to project subfolders
    ├── 1_presentations/
    │   ├── end_term_evaluation_final_10_slides.pptx      # Final 10-slide end-term deck
    │   ├── end_term_presentation.pptx                    # Extended 16-slide reference deck
    │   ├── project_deck_9_slides_with_speaker_notes.pptx # 9-slide midterm deck archive
    │   ├── older_versions/
    │   │   └── first_light_theme_deck_10_slides_superseded.pptx
    │   └── screenshots/                          # Genuine live Streamlit Tab 3 captures (01..06_*.png)
    ├── 2_guides_pdf/
    │   ├── player_pressure_guide.pdf             # Method & literature guide (same SHA-256 as ADDITIONAL_PROJECT.pdf)
    │   └── player_pressure_measurement_guide.pdf # Step-by-step pressure index & research design guide
    ├── 3_code_and_results/
    │   ├── config.py                             # Centralized pipeline & intervention parameters
    │   ├── explore.py                            # Step-1 dataset directory structure explorer
    │   ├── loader.py                             # Smerdov dataset loader, quality usability flags & replay alignment
    │   ├── quality_check.py                      # Dataset-wide HR/GSR signal & coverage audit
    │   ├── pressure.py                           # HR_Pressure, EDA peaks/min, self-report proxy & plots
    │   ├── stats_utils.py                        # Seeded percentile bootstrap CI, Cohen's d_z, exact Wilcoxon helper
    │   ├── analysis_day2.py                      # Full-match paired comparisons (real vs. bots, pros vs. amateurs)
    │   ├── analysis_day4.py                      # 12-min equal-window, event-locked, closeness slope & mixed models
    │   ├── effect_sizes.py                       # Headline effect CIs, 8 robustness checks, cross-measure agreement & power
    │   ├── pressure_reduction.py                 # 3 techniques, 4 conditions, SHA-256 anonymization, CSV parsers & deltas
    │   ├── intervention_store.py                 # 21-column CSV session persistence, gated summary stats & plots
    │   ├── pressure_reduction_ui.py              # Interactive Streamlit UI + HTML/JS animated timers & charts
    │   ├── app.py                                # 3-tab dark-themed Streamlit dashboard entry point
    │   ├── .streamlit/config.toml                # Streamlit dark theme configuration (#00D4FF / #0A0A0D / #16161C)
    │   ├── run_all.sh                            # End-to-end Bash script to regenerate CSVs, plots & run pytest
    │   ├── requirements.txt                      # Core Python package requirements
    │   ├── pytest.ini                            # Pytest discovery config (testpaths = tests)
    │   ├── test_app.py                           # Headless Streamlit AppTest suite (pilot edge cases + intervention tab)
    │   ├── tests/                                # 55 automated unit & real-dataset integrity tests
    │   │   ├── conftest.py
    │   │   ├── test_loader.py                    # 15 tests
    │   │   ├── test_pressure.py                  # 15 tests
    │   │   ├── test_pressure_reduction.py        # 11 tests
    │   │   ├── test_real_dataset.py              #  9 tests (uses real dataset)
    │   │   └── test_stats_utils.py               #  5 tests
    │   ├── *.csv & *_results.txt                 # Saved pipeline tables, model outputs & formatted statistical logs
    │   ├── plots/                                # 10 dark-themed PNG figures matching the slide decks
    │   ├── DEMO_SCRIPT.md                        # Two-minute live dashboard walkthrough script
    │   ├── VIVA_PREP.md                          # Q&A defence notes covering methodology, limits & code
    │   └── README.md                             # Code-folder technical manual
    └── 4_online_documents/
        └── LINKS.md                              # Links to companion hosted project report, protocol & guide
```

---

## 3. What Was Implemented & Completed

### A. Data Ingestion, Replay Alignment & Quality Auditing (`loader.py`, `quality_check.py`, `config.py`)
- **Unified Match-Player Index (`player_match_index.csv`):** Indexes all `110` `(match, player)` rows across `22` matches (`10` vs. bots, `12` vs. real opponents; `5` pro + `5` amateur players), merging `players_info.csv` rank percentiles (`RANK_PERCENTILE`), match metadata, and post-match surveys.
- **Verified Replay Mapping (`replay.json`):** Confirms replay keys `player_0`..`player_4` always belong to the sensor-wearing team regardless of team color (`teamId` `100` in 19 matches, `200` in 3 matches). Self-rated performance correlates `r = 0.71` with KDA under this mapping (vs. `0.53` mean for random within-match permutations).
- **Signal Quality Filtering (`quality_summary.csv`):** Enforces valid physiological heart-rate bounds (`30–220 bpm`) and `>= 90%` match-duration coverage (`HR_MIN_COVERAGE = 0.90`). Out of `110` player-matches, `13` HR CSVs are missing, `3` are all-zero failed sensors, and `5` cover under `90%`, leaving **`89` usable HR recordings**, **`110` GSR recordings**, and **`109` surveys**.
- **Skin Resistance-to-Conductance Conversion:** Raw `gsr.csv` stores skin *resistance* in Ohms (where higher arousal lowers resistance). `load_player_gsr()` adds `conductance = 1e6 / gsr` (approx. microsiemens, µS) so arousal surges appear as upward peaks.

### B. Three Operational Pressure Measures (`pressure.py`, `analysis_day2.py`)
1. **Heart-Rate Elevation (`hr_pressure`, `hr_vs_player_rest_pct`):**
   - Original formula: `(HR - HR_baseline) / HR_baseline * 100` where `HR_baseline` is the mean of the first `4` minutes (`BASELINE_MINUTES = 4`).
   - **Methodological Discovery:** Because recordings begin when the match starts (with no quiet pre-match period), first-4-minute baseline HR was already `+2.71 bpm` higher against real opponents (`9/10` players, exact Wilcoxon `p = 0.010`), absorbing the contrast and leaving `hr_pressure_mean` non-significant (`p = 0.193`).
   - **Correction:** Replaced the in-match baseline with each player's **own resting HR level**, estimated as the **5th percentile** across all usable HR recordings for that player (`hr_rest_player`), cleanly separating conditions (`10/10` players higher vs. real opponents, `p = 0.002`).
2. **Electrodermal Activity (`eda_pressure`):** Counts conductance peaks per minute using a `5 s` centered rolling mean (`EDA_SMOOTH_S = 5`), `scipy.signal.find_peaks` with minimum prominence `>= 3%` of median conductance (`EDA_PROMINENCE_FRAC = 0.03`, sensitivity-checked at `1%` and `5%`), and `5 s` minimum peak separation (`EDA_MIN_DISTANCE_S = 5`).
3. **Self-Reported Proxy (`self_report_pressure`):** Uses the post-match `mental_load` item (`1–5` Likert scale) as the closest available pressure proxy (alongside `performance_self` and `performance_teammates`), since the original Smerdov survey contains no direct stress/pressure question.

### C. Replay Validation, Confound Control & Statistical Rigor (`analysis_day4.py`, `effect_sizes.py`, `stats_utils.py`)
- **Equal 12-Minute Window (`WINDOW_S = 720`):** Real-opponent matches ran almost twice as long as bot matches (`28.36` vs. `15.86 min`). Restricting comparisons to the first `12` minutes (the shortest match is `725 s`) removes the duration confound across HR, EDA, kills, deaths, KDA, gold (`gold_12`), and minions killed (`cs_12`).
- **Event-Locked Physiology (`-10 s` to `+30 s`):** Extracts HR and GSR trajectories around players' own kills and deaths relative to a `-10 s .. -5 s` pre-event baseline. Heart rate rises `+1.08 bpm` in `+5..+20 s` after own kills (`9/10` players, Wilcoxon `p = 0.006`), serving as an internal validity check that physiology tracks game events.
- **Game Closeness & Mixed-Effects Models:** Evaluates minute-by-minute HR vs. relative team gold gap (`rel_gap = |lead| / total` from minute `5`) per player, and fits linear mixed-effects models (`statsmodels.formula.api.mixedlm`) with player random intercepts controlling for voice `communication` (bots vs. real, and wins vs. losses within real matches).
- **Robustness, Agreement & Sample-Size Planning:** Tests `8` alternative HR definitions (10th/20th percentile rest, `8`/`10`-min windows, minutes `4–12` post-baseline, median HR, raw bpm) plus pro/amateur subgroups and leave-one-player-out omissions; checks within-player/condition Spearman correlations across the three measures; and computes `80%` power requirements (`statsmodels.stats.power.TTestPower`, `INTERVENTION_MIN_PAIRED_N = 5` for exact Wilcoxon tests).

### D. Pressure Reduction Module & Experimental Framework (`pressure_reduction.py`, `intervention_store.py`)
- **Four Structured Conditions (`CONDITIONS`):**
  1. `control`: **Control (No Intervention)** (`120 s`) — neutral waiting period before post-measurement with no guided stress-reduction technique.
  2. `guided_breathing`: **Guided Breathing Exercise** (`120 s`) — fixed `4 s` inhale / `6 s` exhale paced cycle (`6 breaths/min`) with an animated HTML/JS breathing pacer and countdown.
  3. `pre_match_relaxation`: **Pre-Match Relaxation** (`120 s`) — 4-stage guided physical release and calm mental reset (`Posture & Shoulders`, `Jaw & Facial Tension`, `Hands & Grip Release`, `Calm Readiness`) with timer and stage indicator.
  4. `cognitive_reframing`: **Cognitive Reframing** (`90 s`) — interactive selector of `5` process-oriented cognitive cues shifting appraisal away from win/loss threat toward controllable actions (*focus on your decisions rather than winning or losing*, *treat mistakes as learning opportunities*, *concentrate on one action at a time*, *stay calm and maintain focus*, *view a tough opponent as a chance to test your skill, not a threat*).
- **7-Step Pre/Post Workflow (`EXPERIMENTAL_WORKFLOW_STEPS`):**
  1. **Participant Registration:** Converts raw identifiers into deterministic SHA-256 pseudonyms (`P-<8 hex chars>`, e.g., `P-8A3F1C2D`, via `anonymize_participant_id()`, preserving already-anonymized `P-...` codes with length >= 6).
  2. **Condition Selection:** Selects Control or one of the 3 active interventions.
  3. **Baseline Capture:** Records pre-intervention **Heart Rate (bpm)**, **Skin Conductance (EDA peaks/min)**, **Mental Load (1–5)**, and **Perceived Pressure (1–5)** via manual input OR uploaded live CSV recordings (`parse_hr_csv()`, `parse_eda_csv()` supporting both conductance µS and raw resistance `gsr` in Ohms), explicitly labeling `measurement_source` (`manual_entry`, `uploaded_sensor_csv`, or `mixed_sensor_and_manual`).
  4. **Intervention Execution & Completion Confirmation.**
  5. **Post-Intervention Capture** across the same 4 metrics with `validate_measurements()`.
  6. **Delta Calculation & Local Persistence (`intervention_sessions.csv`):** Computes raw and percentage changes (`compute_pre_post_deltas()`) and appends a `21`-column record (`SESSION_COLUMNS`) with CSV export support.
  7. **Sample-Size-Gated Condition Summary:** Always renders descriptive per-condition means, standard deviations, and delta comparison plots (`plot_pre_post_comparison()`, `plot_condition_history()`); strictly withholds paired Wilcoxon tests and `10,000`-resample bootstrap 95% CIs whenever unique paired participants per condition `< 5` (`INTERVENTION_MIN_PAIRED_N = 5`).

### E. Interactive Streamlit Dashboard (`app.py`, `pressure_reduction_ui.py`)
Configured with a custom dark theme (`.streamlit/config.toml`: `#00D4FF` primary, `#0A0A0D` background, `#16161C` secondary cards):
- **Tab 1 — `Player & match`:** Inspect any of the `22` matches and `5` players, tune sidebar parameters (`baseline window (min)`, `GSR peak threshold (%)`, `GSR smoothing (s)`), toggle kill/death/assist event markers and the team gold-lead chart, and display explicit warnings when a sensor file is missing, zeroed, or under 90% coverage.
- **Tab 2 — `Bots vs real opponents`:** Displays player-aggregated paired comparison table and plots across mental load, EDA peaks/min, and HR vs. own resting level.
- **Tab 3 — `Pressure Reduction Analysis`:** Delivers the guided breathing pacer, pre-match relaxation timer, cognitive reframing prompts, pre/post measurement forms, live metric delta cards, comparison plots, session history log, CSV download, and 4-condition experimental protocol guide.

### F. Automated Testing & Presentations
- **Unit & Integrity Suite (`tests/`, `55 passed`):** Validates dataset loading, HR usability rules, replay alignment, pressure metric edge cases, statistical bootstrap/Wilcoxon helpers, real Smerdov dataset invariants, and all pressure-reduction logic/storage/gating/plotting paths.
- **Headless Dashboard Verification (`test_app.py`, `0` failures):** Tests 10 normal/edge-case views on Tabs 1–2 (missing HR, all-zero HR, low-coverage HR, `teamId 200`, slider variations, toggled overlays), `Bots vs real opponents` rendering, plus isolated temporary-store save flows across all 4 conditions in Tab 3 (`4` saved rows, `0` exceptions).
- **Deliverable Decks:** Includes the final `10`-slide submission presentation (`end_term_evaluation.pptx` — strictly following Background, Problem Statement, Work Since Midterm, Detailed Implementation, Conclusion, with **no Future Work slide**), extended 16-slide reference deck, 9-slide midterm archive, 6 genuine Tab-3 screenshots, and reference PDF guides.

---

## 4. Key Verified Pilot Findings & Honest Limitations

All figures below come directly from saved outputs (`day2_results.txt`, `day4_results.txt`, `effect_sizes_results.txt`, `mixed_models.csv`, `sample_size.csv`):

| Measure / Check | Bots Mean | Real Mean | Paired Diff (Real - Bots) | Players Up | Exact Wilcoxon `p` / Note |
|---|---:|---:|---:|---:|---|
| **Mental load (survey, 1–5)** | `1.20` | `3.38` | `+2.18` (`95% CI [+1.79, +2.61]`) | `10 / 10` | `p = 0.002`, `d_z = 3.09` |
| **HR vs. own rest (12-min equal window)** | `12.64%` | `16.92%` | **`+4.28 pp`** (`95% CI [+2.70, +5.91]`) | `10 / 10` | `p = 0.002`, `d_z = 1.53` |
| **Mixed model HR (`opp_real`, controlling comm.)** | — | — | `+4.35 pp` (`95% CI [0.31, 8.39]`) | — | `p = 0.035` (`n = 89`, `10` players) |
| **HR_Pressure % (first-4-min baseline)** | `0.35%` | `1.71%` | `+1.36 pp` | `6 / 10` | `p = 0.193` (baseline already `+2.71 bpm`, `p = 0.010`) |
| **EDA peaks/min (12-min equal window)** | `0.935` | `0.911` | `-0.024` (`95% CI [-0.14, +0.08]`) | `5 / 10` | `p = 0.922` (no reliable difference found) |
| **Event-locked HR after own kill (`+5..+20 s`)** | — | — | `+1.08 bpm` | `9 / 10` | `p = 0.006` (internal validity check) |

- **Robustness:** The `+4.28 pp` heart-rate effect holds across all `8` sensitivity variants (`3.93–4.58 pp`, raw `+3.19 bpm`, `10/10` positive leave-one-player-out omissions ranging `3.76–4.74 pp`), pros (`+3.68 pp`), and amateurs (`+4.87 pp`).
- **Nulls Reported Transparently:**
  - *Cross-measure convergence:* Match-to-match changes within player & condition are uncorrelated (`|rho| <= 0.105`, `p >= 0.322` across HR, EDA, mental load), arguing against combining them into an unvalidated composite score yet.
  - *Within-condition performance link:* Across `20` exploratory tests (HR/EDA vs. `gold_12`, `cs_12`, `kda_12`, `deaths_12`, `performance_self`), `19/20` were non-significant; the single `hr_vs_rest_12` vs. `cs_12` correlation (`rho = -0.27`, `p = 0.012`) does not survive multiple-comparison correction (`0.05 / 20`).
  - *Team gold closeness:* Per-player slopes average `-0.11 pp/SD` (`5/10` negative, `p = 0.922`); the pooled mixed-model slope (`p = 0.025`) is treated cautiously due to minute-level autocorrelation.
  - *Confounded match difficulty & outcomes:* Real matches were harder, longer, and mostly lost (`4` wins, `8` losses vs. `10/10` bot wins).
- **Power Planning for Future Primary Collection:** At `alpha = 0.05`, `80%` power, detecting half the pilot HR effect (`d_z = 0.77`) requires **`16` players** (`17` with `+5%` non-parametric allowance for Wilcoxon). **Intervention efficacy remains untested until such primary data are gathered.**

---

## 5. Requirements

### A. Software & Runtime
- **Python:** `3.10+` recommended (verified in this workspace on **Python `3.12.10`** on Windows; Bash scripts also provided in `run_all.sh`).
- **Core Python Packages** ([`requirements.txt`](Pressure_Project_All_Files/3_code_and_results/requirements.txt)) — verified installed versions:
  - `pandas` (`3.0.5`) — tabular indexing, time-series rolling averages, CSV exports
  - `numpy` (`2.5.1`) — percentiles, vectorized signal math, seeded bootstrapping
  - `scipy` (`1.18.1`) — `find_peaks`, exact Wilcoxon signed-rank, Mann-Whitney U, Spearman correlation
  - `matplotlib` (`3.11.1`) — dark-themed static & interactive pre/post figures (`Agg` backend)
  - `streamlit` (`1.67.0`) — 3-tab web dashboard and headless `AppTest` harness
  - `statsmodels` (`0.15.0`) — linear mixed-effects models (`mixedlm`) & paired power (`TTestPower`)
  - `pytest` (`9.2.0`) — automated unit and integration test suite
- **Optional Tooling (only if editing slides, exporting PDFs, or capturing screenshots):**
  - `python-pptx` (`1.0.2`) and `Pillow` (`13.0.0`) — programmatic inspection/generation of `.pptx` slide decks
  - Microsoft PowerPoint or LibreOffice — converting `.pptx` files to `.pdf`
  - Web browser — viewing interactive Streamlit dashboard (`localhost:8501`) and running HTML/JS animated breathing/relaxation timers

### B. External Dataset Requirement (*Smerdov et al., 2020*)
- **Source:** [github.com/smerdov/eSports_Sensors_Dataset](https://github.com/smerdov/eSports_Sensors_Dataset) (`arXiv:2011.00958`).
- **Why Not Bundled:** Excluded via `.gitignore` (`eSports_Sensors_Dataset/`) because the full dataset contains bulky high-frequency mouse/keyboard/IMU/eye-tracking files.
- **Required Files Inside Dataset Root:** This project only reads `players_info.csv` and `matches/` (`meta_info.json`, `replay.json`, `player_*/heart_rate.csv`, `gsr.csv`, `player_report.json`). You can fetch only those files with a sparse shallow clone:

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/smerdov/eSports_Sensors_Dataset.git
cd eSports_Sensors_Dataset
git sparse-checkout set players_info.csv matches
```

- **Environment Variable (`ESPORTS_DATA_ROOT`):** [`loader.py`](Pressure_Project_All_Files/3_code_and_results/loader.py) defaults to `/home/claude/eSports_Sensors_Dataset` unless `ESPORTS_DATA_ROOT` is set. Set `ESPORTS_DATA_ROOT` to your cloned dataset path before running scripts, `pytest` (`test_real_dataset.py`), or `app.py`.
- **What Works Without the Dataset:** Pure logic/module tests (`test_pressure.py`, `test_stats_utils.py`, `test_pressure_reduction.py`), plus offline inspection of all pre-computed CSVs, text logs, `plots/*.png`, PDFs, and PPTX decks.

---

## 6. Setup & Usage Instructions

### 1. Install Python Dependencies
```powershell
cd Pressure_Project_All_Files\3_code_and_results
pip install -r requirements.txt
```

### 2. Reproduce the Full Pilot Analysis Pipeline
All CSVs, statistical text outputs, and `plots/*.png` are already committed in `Pressure_Project_All_Files/3_code_and_results/`. To regenerate them from raw sensor/replay data:

**Windows PowerShell:**
```powershell
cd Pressure_Project_All_Files\3_code_and_results
$env:ESPORTS_DATA_ROOT = "C:\path\to\eSports_Sensors_Dataset"
python loader.py
python quality_check.py
python analysis_day2.py
python analysis_day4.py
python effect_sizes.py
```

**Linux / macOS / Git Bash:**
```bash
cd Pressure_Project_All_Files/3_code_and_results
export ESPORTS_DATA_ROOT="/path/to/eSports_Sensors_Dataset"
bash run_all.sh
```

### 3. Run Automated Tests & Headless UI Checks
```powershell
cd Pressure_Project_All_Files\3_code_and_results
$env:ESPORTS_DATA_ROOT = "C:\path\to\eSports_Sensors_Dataset"

# Run full pytest suite (55 tests: unit + real dataset integrity + intervention checks)
python -m pytest -q

# Optional: run headless Streamlit AppTest suite (Tabs 1-3 across normal, edge & isolated store flows)
python test_app.py
```
*(Without the dataset, you can still run the 46 synthetic/unit tests via `python -m pytest tests/test_loader.py tests/test_pressure.py tests/test_pressure_reduction.py tests/test_stats_utils.py -q`, while `test_real_dataset.py` and `test_app.py` require `ESPORTS_DATA_ROOT`.)*

### 4. Launch the Interactive Dashboard
```powershell
cd Pressure_Project_All_Files\3_code_and_results
$env:ESPORTS_DATA_ROOT = "C:\path\to\eSports_Sensors_Dataset"
streamlit run app.py
```
Open `http://localhost:8501` in your browser and follow [`DEMO_SCRIPT.md`](Pressure_Project_All_Files/3_code_and_results/DEMO_SCRIPT.md) for a structured 2-minute walkthrough. Note that Tab 3 (`Pressure Reduction Analysis`) saves logged participant trials locally to `intervention_sessions.csv` in `Pressure_Project_All_Files/3_code_and_results/`.

---

## 7. Additional Documentation
- [`Pressure_Project_All_Files/README_FIRST.md`](Pressure_Project_All_Files/README_FIRST.md) — Folder-by-folder map of the submission bundle
- [`Pressure_Project_All_Files/3_code_and_results/README.md`](Pressure_Project_All_Files/3_code_and_results/README.md) — Code-level guide, outputs summary & methodology notes
- [`Pressure_Project_All_Files/3_code_and_results/DEMO_SCRIPT.md`](Pressure_Project_All_Files/3_code_and_results/DEMO_SCRIPT.md) — Live demo speaking points
- [`Pressure_Project_All_Files/3_code_and_results/VIVA_PREP.md`](Pressure_Project_All_Files/3_code_and_results/VIVA_PREP.md) — Defense Q&A with exact statistics and methodological caveats
- [`Pressure_Project_All_Files/4_online_documents/LINKS.md`](Pressure_Project_All_Files/4_online_documents/LINKS.md) — Hosted report and study protocol references
