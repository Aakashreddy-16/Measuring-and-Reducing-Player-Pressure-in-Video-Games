"""
pressure.py - Day 2: the three pressure measures, computed on the Smerdov dataset.

  hr_pressure(df)            Prompt 2.1  heart rate change vs a baseline, in percent
  eda_pressure(df)           Prompt 2.2  skin-conductance peaks per minute ("stress jolts")
  self_report_pressure(rep)  Prompt 2.3  survey answers (mental_load is the closest proxy)

Everything here is a heuristic starting point, not a validated clinical measure.
"""
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.signal import find_peaks

import config

os.makedirs("plots", exist_ok=True)   # charts are saved here

# --- plot style that matches the dark slide deck ---
BG, PANEL, TEXT, GRID = "#0A0A0D", "#16161C", "#C3C8D1", "#2C2C36"
CYAN, MINT, WARN, PURPLE = "#00D4FF", "#6FCF97", "#F2994A", "#B983FF"


def _style(ax, title=None, xlabel=None, ylabel=None):
    ax.set_facecolor(PANEL)
    for s in ax.spines.values():
        s.set_color(GRID)
    ax.tick_params(colors=TEXT, labelsize=9)
    ax.set_axisbelow(True)
    ax.grid(color=GRID, linewidth=0.6, alpha=0.7)
    if title:
        ax.set_title(title, color="white", fontsize=11, loc="left")
    if xlabel:
        ax.set_xlabel(xlabel, color=TEXT, fontsize=9)
    if ylabel:
        ax.set_ylabel(ylabel, color=TEXT, fontsize=9)


# =====================================================================
# Prompt 2.1 - Heart-rate pressure
# =====================================================================
def hr_pressure(df, baseline_minutes=config.BASELINE_MINUTES):
    """
    HR_Pressure(%) = (HR - HR_baseline) / HR_baseline * 100

    How it works: the average heart rate over the first `baseline_minutes` of the match is
    taken as the player's "calm" level (HR_baseline). Every later second is then expressed as
    a percentage above (or below) that level. 0 % = same as the calm level; +10 % = heart
    beating 10 % faster than at the start.

    LIMITATION: the recordings start when the match starts, so the baseline is the first
    minutes of play, not true rest before the match. If a player is already tense at the start,
    the baseline is already raised and later pressure looks smaller than it really is.

    Returns a DataFrame with columns: time, heart_rate, hr_baseline, hr_pressure_pct
    """
    out = df[["time", "heart_rate"]].copy()
    base = out.loc[out["time"] < baseline_minutes * 60, "heart_rate"].mean()
    out["hr_baseline"] = base
    out["hr_pressure_pct"] = (out["heart_rate"] - base) / base * 100
    return out


def top_pressure_moments(hp, n=3, smooth_s=15, min_separation_s=90, after_s=config.BASELINE_MINUTES * 60):
    """Find the n highest, well-separated pressure moments (on a smoothed curve), only AFTER the
    baseline window (first `after_s` seconds), since the baseline itself defines 0 %."""
    after = hp[hp["time"] >= after_s].copy()
    sm = after["hr_pressure_pct"].rolling(smooth_s, center=True, min_periods=1).mean().values
    peaks, _ = find_peaks(sm, distance=min_separation_s)
    if len(peaks) == 0:
        return []
    best = peaks[np.argsort(sm[peaks])[::-1][:n]]
    return sorted([(float(after["time"].iloc[i]), float(sm[i])) for i in best])


def plot_hr_pressure(hp, ax, title="", color=CYAN, baseline_minutes=config.BASELINE_MINUTES):
    """Plot heart rate over time with the baseline period shaded and top pressure moments marked."""
    ax.plot(hp["time"] / 60, hp["heart_rate"], color=color, linewidth=1.4)
    ax.axhline(hp["hr_baseline"].iloc[0], color=MINT, linestyle="--", linewidth=1, label="baseline (first %d min)" % baseline_minutes)
    ax.axvspan(0, baseline_minutes, color=MINT, alpha=0.08)
    for t, v in top_pressure_moments(hp):
        ax.axvline(t / 60, color=WARN, linestyle=":", linewidth=1.2)
        ax.annotate(f"+{v:.0f}%", (t / 60, hp.loc[hp['time'] == t, 'heart_rate'].values[0]),
                    color=WARN, fontsize=9, ha="center", xytext=(0, 8), textcoords="offset points", fontweight="bold")
    _style(ax, title, "match time (min)", "heart rate (bpm)")
    ax.legend(facecolor=PANEL, edgecolor=GRID, labelcolor=TEXT, fontsize=8, loc="lower right")


EVENT_STYLE = {"kills": (MINT, "^", "kill"), "deaths": ("#FF6B6B", "v", "death"), "assists": (CYAN, "o", "assist")}


def add_event_markers(ax, events, kinds=("kills", "deaths", "assists")):
    """Mark the player's own kills, deaths and assists along the bottom edge of a plot (x = minutes)."""
    for k in kinds:
        t = np.asarray(events.get(k, []), float)
        if len(t) == 0:
            continue
        color, marker, label = EVENT_STYLE[k]
        ax.plot(t / 60, np.full(len(t), 0.025), linestyle="", marker=marker, color=color, markersize=6,
                transform=ax.get_xaxis_transform(), clip_on=False, label=f"{label} ({len(t)})")
    ax.legend(facecolor=PANEL, edgecolor=GRID, labelcolor=TEXT, fontsize=7, loc="upper right", ncol=2)


def plot_gold_gap(gold, ax):
    """Team gold lead of the participants over time. Near zero = an even game; far from zero = a lopsided one."""
    lead = gold["lead"] / 1000
    t = gold["time"] / 60
    ax.plot(t, lead, color=WARN, linewidth=1.6)
    ax.fill_between(t, lead, 0, where=lead >= 0, color=MINT, alpha=0.25)
    ax.fill_between(t, lead, 0, where=lead < 0, color="#FF6B6B", alpha=0.25)
    ax.axhline(0, color="white", linewidth=1, linestyle=":")
    _style(ax, "Team gold lead (participants minus opponents)", "match time (min)", "gold (thousands)")


# =====================================================================
# Prompt 2.2 - Skin-conductance ("stress jolt") pressure
# =====================================================================
# --- Parameters: change these to tune the detector ---------------------------------
SMOOTH_S = config.EDA_SMOOTH_S                # rolling-mean window in seconds
PROMINENCE_FRAC = config.EDA_PROMINENCE_FRAC  # a peak must stand out by >= 3 % of the median conductance
MIN_DISTANCE_S = config.EDA_MIN_DISTANCE_S    # two peaks closer than this are merged into one
# -------------------------------------------------------------------------------------


def eda_pressure(df, smooth_s=SMOOTH_S, prominence_frac=PROMINENCE_FRAC, min_distance_s=MIN_DISTANCE_S):
    """
    EDA_Pressure = number of skin-conductance peaks per minute.

    How it works: sweat makes skin conduct slightly better, so a sudden rise in conductance is a
    small "stress jolt". We (1) smooth the signal a little, (2) find local peaks with
    scipy.signal.find_peaks, (3) keep only peaks that stand out clearly, (4) divide the count by
    the match length in minutes.

    Why these defaults (checked on the real data):
      * smooth_s = 5: the dataset is already smoothed (1-second moving average) and sampled at
        1 Hz. Skin responses take a few seconds to rise and fall, so a 5-second window removes
        leftover jitter without erasing them.
      * prominence_frac = 0.03: across all 9,903 candidate peaks in the dataset the median peak is
        only 0.6 % of the signal level (i.e. noise). A 3 % cut keeps about a quarter of
        candidates and drops the tiny wiggles. The threshold is RELATIVE to each player-match's
        own level because raw GSR differs a lot between people (14,600 to 115,000 Ohm).
      * min_distance_s = 5: one response should not be counted twice.
      These are judgement calls, not validated cut-offs. Use sensitivity_check() to see
      whether conclusions depend on them.

    Conductance (1e6 / resistance) is used, so higher = more aroused.
    Returns dict: peaks_per_min, n_peaks, peak_times, time, smoothed
    """
    c = df["conductance"]
    sm = c.rolling(int(smooth_s), center=True, min_periods=1).mean()
    prominence = prominence_frac * float(np.median(c))
    idx, _ = find_peaks(sm.values, prominence=prominence, distance=int(min_distance_s))
    minutes = (df["time"].iloc[-1] - df["time"].iloc[0]) / 60
    return {
        "peaks_per_min": len(idx) / minutes if minutes > 0 else np.nan,
        "n_peaks": int(len(idx)),
        "peak_times": df["time"].iloc[idx].values,
        "time": df["time"].values,
        "smoothed": sm.values,
    }


def plot_eda(res, ax, title="", color=PURPLE):
    ax.plot(res["time"] / 60, res["smoothed"], color=color, linewidth=1.2)
    pk = np.isin(res["time"], res["peak_times"])
    ax.scatter(res["time"][pk] / 60, res["smoothed"][pk], color=WARN, s=18, zorder=3, label=f"{res['n_peaks']} peaks ({res['peaks_per_min']:.1f}/min)")
    _style(ax, title, "match time (min)", "skin conductance (approx. uS)")
    ax.legend(facecolor=PANEL, edgecolor=GRID, labelcolor=TEXT, fontsize=8, loc="upper left")


def sensitivity_check(df_list, fracs=(0.01, 0.03, 0.05)):
    """Peaks/min for several thresholds, so you can see how much the choice matters."""
    return {f: np.mean([eda_pressure(d, prominence_frac=f)["peaks_per_min"] for d in df_list]) for f in fracs}


# =====================================================================
# Prompt 2.3 - Self-report
# =====================================================================
def self_report_pressure(report):
    """
    The survey (player_report.json) has: role, performance_evaluation (1-5, own performance),
    performance_evaluation_teammates (1-5), mental_load (1-5), sensing_system_disturbance.

    NO question asks directly about pressure or stress. The closest is `mental_load`
    (1 = very low, 5 = very high), so it is used as a PROXY for felt pressure. High mental load
    can also come from a complex or busy game, not only from pressure, so this is imperfect.

    Returns dict with: mental_load, performance_self, performance_teammates
    """
    if report is None:
        return {"mental_load": np.nan, "performance_self": np.nan, "performance_teammates": np.nan}
    return {
        "mental_load": report.get("mental_load", np.nan),
        "performance_self": report.get("performance_evaluation", np.nan),
        "performance_teammates": report.get("performance_evaluation_teammates", np.nan),
    }
