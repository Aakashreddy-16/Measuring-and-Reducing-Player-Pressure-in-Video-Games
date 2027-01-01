"""
analysis_day2.py - Prompts 2.3 and 2.4.

Builds one row per player-match with all pressure measures, then compares
bots (weak opponent) vs real matchmade opponents (similar skill) and pros vs amateurs.

NOTE on Prompt 2.4: each match in this dataset has only ONE team playing (see meta_info.json:
"team"), so "pro vs amateur inside one match" does not exist. Teams are compared across matches
instead, and the more important comparison for the project is bots vs real opponents.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

import config
import loader
import pressure as P

BASELINE_MIN = config.BASELINE_MINUTES

# ------------------------------------------------------------------ 1. build the table
idx = loader.build_index()
rows = []
for r in idx.itertuples():
    m, p = int(r.match), int(r.player)
    d = {"match": m, "player": p, "team": r.team, "opponent_type": r.opponent_type,
         "communication": r.communication, "result": r.result, "won": r.won,
         "match_duration_min": r.match_duration_s / 60, "rank_percentile": r.rank_percentile}

    # heart rate (usable files only)
    hr_raw = loader.load_player_hr(m, p) if r.hr_usable else None
    if hr_raw is not None:
        hp = P.hr_pressure(hr_raw, BASELINE_MIN)
        post = hp[hp["time"] >= BASELINE_MIN * 60]
        d.update(hr_baseline=hp["hr_baseline"].iloc[0], hr_mean_post=post["heart_rate"].mean(),
                 hr_pressure_mean=post["hr_pressure_pct"].mean(),
                 hr_pressure_p95=post["hr_pressure_pct"].quantile(0.95))

    # skin conductance (all files)
    g = loader.load_player_gsr(m, p)
    if g is not None:
        d["eda_peaks_per_min"] = P.eda_pressure(g)["peaks_per_min"]
        d["eda_peaks_1pct"] = P.eda_pressure(g, prominence_frac=0.01)["peaks_per_min"]
        d["eda_peaks_5pct"] = P.eda_pressure(g, prominence_frac=0.05)["peaks_per_min"]

    # survey
    d.update(P.self_report_pressure(loader.load_player_report(m, p)))
    rows.append(d)

tab = pd.DataFrame(rows)

# Alternative HR measure: mean HR (after baseline) relative to the player's OWN resting level,
# defined as the 5th percentile of all that player's usable heart-rate data in every match.
rest = {}
for (team, p), grp in tab[tab.hr_mean_post.notna()].groupby(["team", "player"]):
    vals = []
    for r in grp.itertuples():
        vals.append(loader.load_player_hr(int(r.match), int(r.player))["heart_rate"].values)
    rest[(team, p)] = np.percentile(np.concatenate(vals), 5)
tab["hr_rest_player"] = [rest.get((t, p), np.nan) for t, p in zip(tab.team, tab.player)]
tab["hr_vs_player_rest_pct"] = (tab.hr_mean_post - tab.hr_rest_player) / tab.hr_rest_player * 100
tab.to_csv("pressure_table.csv", index=False)
print(f"Table: {len(tab)} player-matches | HR measured: {tab.hr_pressure_mean.notna().sum()} | "
      f"GSR: {tab.eda_peaks_per_min.notna().sum()} | survey: {tab.mental_load.notna().sum()}\n")

# ------------------------------------------------------------------ 2. paired comparison
METRICS = [
    ("mental_load", "Mental load (survey, 1-5)"),
    ("eda_peaks_per_min", "EDA peaks/min (3% threshold)"),
    ("eda_peaks_1pct", "EDA peaks/min (1% threshold)"),
    ("eda_peaks_5pct", "EDA peaks/min (5% threshold)"),
    ("hr_pressure_mean", "HR_Pressure % (first-4-min baseline)"),
    ("hr_vs_player_rest_pct", "HR vs player's own rest level %"),
    ("hr_mean_post", "Mean HR after baseline (bpm)"),
    ("hr_baseline", "HR baseline, first 4 min (bpm)"),
    ("performance_self", "Self-rated performance (1-5)"),
    ("match_duration_min", "Match duration (min)"),
]


def paired(metric):
    """Average each player's matches within each condition, then compare real - bots per player."""
    pm = tab.groupby(["team", "player", "opponent_type"])[metric].mean().unstack("opponent_type").dropna()
    diff = pm["real"] - pm["bots"]
    n = len(diff)
    try:
        pval = stats.wilcoxon(diff, method="exact").pvalue if n >= 5 and (diff != 0).any() else np.nan
    except Exception:
        pval = np.nan
    return pm, {"n_players": n, "bots": pm["bots"].mean(), "real": pm["real"].mean(),
                "mean_diff": diff.mean(), "players_up": int((diff > 0).sum()), "wilcoxon_p": pval}


print("=== Real opponents minus bots, compared WITHIN each player (unit of analysis = player) ===")
summary = []
for col, label in METRICS:
    _, s = paired(col)
    summary.append({"metric": label, **s})
summ = pd.DataFrame(summary)
pd.set_option("display.width", 200)
print(summ.round(3).to_string(index=False))
summ.round(4).to_csv("paired_comparison.csv", index=False)

print("\n=== Team differences against REAL opponents (player means; 5 pros vs 5 amateurs) ===")
for col in ["mental_load", "eda_peaks_per_min", "hr_pressure_mean", "hr_vs_player_rest_pct"]:
    pmr = tab[tab.opponent_type == "real"].groupby(["team", "player"])[col].mean().reset_index()
    a, b = pmr[pmr.team == "amateurs"][col].dropna(), pmr[pmr.team == "pros"][col].dropna()
    u = stats.mannwhitneyu(a, b, alternative="two-sided").pvalue if len(a) >= 3 and len(b) >= 3 else np.nan
    print(f"{col:24} amateurs {a.mean():7.2f} (n={len(a)}) | pros {b.mean():7.2f} (n={len(b)}) | Mann-Whitney p = {u:.3f}")

# ------------------------------------------------------------------ 3. charts
# (a) every player in one match
full = tab[tab.hr_pressure_mean.notna()].groupby("match").size()
cand = [m for m in full[full == 5].index if tab[tab.match == m].opponent_type.iloc[0] == "real"]
show = cand[0] if cand else full.index[0]
sub = tab[tab.match == show].sort_values("player")
team = sub.team.iloc[0]
fig, axes = plt.subplots(1, 3, figsize=(12, 4), facecolor=P.BG)
for ax, col, title, color in zip(axes, ["hr_pressure_mean", "eda_peaks_per_min", "mental_load"],
                                 ["HR_Pressure % (after baseline)", "EDA peaks per minute", "Mental load (survey 1-5)"],
                                 [P.CYAN, P.PURPLE, P.WARN]):
    ax.bar([f"P{p}" for p in sub.player], sub[col], color=color, width=0.6)
    P._style(ax, title)
    ax.set_xlabel(f"player ({team} team, match {show}, vs {sub.opponent_type.iloc[0]})", color=P.TEXT, fontsize=9)
fig.tight_layout()
fig.savefig("plots/match_players_bar.png", dpi=130, facecolor=P.BG)

# (b) team x opponent type grouped bars, player means with individual dots
panels = [("mental_load", "Mental load (survey 1-5)"), ("eda_peaks_per_min", "EDA peaks per minute"),
          ("hr_pressure_mean", "HR_Pressure % (first-4-min baseline)"), ("hr_vs_player_rest_pct", "HR vs player's own rest level %")]
fig, axes = plt.subplots(1, 4, figsize=(15, 4.2), facecolor=P.BG)
colors = {"bots": P.MINT, "real": P.WARN}
for ax, (col, title) in zip(axes, panels):
    pm = tab.groupby(["team", "player", "opponent_type"])[col].mean().reset_index()
    for ti, tm in enumerate(["amateurs", "pros"]):
        for oi, ot in enumerate(["bots", "real"]):
            vals = pm[(pm.team == tm) & (pm.opponent_type == ot)][col].dropna()
            x = ti + (oi - 0.5) * 0.38
            ax.bar(x, vals.mean(), width=0.34, color=colors[ot], alpha=0.85, label=ot if ti == 0 else None)
            ax.scatter(np.full(len(vals), x) + np.linspace(-0.06, 0.06, len(vals)), vals, color="white", s=14, zorder=3)
    ax.set_xticks([0, 1]); ax.set_xticklabels(["amateurs", "pros"])
    P._style(ax, title)
axes[0].legend(title="opponent", facecolor=P.PANEL, edgecolor=P.GRID, labelcolor=P.TEXT, title_fontsize=8, fontsize=8)
fig.tight_layout()
fig.savefig("plots/condition_comparison.png", dpi=130, facecolor=P.BG)

# (c) each player's change from bots to real (paired lines)
fig, axes = plt.subplots(1, 3, figsize=(12, 4), facecolor=P.BG)
for ax, (col, title) in zip(axes, [("mental_load", "Mental load (survey 1-5)"), ("eda_peaks_per_min", "EDA peaks per minute"),
                                  ("hr_vs_player_rest_pct", "HR vs player's own rest level %")]):
    pm, _ = paired(col)
    for (tm, p), r in pm.iterrows():
        ax.plot([0, 1], [r["bots"], r["real"]], color=P.CYAN if tm == "pros" else P.PURPLE, marker="o", linewidth=1.2, alpha=0.9)
    ax.set_xticks([0, 1]); ax.set_xticklabels(["vs bots", "vs real"])
    P._style(ax, title)
axes[0].plot([], [], color=P.CYAN, label="pro players"); axes[0].plot([], [], color=P.PURPLE, label="amateur players")
axes[0].legend(facecolor=P.PANEL, edgecolor=P.GRID, labelcolor=P.TEXT, fontsize=8)
fig.tight_layout()
fig.savefig("plots/paired_players.png", dpi=130, facecolor=P.BG)
print("\nSaved: pressure_table.csv, paired_comparison.csv, plots/*.png")
