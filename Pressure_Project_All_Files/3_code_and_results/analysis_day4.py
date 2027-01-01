"""
analysis_day4.py - Day 4: a stronger analysis using replay.json.

1. Objective in-game performance (kills, deaths, assists, gold, minions) from replay.json
2. Equal-length windows (first 12 min of every match) to remove the match-length confound
3. Does physiology relate to performance WITHIN a condition?
4. Event-locked physiology: heart rate and skin conductance around own deaths and kills
5. "How close is the game?" (team gold gap) vs heart rate, per minute
6. Mixed-effects models (player as a random effect)

Facts checked before writing this (see README):
  * replay player_0..4 are always the sensor-wearing participants (teams.participants);
    teamId is 100 in 19 matches and 200 in 3, so team id is never assumed.
  * replay and sensor clocks both start at 0 and end within seconds of match_duration.
  * Mapping check: self-rated performance vs KDA correlates 0.71 with this mapping versus
    0.53 on average for random within-match mappings (moderate support, not proof).
"""
import json
import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

import config
import loader
import pressure as P

WINDOW_S = config.WINDOW_S                  # shortest match is 725 s, so the first 12 minutes exist in every match
PRE, POST = config.EVENT_PRE_S, config.EVENT_POST_S
CLOSENESS_FROM_MIN = config.CLOSENESS_FROM_MIN

tab = pd.read_csv("pressure_table.csv")      # from Day 2 (contains each player's resting HR level)
idx = pd.read_csv("player_match_index.csv")
usable = {(r.match, r.player): r.hr_usable for r in idx.itertuples()}
_replay = {}


def replay(m):
    if m not in _replay:
        with open(f"{loader.MATCHES_DIR}/match_{m}/replay.json") as f:
            _replay[m] = json.load(f)
    return _replay[m]


def at_time(tl, t):
    """Timeline row closest to time t (rows are one per minute)."""
    return min(tl, key=lambda r: abs(r["timestamp"] - t))


# =====================================================================
# 1 + 2. Build the player-match table with objective performance and 12-minute-window physiology
# =====================================================================
rows = []
for r in tab.itertuples():
    m, p = int(r.match), int(r.player)
    pl = replay(m)[f"player_{p}"]
    st, tl = pl["stats"], pl["timelineStats"]
    minutes = r.match_duration_min
    k12 = sum(t <= WINDOW_S for t in pl["killTimes"])
    d12 = sum(t <= WINDOW_S for t in pl["deathTimes"])
    a12 = sum(t <= WINDOW_S for t in pl["assistTimes"])
    row12 = at_time(tl, WINDOW_S)
    d = dict(match=m, player=p, player_uid=f"{r.team}_{p}", team=r.team, opponent_type=r.opponent_type,
             opp_real=int(r.opponent_type == "real"), communication=r.communication, won=r.won,
             match_duration_min=minutes, mental_load=r.mental_load, performance_self=r.performance_self,
             kills=st["kills"], deaths=st["deaths"], assists=st["assists"],
             kda=(st["kills"] + st["assists"]) / max(st["deaths"], 1),
             gold_per_min=st["goldEarned"] / minutes, dmg_per_min=st["totalDamageDealtToChampions"] / minutes,
             kills_12=k12, deaths_12=d12, assists_12=a12, kda_12=(k12 + a12) / max(d12, 1),
             gold_12=row12["totalGold"], cs_12=row12["minionsKilled"] + row12["jungleMinionsKilled"])

    # physiology restricted to the first 12 minutes
    hr = loader.load_player_hr(m, p) if usable[(m, p)] else None
    if hr is not None and hr["time"].iloc[-1] >= WINDOW_S - 10 and pd.notna(r.hr_rest_player):
        w = hr[hr["time"] < WINDOW_S]
        d["hr_vs_rest_12"] = (w["heart_rate"].mean() - r.hr_rest_player) / r.hr_rest_player * 100
    g = loader.load_player_gsr(m, p)
    if g is not None:
        d["eda_peaks_12"] = P.eda_pressure(g[g["time"] < WINDOW_S].reset_index(drop=True))["peaks_per_min"]
    rows.append(d)

pt = pd.DataFrame(rows)
pt.to_csv("performance_table.csv", index=False)
print(f"Player-match table: {len(pt)} rows | 12-min HR available: {pt.hr_vs_rest_12.notna().sum()} "
      f"| 12-min EDA: {pt.eda_peaks_12.notna().sum()}\n")


def paired(metric, data=pt):
    """Average each player's matches per condition, then compare real - bots within player."""
    pm = data.groupby(["player_uid", "opponent_type"])[metric].mean().unstack("opponent_type").dropna()
    diff = pm["real"] - pm["bots"]
    pval = np.nan
    if len(diff) >= 5 and (diff != 0).any():
        try:
            pval = stats.wilcoxon(diff, method="exact").pvalue
        except Exception:
            pass
    return pm, dict(n_players=len(diff), bots=pm["bots"].mean(), real=pm["real"].mean(), mean_diff=diff.mean(),
                    players_up=int((diff > 0).sum()), wilcoxon_p=pval)


METRICS = [
    ("hr_vs_rest_12", "HR vs own rest level %  (first 12 min)"),
    ("eda_peaks_12", "EDA peaks/min  (first 12 min)"),
    ("mental_load", "Mental load 1-5  (survey, whole match)"),
    ("kills_12", "Kills  (first 12 min)"),
    ("deaths_12", "Deaths  (first 12 min)"),
    ("kda_12", "KDA  (first 12 min)"),
    ("gold_12", "Gold at 12 min"),
    ("cs_12", "Minions killed at 12 min"),
    ("gold_per_min", "Gold per minute  (whole match)"),
    ("kda", "KDA  (whole match)"),
    ("performance_self", "Self-rated performance 1-5"),
]
print("=== (2) Real opponents minus bots, same-length 12-minute window, compared within each player ===")
summ = pd.DataFrame([{"metric": lab, **paired(col)[1]} for col, lab in METRICS])
pd.set_option("display.width", 220)
print(summ.round(3).to_string(index=False))
summ.round(4).to_csv("window12_comparison.csv", index=False)

# =====================================================================
# 3. Within-condition link between physiology and performance (exploratory)
# =====================================================================
print("\n=== (3) Within each player and condition: do matches with higher arousal go worse? (exploratory) ===")
dm = pt.copy()
for c in ["hr_vs_rest_12", "eda_peaks_12", "gold_12", "cs_12", "kda_12", "deaths_12", "performance_self"]:
    dm[c + "_c"] = dm[c] - dm.groupby(["player_uid", "opponent_type"])[c].transform("mean")
for phys in ["hr_vs_rest_12", "eda_peaks_12"]:
    for perf in ["gold_12", "cs_12", "kda_12", "deaths_12", "performance_self"]:
        for label, sub in [("all", dm), ("real only", dm[dm.opponent_type == "real"])]:
            s = sub[[phys + "_c", perf + "_c"]].dropna()
            rho, pv = stats.spearmanr(s[phys + "_c"], s[perf + "_c"])
            print(f"  {phys:14} vs {perf:17} [{label:9}] rho = {rho:+.2f}  p = {pv:.3f}  n = {len(s)}")

# =====================================================================
# 4. Event-locked physiology around own deaths and kills
# =====================================================================
offs = np.arange(-PRE, POST + 1)


def event_matrix(t_sig, v_sig, event_times, relative):
    out = []
    for t in event_times:
        if t - PRE < t_sig[0] or t + POST > t_sig[-1]:
            continue
        v = np.interp(t + offs, t_sig, v_sig)
        pre = v[(offs >= -PRE) & (offs <= -5)].mean()
        out.append((v / pre - 1) * 100 if relative else v - pre)
    return np.array(out)


ev = {}  # (signal, event, uid, condition) -> list of per-match mean responses
n_events = {}
for r in pt.itertuples():
    m, p = int(r.match), int(r.player)
    pl = replay(m)[f"player_{p}"]
    hr = loader.load_player_hr(m, p) if usable[(m, p)] else None
    g = loader.load_player_gsr(m, p)
    for ename, times in [("death", pl["deathTimes"]), ("kill", pl["killTimes"])]:
        for sig, df, col, rel in [("HR", hr, "heart_rate", False), ("GSR", g, "conductance", True)]:
            if df is None:
                continue
            mat = event_matrix(df["time"].values, df[col].values, times, rel)
            if len(mat):
                ev.setdefault((sig, ename, r.player_uid, r.opponent_type), []).append(mat.mean(axis=0))
                n_events[(sig, ename, r.opponent_type)] = n_events.get((sig, ename, r.opponent_type), 0) + len(mat)


def player_curves(sig, ename, cond=None):
    """One averaged curve per player (optionally one condition)."""
    by_player = {}
    for (s, e, uid, c), curves in ev.items():
        if s == sig and e == ename and (cond is None or c == cond):
            by_player.setdefault(uid, []).extend(curves)
    return {uid: np.mean(cs, axis=0) for uid, cs in by_player.items()}


print("\n=== (4) Event-locked physiology (response = change from the 10 to 5 s before the event) ===")
win = (offs >= 5) & (offs <= 20)
for sig, unit in [("HR", "bpm"), ("GSR", "%")]:
    for ename in ["death", "kill"]:
        allc = player_curves(sig, ename)
        mags = np.array([c[win].mean() for c in allc.values()])
        pv = stats.wilcoxon(mags, method="exact").pvalue if len(mags) >= 5 and (mags != 0).any() else np.nan
        parts = [f"{c}: {n_events.get((sig, ename, c), 0)} events, {len(player_curves(sig, ename, c))} players"
                 for c in ("bots", "real")]
        print(f"  {sig:3} after own {ename:5}: mean response +5..+20 s = {mags.mean():+.2f} {unit} "
              f"(players up: {(mags > 0).sum()}/{len(mags)}, Wilcoxon p = {pv:.3f}) | " + " | ".join(parts))

# =====================================================================
# 5. How close is the game? (team gold gap) vs heart rate, minute by minute
# =====================================================================
slopes = []
minute_rows = []
for r in pt.itertuples():
    m, p = int(r.match), int(r.player)
    if not usable[(m, p)] or pd.isna(r.hr_vs_rest_12):
        continue
    rep = replay(m)
    tl_p = [sum(rep[f"player_{k}"]["timelineStats"][i]["totalGold"] for k in range(5)) for i in range(len(rep["player_0"]["timelineStats"]))]
    tl_o = [sum(rep[f"player_{k}"]["timelineStats"][i]["totalGold"] for k in range(5, 10)) for i in range(len(rep["player_0"]["timelineStats"]))]
    hr = loader.load_player_hr(m, p)
    rest = tab[(tab.match == m) & (tab.player == p)].hr_rest_player.iloc[0]
    pts = []
    for i in range(CLOSENESS_FROM_MIN, len(tl_p) - 1):
        seg = hr[(hr["time"] >= 60 * i) & (hr["time"] < 60 * (i + 1))]
        if len(seg) < 50:
            continue
        gap = abs(tl_p[i] - tl_o[i]) / (tl_p[i] + tl_o[i])
        pts.append(dict(match=m, player_uid=r.player_uid, opponent_type=r.opponent_type, minute=i, rel_gap=gap,
                        signed_gap=(tl_p[i] - tl_o[i]) / (tl_p[i] + tl_o[i]),
                        hr_elev=(seg["heart_rate"].mean() - rest) / rest * 100))
    mdf = pd.DataFrame(pts)
    if len(mdf) >= 8 and mdf.rel_gap.std() > 0:
        mdf["z_gap"] = (mdf.rel_gap - mdf.rel_gap.mean()) / mdf.rel_gap.std()
        fit = smf.ols("hr_elev ~ z_gap + minute", data=mdf).fit()
        slopes.append(dict(match=m, player_uid=r.player_uid, opponent_type=r.opponent_type, slope=fit.params["z_gap"],
                           n_minutes=len(mdf)))
        minute_rows.append(mdf)

sl = pd.DataFrame(slopes)
sl.to_csv("closeness_slopes.csv", index=False)
print("\n=== (5) Heart rate vs how uneven the game is (slope = change in HR elevation, percentage points, "
      "per 1 SD of relative gold gap, controlling for game minute; NEGATIVE = closer game, higher HR) ===")
per_player = sl.groupby(["player_uid", "opponent_type"]).slope.mean().unstack("opponent_type")
for cond in ["real", "bots"]:
    s = per_player[cond].dropna()
    pv = stats.wilcoxon(s, method="exact").pvalue if len(s) >= 5 and (s != 0).any() else np.nan
    print(f"  vs {cond:4}: mean slope = {s.mean():+.2f} pp per SD | players with negative slope: {(s < 0).sum()}/{len(s)} "
          f"| Wilcoxon p = {pv:.3f} | {int((sl.opponent_type == cond).sum())} player-matches")
mm = pd.concat(minute_rows)
mm["pm"] = mm.match.astype(str) + "_" + mm.player_uid
try:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        mfit = smf.mixedlm("hr_elev ~ rel_gap + minute", mm[mm.opponent_type == "real"], groups=mm[mm.opponent_type == "real"]["pm"]).fit()
    print(f"  mixed model, real matches only (random intercept per player-match): rel_gap coef = {mfit.params['rel_gap']:+.2f} "
          f"(95% CI {mfit.conf_int().loc['rel_gap', 0]:+.2f} to {mfit.conf_int().loc['rel_gap', 1]:+.2f}), p = {mfit.pvalues['rel_gap']:.3f}"
          "  [minute-to-minute data are autocorrelated, so this p-value is optimistic]")
except Exception as e:
    print("  mixed model failed:", e)

# =====================================================================
# 6. Mixed-effects models (player as random effect), first-12-minute window
# =====================================================================
print("\n=== (6) Mixed-effects models: outcome ~ opponent_real + communication, random intercept per player ===")
model_rows = []


def fit_model(outcome, formula_rhs, data, label):
    d = data.dropna(subset=[outcome])
    try:
        with warnings.catch_warnings(record=True) as wlist:
            warnings.simplefilter("always")
            fit = smf.mixedlm(f"{outcome} ~ {formula_rhs}", d, groups=d["player_uid"]).fit(reml=True)
        term = formula_rhs.split(" + ")[0]
        ci = fit.conf_int().loc[term]
        model_rows.append(dict(model=label, outcome=outcome, term=term, coef=fit.params[term], ci_low=ci[0], ci_high=ci[1],
                               p=fit.pvalues[term], n=len(d), players=d.player_uid.nunique(), warnings=len(wlist)))
    except Exception as e:
        model_rows.append(dict(model=label, outcome=outcome, term=formula_rhs, error=str(e)))


for out in ["hr_vs_rest_12", "eda_peaks_12", "mental_load", "gold_12", "kda_12"]:
    fit_model(out, "opp_real + communication", pt, "real vs bots")
for out in ["hr_vs_rest_12", "eda_peaks_12", "mental_load"]:
    fit_model(out, "won + communication", pt[pt.opponent_type == "real"], "won vs lost (real opponents only)")
mdl = pd.DataFrame(model_rows)
mdl.round(4).to_csv("mixed_models.csv", index=False)
print(mdl.round(3).to_string(index=False))

# =====================================================================
# Charts (dark theme to match the deck)
# =====================================================================
# (a) event-locked curves
fig, axes = plt.subplots(2, 2, figsize=(11.5, 7), facecolor=P.BG, sharex=True)
for ri, (sig, ylab) in enumerate([("HR", "change in heart rate (bpm)"), ("GSR", "change in skin conductance (%)")]):
    for ci, ename in enumerate(["death", "kill"]):
        ax = axes[ri, ci]
        for cond, col in [("bots", P.MINT), ("real", P.WARN)]:
            curves = player_curves(sig, ename, cond)
            if not curves:
                continue
            arr = np.array(list(curves.values()))
            mean = arr.mean(axis=0)
            sem = arr.std(axis=0, ddof=1) / np.sqrt(len(arr)) if len(arr) > 1 else np.zeros_like(mean)
            ax.plot(offs, mean, color=col, linewidth=1.8,
                    label=f"vs {cond}: {n_events.get((sig, ename, cond), 0)} events, {len(arr)} players")
            ax.fill_between(offs, mean - sem, mean + sem, color=col, alpha=0.18)
        ax.axvline(0, color="white", linestyle=":", linewidth=1)
        ax.axhline(0, color=P.GRID, linewidth=1)
        P._style(ax, f"{sig} around own {ename}", "seconds from event" if ri == 1 else None, ylab if ci == 0 else None)
        ax.legend(facecolor=P.PANEL, edgecolor=P.GRID, labelcolor=P.TEXT, fontsize=8, loc="upper left")
fig.tight_layout()
fig.savefig("plots/event_locked.png", dpi=130, facecolor=P.BG)

# (b) closeness slopes per player
fig, ax = plt.subplots(figsize=(6.5, 4.4), facecolor=P.BG)
for xi, (cond, col) in enumerate([("bots", P.MINT), ("real", P.WARN)]):
    s = per_player[cond].dropna()
    ax.scatter(np.full(len(s), xi) + np.linspace(-0.12, 0.12, len(s)), s, color=col, s=36, zorder=3)
    ax.hlines(s.mean(), xi - 0.25, xi + 0.25, color="white", linewidth=2, zorder=4)
ax.axhline(0, color=P.GRID, linewidth=1.2)
ax.set_xticks([0, 1]); ax.set_xticklabels(["vs bots", "vs real"]); ax.set_xlim(-0.6, 1.6)
P._style(ax, "Heart rate vs how uneven the game is (one dot = one player)", None,
         "HR change per +1 SD of gold gap (pp)\nnegative = closer game, higher HR")
fig.tight_layout()
fig.savefig("plots/closeness_slopes.png", dpi=130, facecolor=P.BG)

# (c) equal-window paired lines
fig, axes = plt.subplots(1, 4, figsize=(15, 4), facecolor=P.BG)
for ax, (col, title) in zip(axes, [("hr_vs_rest_12", "HR vs own rest % (first 12 min)"), ("eda_peaks_12", "EDA peaks/min (first 12 min)"),
                                   ("gold_12", "Gold at 12 min"), ("kda_12", "KDA (first 12 min)")]):
    pm, _ = paired(col)
    for uid, row in pm.iterrows():
        ax.plot([0, 1], [row["bots"], row["real"]], color=P.CYAN if uid.startswith("pros") else P.PURPLE, marker="o", linewidth=1.2)
    ax.set_xticks([0, 1]); ax.set_xticklabels(["vs bots", "vs real"])
    P._style(ax, title)
axes[0].plot([], [], color=P.CYAN, label="pro"); axes[0].plot([], [], color=P.PURPLE, label="amateur")
axes[0].legend(facecolor=P.PANEL, edgecolor=P.GRID, labelcolor=P.TEXT, fontsize=8)
fig.tight_layout()
fig.savefig("plots/window12_paired.png", dpi=130, facecolor=P.BG)
print("\nSaved: performance_table.csv, window12_comparison.csv, closeness_slopes.csv, mixed_models.csv, plots/event_locked.png, "
      "plots/closeness_slopes.png, plots/window12_paired.png")
