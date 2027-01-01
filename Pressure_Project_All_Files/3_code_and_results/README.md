# Player Pressure Analyzer

A small Python project that measures how much physiological and self-reported "pressure" a video-game
player shows, and compares matches against **bots** (weak opponents) with matches against **real,
matchmade opponents** (similar skill). Built on the public Smerdov eSports Sensors Dataset.

This is a pilot analysis for the project *Measuring and Reducing Player Pressure in Video Games*.
It validates the measurement approach on existing data. It does **not** yet test the full hypothesis
(see Limitations).

## Dataset
Smerdov et al., *Collection and Validation of Psychophysiological Data from Professional and Amateur
Players: a Multimodal eSports Dataset* (arXiv:2011.00958).
Repo: https://github.com/smerdov/eSports_Sensors_Dataset

- 22 League of Legends matches, 10 players (5 pro, 5 amateur) = 110 player-matches
- 10 matches against bots (all won) and 12 against real opponents chosen by matchmaking (4 won, 8 lost)
- Per player-match: heart rate (`heart_rate.csv`), skin resistance (`gsr.csv`), survey (`player_report.json`)
- Usable here: 89 heart-rate files (97 exist; 3 are all zeros, 5 cover under 90% of the match; 13 are missing),
  110 GSR files, 109 surveys

## Setup and run
```bash
git clone https://github.com/smerdov/eSports_Sensors_Dataset
pip install -r requirements.txt
export ESPORTS_DATA_ROOT=/full/path/to/eSports_Sensors_Dataset   # default: /home/claude/eSports_Sensors_Dataset

python3 loader.py            # builds player_match_index.csv (one row per player-match)
python3 quality_check.py     # data quality summary (add "4 0" for match 4, player 0)
python3 analysis_day2.py     # computes all measures, statistics and charts
python3 analysis_day4.py     # stronger analysis using replay.json (needs analysis_day2.py run first)
python3 effect_sizes.py      # effect sizes, confidence intervals, robustness, sample size (needs both above)
streamlit run app.py         # interactive dashboard
python3 test_app.py          # headless test of the dashboard (14 cases including intervention tab, no browser needed)
python3 -m pytest -q         # 55 unit, integrity, and intervention tests
bash run_all.sh              # everything above in order (except the dashboard tests)
```

## Files
| File | Purpose |
|---|---|
| `loader.py` | Loads matches, signals, surveys; builds the player-match index; flags unusable heart-rate files |
| `quality_check.py` | Missing values, impossible values, sampling rate, coverage |
| `pressure.py` | The three pressure measures and their plots |
| `analysis_day2.py` | Builds `pressure_table.csv`, paired statistics, charts |
| `analysis_day4.py` | Objective performance, equal-length windows, event-locked physiology, game-closeness test, mixed models |
| `effect_sizes.py` | Effect sizes with bootstrap CIs, robustness checks, measure agreement, sample-size table |
| `app.py` | Streamlit dashboard: per-player heart rate and skin conductance, kill/death/assist markers, team gold lead |
| `config.py` | Every tunable setting (baseline length, peak thresholds, windows, bootstrap size) in one place |
| `stats_utils.py` | Bootstrap CI, effect size and Wilcoxon helper used by `effect_sizes.py` |
| `pressure_reduction.py` | Guided breathing (4s/6s, 2 min), pre-match relaxation, cognitive reframing, sensor CSV parsers, experimental conditions |
| `intervention_store.py` | Anonymized session storage (`intervention_sessions.csv`), descriptive/inferential stats, pre/post comparison plots |
| `pressure_reduction_ui.py` | Streamlit UI for the **Pressure Reduction Analysis** tab |
| `tests/` | 55 tests: synthetic-signal unit tests, fake-dataset loader tests, real-data integrity checks, intervention & storage tests |
| `run_all.sh` | Reproduces all results and runs the tests |
| `DEMO_SCRIPT.md` | A two-minute walk-through of the dashboard, with a fallback if the live demo fails |

## The three measures
- **HR_Pressure (%)** = (HR - HR_baseline) / HR_baseline x 100. Baseline = mean heart rate in the first
  4 minutes. Also computed against each player's own resting level (5th percentile of all their data).
- **EDA_Pressure** = skin-conductance peaks per minute. Raw GSR is *resistance* (ohms), so it is converted
  to conductance (1e6 / ohms). Defaults: 5 s smoothing, peak must stand out by 3% of the median level,
  at least 5 s between peaks. These are judgement calls, not validated cut-offs.
- **Self-report**: the survey has no pressure or stress question. `mental_load` (1-5) is used as a
  proxy; `performance_evaluation` (1-5) is self-rated performance.

## Pilot results (each player compared with themselves, n = 10 players)
| Measure | vs bots | vs real | Players higher vs real |
|---|---|---|---|
| Mental load (1-5) | 1.20 | 3.38 | 10 of 10 |
| Heart rate vs own rest level | 13.0 % | 18.2 % | 10 of 10 |
| Mean heart rate after baseline | 83.7 bpm | 87.6 bpm | 10 of 10 |
| EDA peaks per minute | 0.98 | 0.97 | 7 of 10 (no difference, p = 0.85) |
| HR_Pressure, first-4-min baseline | 0.35 % | 1.71 % | 6 of 10 (p = 0.19) |
| Self-rated performance (1-5) | 4.44 | 3.29 | 0 of 10 (all lower) |

With 10 players an exact Wilcoxon test cannot go below p = 0.002, so 0.002 means "all 10 moved the same way".

## Day 4 analysis (uses replay.json)
Checks done first: replay players 0 to 4 are always the sensor-wearing participants (team id is 100 in 19
matches and 200 in 3); replay and sensor clocks both start at 0; self-rated performance correlates with KDA at
0.71 using this mapping versus 0.53 on average for random within-match mappings (moderate support, not proof).

**Equal-length window (first 12 minutes of every match), each player compared with themselves, n = 10:**
| Measure | vs bots | vs real | Players higher vs real | p |
|---|---|---|---|---|
| Heart rate vs own rest level (%) | 12.6 | 16.9 | 10 of 10 | 0.002 |
| EDA peaks per minute | 0.94 | 0.91 | 5 of 10 | 0.92 |
| Kills | 6.5 | 1.5 | 0 of 10 | 0.002 |
| Deaths | 0.7 | 1.9 | 10 of 10 | 0.002 |
| Gold at 12 min | 5,849 | 3,792 | 0 of 10 | 0.002 |
| Minions killed at 12 min | 61.3 | 56.2 | 2 of 10 | 0.23 |

The heart-rate difference therefore survives removing the match-length confound. Performance is much lower
against real opponents, but they are stronger than bots, so this cannot be attributed to pressure.

**Mixed-effects models (random intercept per player, controlling for communication):** heart rate vs own rest
level is +4.3 percentage points against real opponents (95% CI 0.3 to 8.4, p = 0.035); EDA shows nothing
(p = 0.80); mental load +2.16 (CI 1.81 to 2.51; the optimiser gave 7 warnings). Within real matches, losing
goes with higher mental load (-1.02 when won, p = 0.001) but not with different heart rate or EDA.

**Does higher arousal go with worse performance within a condition?** 20 exploratory correlations. The strongest
is heart rate vs minions killed (rho = -0.27 overall, -0.34 in real matches, p = 0.012 / 0.019), which does not
survive correction for 20 tests (0.05 / 20 = 0.0025). No robust link was found.

**Event-locked physiology** (change from 10 to 5 s before an event, averaged over +5 to +20 s): heart rate rises
after the player's own kills (+1.1 bpm, 9 of 10 players, p = 0.006) and after deaths (+0.9 bpm, 5 of 10,
p = 0.28); skin conductance shows no response. Effects are small and start before the event because the fight
starts earlier. Counts: deaths 69 (bots) and 305 (real); kills 390 and 255.

**Does a closer game raise heart rate?** (per-minute team gold gap, from minute 5, controlling for minute.)
Per-player slopes show nothing (real: -0.11 percentage points per SD, 5 of 10 negative, p = 0.92). A pooled
minute-level model gives p = 0.025, but minute data are autocorrelated so that p-value is optimistic and
conflicts with the player-level result. Treat as no reliable evidence.

**Day 4 conclusion:** partial support. Real opponents go with higher heart-rate elevation and mental load, not
explained by match length; heart rate tracks in-game kills (a validity check); but there is no evidence that
arousal predicts worse performance or that closer games raise heart rate, and skin conductance never
separated anything.

## Effect sizes, robustness and sample size
Heart rate vs own resting level, first 12 minutes, real minus bots, per-player differences (n = 10):
**+4.3 percentage points, bootstrap 95% CI 2.7 to 5.9, effect size d_z = 1.53, 10 of 10 players higher.**
Mental load: +2.18 (CI 1.79 to 2.61). EDA peaks per minute: -0.02 (CI -0.14 to 0.08).

Robustness of the heart-rate effect (`robustness.csv`, `plots/robustness_forest.png`): rest level at the 5th, 10th or
20th percentile gives +4.0 to +4.3; first 8 or 10 minutes +4.1; minutes 4 to 12 only +4.6; median instead of mean +3.9;
raw bpm without any rest level +3.2 bpm (CI 1.9 to 4.5). Leaving out any one player gives +3.8 to +4.7. Pros alone
+3.7 and amateurs alone +4.9 (5 players each; the exact test cannot go below p = 0.0625 with 5 players). The mixed
model gives +4.35 with a much wider CI (0.3 to 8.4) because it is model-based and weights individual matches.

**The three measures do not agree** (`measure_agreement.csv`, within player and condition): heart rate vs EDA
rho = +0.11, heart rate vs mental load -0.09, EDA vs mental load -0.10, all p > 0.3. So no composite index is built.

Players needed for new data (paired design, 5% level, 80% power; `sample_size.csv`):
| Assumed effect (d_z) | Players |
|---|---|
| 1.53 (pilot estimate) | 6 |
| 1.01 (lower end of pilot CI) | 10 |
| 0.77 (half the pilot) | 16 |
| 0.50 (moderate) | 34 |

Pilot effects are usually overestimated, so plan for 16 to 20. This covers the heart-rate contrast only, not the
link between arousal and performance. The full study protocol is a separate editable document.

## Reproducibility and testing
- **Deterministic:** rerunning the whole pipeline gives byte-identical result files (checked on 12 CSVs, also after moving
  settings into `config.py` and sharing the statistics helper). Bootstrap draws use a fixed seed.
- **44 tests.** Formulas are checked on synthetic signals with known answers (for example a heart rate that rises from 80
  to 88 bpm must give +10%; five planted skin-conductance pulses must give five peaks, whatever the signal scale).
  The loader is tested on a tiny fake dataset, including a match whose participants have team id 200.
  Real-data tests pin the facts quoted in the slides (110 player-matches, 89 usable heart-rate files, mental load
  1.20 vs 3.39 as in the dataset paper) and check that every kill by one team has a matching death on the other team
  in all 22 matches, which confirms that replay players 0 to 4 and 5 to 9 are the two opposing teams.
- **The tests can fail.** I injected 7 deliberate bugs (wrong percent factor, baseline over the whole match, minutes
  computed as seconds, GSR left as resistance, zero heart rates accepted, swapped gold teams, wrong SD) and the
  suite caught all 7.
- **Dashboard:** `python3 test_app.py` runs the app headlessly through 10 cases (missing, all-zero and low-coverage
  heart-rate files, changed sliders, markers and gold panel switched off, a team-id-200 match) with no exceptions.
  It does not check how the pages look in a browser.
- What the tests do not show: they prove the code does what it says, not that the measures capture pressure.

## Limitations
- Bots vs real opponents is a proxy for weak vs skill-matched opponents. No numeric skill gap exists in the data.
- Real-opponent matches were longer (28 vs 16 min); an equal 12-minute window removes that for heart rate, but
  difficulty, outcome and human-vs-software opponents remain confounded with pressure.
- The first-4-min baseline was already raised against real opponents (+2.7 bpm, 9 of 10 players), so it hides
  part of the effect. A real pre-match rest period is needed in new data collection.
- Skin conductance showed no difference; the sensor is low-cost, the data are pre-smoothed, and the peak
  detector is untested.
- `mental_load` is a proxy, not a pressure measure. Only 10 players; several tests were run.
- The three measures did not correlate with each other, so it is unclear whether they capture the same thing.

## Pressure Reduction & Experimental Framework
- Implemented in `pressure_reduction.py`, `intervention_store.py`, and `pressure_reduction_ui.py` inside the **Pressure Reduction Analysis** tab of `app.py`.
- **Three techniques + Control:** (1) Guided breathing (4 s inhale / 6 s exhale, 2-minute animated cycle), (2) Pre-match relaxation (4-stage guided reset with 2-minute timer), (3) Cognitive reframing (process-focused mindset prompts), and (4) Control (neutral 2-minute waiting period).
- **Pre/Post workflow:** Anonymized participant ID $\rightarrow$ condition selection $\rightarrow$ pre-intervention baseline (HR BPM, EDA peaks/min, Mental Load 1-5, Perceived Pressure 1-5 via manual input or uploaded live sensor CSVs) $\rightarrow$ intervention completion $\rightarrow$ post-intervention measurement $\rightarrow$ delta calculation, comparison charts, and storage in `intervention_sessions.csv`.
- **Scientific safeguards:** Historical Smerdov et al. dataset files are never treated as live measurements; no fabricated data is stored; paired inferential tests (Wilcoxon and bootstrap CIs) are withheld unless at least 5 valid paired participants exist in a condition. Effectiveness requires experimental validation with real participants.

## Next steps
Collect primary participant data (16 to 20 players) under the 4-condition protocol (control vs. guided breathing, pre-match relaxation, and cognitive reframing) using a true pre-match rest baseline, direct pressure questionnaire, and numeric skill ratings.
