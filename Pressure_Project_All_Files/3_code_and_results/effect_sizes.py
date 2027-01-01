"""
effect_sizes.py - effect sizes, confidence intervals and robustness checks for the main pilot result.

Main question: is heart rate (relative to the player's own resting level) higher against real,
matchmade opponents than against bots, within the same player?

Unit of analysis = player (n = 10). Each player's matches are averaged within each condition, then
the difference (real - bots) is taken per player. CIs are percentile bootstrap intervals over players.
Run after analysis_day2.py and analysis_day4.py.
"""
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.power import TTestPower

import config
import loader
import pressure as P
import stats_utils

rng = np.random.default_rng(config.RANDOM_SEED)
N_BOOT = config.N_BOOT
pt = pd.read_csv("performance_table.csv")
idx = pd.read_csv("player_match_index.csv")
usable = {(r.match, r.player): r.hr_usable for r in idx.itertuples()}


def summarize(diff):
    return stats_utils.summarize(diff, rng, N_BOOT)


def paired_diff(df, col):
    pm = df.groupby(["player_uid", "opponent_type"])[col].mean().unstack("opponent_type").dropna()
    return (pm["real"] - pm["bots"]).rename(col)


# ------------------------------------------------------------------ 1. headline effect sizes
primary = []
for col, label in [("hr_vs_rest_12", "Heart rate vs own rest level (%, first 12 min)"),
                   ("eda_peaks_12", "EDA peaks per minute (first 12 min)"),
                   ("mental_load", "Mental load (survey 1-5, whole match)")]:
    primary.append({"measure": label, **summarize(paired_diff(pt, col))})
prim = pd.DataFrame(primary)
prim.round(3).to_csv("effect_sizes.csv", index=False)
pd.set_option("display.width", 200)
print("=== Headline effects: real minus bots, per-player differences (bootstrap 95% CI) ===")
print(prim.round(2).to_string(index=False))

# ------------------------------------------------------------------ 2. robustness of the heart-rate effect
hr = {k: loader.load_player_hr(*k) for k, ok in usable.items() if ok}
uid = {(r.match, r.player): r.player_uid for r in pt.itertuples()}
cond = {(r.match, r.player): r.opponent_type for r in pt.itertuples()}
team = {(r.match, r.player): r.team for r in pt.itertuples()}


def hr_variant(rest_pct=5, t0=0, t1=720, stat="mean", relative=True):
    """Per-player real-minus-bots difference for one analysis choice."""
    by_player = {}
    for k, df in hr.items():
        by_player.setdefault(uid[k], []).append(df["heart_rate"].values)
    rest = {u: np.percentile(np.concatenate(v), rest_pct) for u, v in by_player.items()}
    rows = []
    for k, df in hr.items():
        if df["time"].iloc[-1] < t1 - 10:
            continue
        w = df[(df["time"] >= t0) & (df["time"] < t1)]["heart_rate"]
        v = getattr(w, stat)()
        rows.append(dict(player_uid=uid[k], opponent_type=cond[k], team=team[k],
                         value=(v - rest[uid[k]]) / rest[uid[k]] * 100 if relative else v))
    return pd.DataFrame(rows)


def diff_of(df):
    pm = df.groupby(["player_uid", "opponent_type"]).value.mean().unstack().dropna()
    return pm["real"] - pm["bots"]


variants = [
    ("PRIMARY: rest = 5th percentile, first 12 min, mean", dict()),
    ("Rest = 10th percentile", dict(rest_pct=10)),
    ("Rest = 20th percentile", dict(rest_pct=20)),
    ("First 10 minutes only", dict(t1=600)),
    ("First 8 minutes only", dict(t1=480)),
    ("Minutes 4 to 12 only (after the old baseline)", dict(t0=240)),
    ("Median instead of mean heart rate", dict(stat="median")),
    ("Raw mean heart rate in bpm (no rest level used)", dict(relative=False)),
]
rob = []
for label, kw in variants:
    rob.append({"variant": label, "unit": "bpm" if kw.get("relative") is False else "pct points",
                **summarize(diff_of(hr_variant(**kw)))})

base = hr_variant()
for t in ("pros", "amateurs"):
    d = diff_of(base[base.team == t])
    rob.append({"variant": f"{t} only (5 players)", "unit": "pct points", **summarize(d)})

full = diff_of(base)
loo = [full.drop(u).mean() for u in full.index]
print("\n=== Robustness of the heart-rate effect (percentage points unless stated) ===")
rob_df = pd.DataFrame(rob)
print(rob_df.round(2).to_string(index=False))
print(f"\nLeave-one-player-out: mean difference ranges {min(loo):.2f} to {max(loo):.2f} "
      f"(all 10 omissions positive: {all(x > 0 for x in loo)}); players with a positive difference: {int((full > 0).sum())}/10")

mm = pd.read_csv("mixed_models.csv")
m = mm[(mm.outcome == "hr_vs_rest_12") & (mm.model == "real vs bots")].iloc[0]
rob_df.loc[len(rob_df)] = dict(variant="Mixed model, all 89 matches (controls for communication)", unit="pct points", n_players=10,
                               mean_diff=m.coef, ci_low=m.ci_low, ci_high=m.ci_high, d_z=np.nan, players_up=np.nan, wilcoxon_p=m.p)
rob_df.round(3).to_csv("robustness.csv", index=False)
print(f"Mixed model (for transparency): {m.coef:.2f} pp, 95% CI {m.ci_low:.2f} to {m.ci_high:.2f}, p = {m.p:.3f}"
      " (wider than the bootstrap because it weights individual matches and uses a model-based interval)")

# ------------------------------------------------------------------ 2b. do the three measures agree with each other?
cols = ["hr_vs_rest_12", "eda_peaks_12", "mental_load"]
dd = pt.copy()
for c in cols:       # remove differences between players and conditions, keep match-to-match variation
    dd[c] = dd[c] - dd.groupby(["player_uid", "opponent_type"])[c].transform("mean")
agree = []
for a, b in [("hr_vs_rest_12", "eda_peaks_12"), ("hr_vs_rest_12", "mental_load"), ("eda_peaks_12", "mental_load")]:
    s2 = dd[[a, b]].dropna()
    rho, p = stats.spearmanr(s2[a], s2[b])
    agree.append(dict(measure_a=a, measure_b=b, spearman_rho=rho, p=p, n=len(s2)))
agree = pd.DataFrame(agree)
agree.round(3).to_csv("measure_agreement.csv", index=False)
print("\n=== Do the three measures agree? (within player and condition, match-to-match) ===")
print(agree.round(3).to_string(index=False))

# ------------------------------------------------------------------ 3. sample size for new data
dz = prim.loc[0, "d_z"]
boots_dz = []
for _ in range(5000):
    s = rng.choice(full.values, len(full))
    if s.std(ddof=1) > 0:
        boots_dz.append(s.mean() / s.std(ddof=1))
dz_low = np.percentile(boots_dz, 2.5)
rows = []
for label, d in [("pilot estimate", dz), ("lower end of pilot 95% CI", dz_low), ("half the pilot estimate", dz / 2),
                 ("moderate effect (0.5)", 0.5)]:
    n = TTestPower().solve_power(effect_size=d, power=0.8, alpha=0.05)
    rows.append(dict(assumption=label, d_z=round(d, 2), players_needed_80pct_power=int(np.ceil(n)),
                     with_5pct_for_wilcoxon=int(np.ceil(n * 1.05))))
ss = pd.DataFrame(rows)
ss.to_csv("sample_size.csv", index=False)
print("\n=== Players needed (paired design, alpha = 0.05, 80% power) ===")
print(ss.to_string(index=False))

# ------------------------------------------------------------------ 4. charts
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

fig, axes = plt.subplots(1, 3, figsize=(12.5, 4.2), facecolor=P.BG)
panels = [("mental_load", "Mental load (survey 1-5)"), ("hr_vs_rest_12", "Heart rate vs own rest level % (first 12 min)"),
          ("eda_peaks_12", "EDA peaks per minute (first 12 min)")]
col_to_row = {"hr_vs_rest_12": prim.iloc[0], "eda_peaks_12": prim.iloc[1], "mental_load": prim.iloc[2]}
for ax, (col, title) in zip(axes, panels):
    row = col_to_row[col]          # look up THIS panel's own statistics (not by position)
    pm = pt.groupby(["player_uid", "opponent_type"])[col].mean().unstack().dropna()
    for u, r in pm.iterrows():
        ax.plot([0, 1], [r["bots"], r["real"]], color=P.CYAN if u.startswith("pros") else P.PURPLE, marker="o", linewidth=1.2)
    ax.set_xticks([0, 1]); ax.set_xticklabels(["vs bots", "vs real"]); ax.set_xlim(-0.25, 1.25)
    P._style(ax, title)
    ax.set_xlabel(f"mean diff {row.mean_diff:+.2f}  (95% CI {row.ci_low:+.2f} to {row.ci_high:+.2f})\n"
                  f"{int(row.players_up)} of {int(row.n_players)} players higher vs real", color=P.TEXT, fontsize=9)
axes[0].plot([], [], color=P.CYAN, label="pro"); axes[0].plot([], [], color=P.PURPLE, label="amateur")
axes[0].legend(facecolor=P.PANEL, edgecolor=P.GRID, labelcolor=P.TEXT, fontsize=8, loc="upper left")
fig.tight_layout()
fig.savefig("plots/paired_core.png", dpi=130, facecolor=P.BG)

pp = rob_df[rob_df.unit == "pct points"].reset_index(drop=True)
fig, ax = plt.subplots(figsize=(9, 5), facecolor=P.BG)
ys = np.arange(len(pp))[::-1]
ax.errorbar(pp.mean_diff, ys, xerr=[pp.mean_diff - pp.ci_low, pp.ci_high - pp.mean_diff], fmt="o", color=P.WARN,
            ecolor=P.TEXT, capsize=3, linewidth=1.2)
ax.axvline(0, color="white", linestyle=":", linewidth=1)
short = {"PRIMARY: rest = 5th percentile, first 12 min, mean": "Primary (rest 5th pct, first 12 min)",
         "Mixed model, all 89 matches (controls for communication)": "Mixed model, all 89 matches"}
ax.set_yticks(ys); ax.set_yticklabels([short.get(v, v) for v in pp.variant], fontsize=8)
P._style(ax, "Heart-rate difference, real minus bots, under different analysis choices", "percentage points (95% CI)")
fig.tight_layout()
fig.savefig("plots/robustness_forest.png", dpi=130, facecolor=P.BG)
print("\nSaved: effect_sizes.csv, robustness.csv, sample_size.csv, plots/paired_core.png, plots/robustness_forest.png")
