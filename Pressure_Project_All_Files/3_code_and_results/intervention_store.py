"""
intervention_store.py - Session storage, condition-level statistical analysis, and comparison plots
for the Pressure Reduction module.

Stores records in `intervention_sessions.csv` (or a caller-supplied path for testing).
Inferential paired tests (exact Wilcoxon + bootstrap 95% CI) are strictly gated on having at
least `config.INTERVENTION_MIN_PAIRED_N` (5) valid paired participants in a condition.
"""
import os
import uuid
from datetime import datetime, timezone

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import config
import pressure as P
import pressure_reduction as PR
import stats_utils

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_STORE_PATH = os.path.join(HERE, config.INTERVENTION_SESSIONS_FILE)

SESSION_COLUMNS = [
    "session_id",
    "participant_id",
    "intervention_type",
    "pre_hr_bpm",
    "post_hr_bpm",
    "pre_eda_peaks_per_min",
    "post_eda_peaks_per_min",
    "pre_mental_load",
    "post_mental_load",
    "pre_perceived_pressure",
    "post_perceived_pressure",
    "hr_diff_bpm",
    "hr_pct_change",
    "eda_diff_peaks_per_min",
    "eda_pct_change",
    "mental_load_diff",
    "perceived_pressure_diff",
    "session_date",
    "session_duration_s",
    "measurement_source",
    "notes",
]

METRIC_SPECS = [
    ("pre_hr_bpm", "post_hr_bpm", "hr_diff_bpm", "hr_pct_change", "Heart rate (BPM)"),
    ("pre_eda_peaks_per_min", "post_eda_peaks_per_min", "eda_diff_peaks_per_min", "eda_pct_change", "EDA (peaks/min)"),
    ("pre_mental_load", "post_mental_load", "mental_load_diff", None, "Mental load (1-5)"),
    ("pre_perceived_pressure", "post_perceived_pressure", "perceived_pressure_diff", None, "Perceived pressure (1-5)"),
]


def load_sessions(path=None):
    """Load saved intervention sessions as a DataFrame, or an empty schema DataFrame if none exist yet."""
    path = DEFAULT_STORE_PATH if path is None else path
    if not os.path.exists(path):
        return pd.DataFrame(columns=SESSION_COLUMNS)
    df = pd.read_csv(path)
    for col in SESSION_COLUMNS:
        if col not in df.columns:
            df[col] = np.nan
    return df[SESSION_COLUMNS]


def build_session_record(
    participant_id,
    intervention_type,
    pre,
    post,
    session_duration_s,
    measurement_source,
    notes="",
    session_date=None,
):
    """Validate inputs, compute pre/post deltas, and return a structured session record dict."""
    if intervention_type not in PR.CONDITIONS:
        raise ValueError(f"Unknown intervention_type '{intervention_type}'. Expected one of {list(PR.CONDITIONS)}.")
    if float(session_duration_s) < 0:
        raise ValueError("session_duration_s cannot be negative.")
    allowed_sources = {"manual_entry", "uploaded_sensor_csv", "mixed_sensor_and_manual"}
    if measurement_source not in allowed_sources:
        raise ValueError(f"measurement_source must be one of {sorted(allowed_sources)}.")

    pid = PR.anonymize_participant_id(participant_id)
    PR.validate_measurements(pre["hr_bpm"], pre["eda_peaks_per_min"], pre["mental_load"], pre["perceived_pressure"])
    PR.validate_measurements(post["hr_bpm"], post["eda_peaks_per_min"], post["mental_load"], post["perceived_pressure"])

    deltas = PR.compute_pre_post_deltas(pre, post)
    return {
        "session_id": uuid.uuid4().hex[:10],
        "participant_id": pid,
        "intervention_type": intervention_type,
        "pre_hr_bpm": round(deltas["hr_bpm"]["pre"], 2),
        "post_hr_bpm": round(deltas["hr_bpm"]["post"], 2),
        "pre_eda_peaks_per_min": round(deltas["eda_peaks_per_min"]["pre"], 3),
        "post_eda_peaks_per_min": round(deltas["eda_peaks_per_min"]["post"], 3),
        "pre_mental_load": round(deltas["mental_load"]["pre"], 2),
        "post_mental_load": round(deltas["mental_load"]["post"], 2),
        "pre_perceived_pressure": round(deltas["perceived_pressure"]["pre"], 2),
        "post_perceived_pressure": round(deltas["perceived_pressure"]["post"], 2),
        "hr_diff_bpm": round(deltas["hr_bpm"]["diff"], 2),
        "hr_pct_change": round(deltas["hr_bpm"]["pct_change"], 2) if pd.notna(deltas["hr_bpm"]["pct_change"]) else np.nan,
        "eda_diff_peaks_per_min": round(deltas["eda_peaks_per_min"]["diff"], 3),
        "eda_pct_change": (
            round(deltas["eda_peaks_per_min"]["pct_change"], 2)
            if pd.notna(deltas["eda_peaks_per_min"]["pct_change"])
            else np.nan
        ),
        "mental_load_diff": round(deltas["mental_load"]["diff"], 2),
        "perceived_pressure_diff": round(deltas["perceived_pressure"]["diff"], 2),
        "session_date": session_date or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "session_duration_s": round(float(session_duration_s), 1),
        "measurement_source": measurement_source,
        "notes": str(notes).strip(),
    }


def save_session(record, path=None):
    """Append a validated session record to CSV and return the updated DataFrame."""
    path = DEFAULT_STORE_PATH if path is None else path
    df = load_sessions(path)
    new_row = pd.DataFrame([record], columns=SESSION_COLUMNS)
    out = pd.concat([df, new_row], ignore_index=True) if not df.empty else new_row
    out.to_csv(path, index=False)
    return out


def summarize_conditions(df, min_paired_n=config.INTERVENTION_MIN_PAIRED_N, seed=config.RANDOM_SEED):
    """
    Compute descriptive statistics (mean pre/post, mean difference, SD, % change) per condition
    and metric. Aggregates to participant level first so repeated sessions are not treated as independent.
    Computes bootstrap 95% CIs and exact Wilcoxon p-values ONLY when n_participants >= min_paired_n.
    """
    if df is None or df.empty:
        return pd.DataFrame()

    rng = np.random.default_rng(seed)
    rows = []
    for cond, sub in df.groupby("intervention_type", sort=False):
        n_sessions = len(sub)
        # Aggregate within participant before computing group summary
        p_means = sub.groupby("participant_id", sort=False).mean(numeric_only=True)
        n_participants = len(p_means)
        for pre_col, post_col, diff_col, pct_col, label in METRIC_SPECS:
            diffs = p_means[diff_col].dropna().values
            pre_vals = p_means[pre_col].dropna().values
            post_vals = p_means[post_col].dropna().values
            pct_vals = p_means[pct_col].dropna().values if pct_col else np.array([])
            sd_diff = float(np.std(diffs, ddof=1)) if len(diffs) >= 2 else np.nan

            row = {
                "condition": PR.CONDITIONS.get(cond, {}).get("short", cond),
                "intervention_type": cond,
                "metric": label,
                "n_sessions": int(n_sessions),
                "n_participants": int(n_participants),
                "mean_pre": round(float(np.mean(pre_vals)), 3) if len(pre_vals) else np.nan,
                "mean_post": round(float(np.mean(post_vals)), 3) if len(post_vals) else np.nan,
                "mean_diff": round(float(np.mean(diffs)), 3) if len(diffs) else np.nan,
                "sd_diff": round(sd_diff, 3) if pd.notna(sd_diff) else np.nan,
                "mean_pct_change": round(float(np.mean(pct_vals)), 2) if len(pct_vals) else np.nan,
                "ci_low": np.nan,
                "ci_high": np.nan,
                "d_z": np.nan,
                "wilcoxon_p": np.nan,
                "inferential_status": f"insufficient_data (need >= {min_paired_n} paired participants)",
            }
            if len(diffs) >= min_paired_n:
                s = stats_utils.summarize(diffs, rng, n_boot=config.N_BOOT)
                row.update(
                    ci_low=round(float(s["ci_low"]), 3),
                    ci_high=round(float(s["ci_high"]), 3),
                    d_z=round(float(s["d_z"]), 3) if pd.notna(s["d_z"]) else np.nan,
                    wilcoxon_p=round(float(s["wilcoxon_p"]), 4) if pd.notna(s["wilcoxon_p"]) else np.nan,
                    inferential_status="computed",
                )
            rows.append(row)
    return pd.DataFrame(rows)


def plot_pre_post_comparison(pre, post, title_suffix=""):
    """
    Create a dark-theme 3-panel pre-vs-post comparison figure matching `pressure.py` styling:
      1. Heart rate (BPM)
      2. Skin conductance EDA (peaks/min)
      3. Self-report ratings: Mental load & Perceived pressure (1-5)
    """
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.0), facecolor=P.BG)

    # Panel 1: Heart Rate
    ax = axes[0]
    ax.bar(["Pre", "Post"], [pre["hr_bpm"], post["hr_bpm"]], color=[P.CYAN, P.MINT], width=0.5)
    P._style(ax, f"Heart rate (BPM){title_suffix}", None, "BPM")
    for x, v in enumerate([pre["hr_bpm"], post["hr_bpm"]]):
        ax.text(x, v, f"{v:.1f}", ha="center", va="bottom", color="white", fontsize=9, fontweight="bold")
    ax.set_ylim(0, max(pre["hr_bpm"], post["hr_bpm"]) * 1.18 + 1)

    # Panel 2: Skin Conductance (EDA)
    ax = axes[1]
    ax.bar(["Pre", "Post"], [pre["eda_peaks_per_min"], post["eda_peaks_per_min"]], color=[P.PURPLE, P.MINT], width=0.5)
    P._style(ax, "Skin conductance (EDA peaks/min)", None, "peaks / min")
    for x, v in enumerate([pre["eda_peaks_per_min"], post["eda_peaks_per_min"]]):
        ax.text(x, v, f"{v:.2f}", ha="center", va="bottom", color="white", fontsize=9, fontweight="bold")
    ax.set_ylim(0, max(pre["eda_peaks_per_min"], post["eda_peaks_per_min"], 0.5) * 1.25 + 0.1)

    # Panel 3: Mental Load & Perceived Pressure (1-5)
    ax = axes[2]
    x = np.arange(2)
    w = 0.34
    pre_sr = [pre["mental_load"], pre["perceived_pressure"]]
    post_sr = [post["mental_load"], post["perceived_pressure"]]
    ax.bar(x - w / 2, pre_sr, width=w, color=P.WARN, label="Pre")
    ax.bar(x + w / 2, post_sr, width=w, color=P.MINT, label="Post")
    ax.set_xticks(x)
    ax.set_xticklabels(["Mental load", "Perceived pressure"])
    ax.set_ylim(0, 5.8)
    P._style(ax, "Self-report scales (1-5)", None, "rating (1-5)")
    for xi, (vp, vq) in enumerate(zip(pre_sr, post_sr)):
        ax.text(xi - w / 2, vp, f"{vp:.1f}", ha="center", va="bottom", color="white", fontsize=8, fontweight="bold")
        ax.text(xi + w / 2, vq, f"{vq:.1f}", ha="center", va="bottom", color="white", fontsize=8, fontweight="bold")
    ax.legend(facecolor=P.PANEL, edgecolor=P.GRID, labelcolor=P.TEXT, fontsize=8, loc="upper right")

    fig.tight_layout()
    return fig


def plot_condition_history(df):
    """Plot mean pre-vs-post changes across recorded conditions (for session history overview)."""
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.0), facecolor=P.BG)
    conds = list(df["intervention_type"].unique())
    labels = [PR.CONDITIONS.get(c, {}).get("short", c) for c in conds]
    p_means = df.groupby(["intervention_type", "participant_id"], as_index=False).mean(numeric_only=True)
    agg = p_means.groupby("intervention_type").mean(numeric_only=True).reindex(conds)

    # Left: Physiological deltas
    ax = axes[0]
    x = np.arange(len(conds))
    w = 0.34
    ax.bar(x - w / 2, agg["hr_diff_bpm"], width=w, color=P.CYAN, label="HR diff (BPM)")
    ax.bar(x + w / 2, agg["eda_diff_peaks_per_min"], width=w, color=P.PURPLE, label="EDA diff (peaks/min)")
    ax.axhline(0, color="white", linewidth=0.9, linestyle=":")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=12)
    P._style(ax, "Mean physiological change (Post - Pre)", None, "change")
    ax.legend(facecolor=P.PANEL, edgecolor=P.GRID, labelcolor=P.TEXT, fontsize=8)

    # Right: Self-report deltas
    ax = axes[1]
    ax.bar(x - w / 2, agg["mental_load_diff"], width=w, color=P.WARN, label="Mental load diff")
    ax.bar(x + w / 2, agg["perceived_pressure_diff"], width=w, color=P.MINT, label="Perceived pressure diff")
    ax.axhline(0, color="white", linewidth=0.9, linestyle=":")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=12)
    P._style(ax, "Mean self-report change (Post - Pre)", None, "scale change (1-5)")
    ax.legend(facecolor=P.PANEL, edgecolor=P.GRID, labelcolor=P.TEXT, fontsize=8)

    fig.tight_layout()
    return fig
