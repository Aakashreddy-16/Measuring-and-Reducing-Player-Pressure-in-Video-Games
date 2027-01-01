"""
config.py - every tunable setting in one place, so each choice is visible and documented.
Changing a value here changes the analysis everywhere. Defaults reproduce the reported results.
"""
# --- heart rate ---
BASELINE_MINUTES = 4        # HR baseline = first N minutes of the match (no true pre-match rest exists in the pilot data)
HR_MIN_BPM = 30             # below this a heart-rate value is treated as impossible (sensor failure writes 0)
HR_MAX_BPM = 220
HR_MIN_COVERAGE = 0.90      # a heart-rate file must cover at least this share of the match to be used

# --- skin conductance (EDA) peak detection ---
EDA_SMOOTH_S = 5            # rolling-mean window, seconds
EDA_PROMINENCE_FRAC = 0.03  # a peak must stand out by this fraction of the median conductance
EDA_MIN_DISTANCE_S = 5      # peaks closer than this are merged

# --- analysis windows ---
WINDOW_S = 720              # equal-length window (first 12 min); the shortest match is 725 s
EVENT_PRE_S = 10            # seconds before a kill/death used for event-locked analysis
EVENT_POST_S = 30           # seconds after
CLOSENESS_FROM_MIN = 5      # gold gap is only meaningful after the equal-gold opening minutes

# --- statistics ---
N_BOOT = 10000              # bootstrap resamples for confidence intervals
RANDOM_SEED = 2026

# --- pressure reduction interventions ---
BREATHING_INHALE_S = 4      # slow paced inhalation duration (seconds)
BREATHING_EXHALE_S = 6      # slow paced exhalation duration (seconds)
BREATHING_DURATION_S = 120  # 2-minute guided breathing session (12 cycles)
RELAXATION_DURATION_S = 120 # 2-minute pre-match relaxation session
HR_DEFAULT_MANUAL_MIN = 30.0
HR_DEFAULT_MANUAL_MAX = 220.0
EDA_MIN_PEAKS_PER_MIN = 0.0
EDA_MAX_PEAKS_PER_MIN = 30.0
LIKERT_MIN = 1
LIKERT_MAX = 5
INTERVENTION_MIN_PAIRED_N = 5  # minimum paired participants before running inferential tests
INTERVENTION_SESSIONS_FILE = "intervention_sessions.csv"
