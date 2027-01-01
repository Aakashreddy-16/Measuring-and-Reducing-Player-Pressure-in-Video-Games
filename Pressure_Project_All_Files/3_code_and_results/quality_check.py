"""
quality_check.py - sanity checks on the heart-rate and GSR data.

Run:  python3 quality_check.py            -> dataset-wide summary
      python3 quality_check.py 4 0        -> detailed report for match 4, player 0
"""
import sys

import numpy as np
import pandas as pd

import config
import loader

HR_MIN, HR_MAX = config.HR_MIN_BPM, config.HR_MAX_BPM  # physiologically impossible outside this range (bpm)


def check_signal(df, value_col, match_duration):
    """Return a dict of quality stats for one signal DataFrame (columns: time, <value_col>)."""
    if df is None:
        return {"present": False}
    v = df[value_col]
    t = df["time"]
    step = t.diff().dropna()
    return {
        "present": True,
        "rows": len(df),
        "missing_values": int(v.isna().sum()),
        "t_start": float(t.iloc[0]),
        "t_end": float(t.iloc[-1]),
        "coverage_pct": round(100 * (t.iloc[-1] - t.iloc[0]) / match_duration, 2),
        "median_step_s": float(step.median()),
        "max_gap_s": float(step.max()),
        "min": float(v.min()),
        "max": float(v.max()),
        "mean": round(float(v.mean()), 2),
    }


def report_one(match_id, player_id):
    """Print a short, screenshot-friendly report for one player in one match."""
    meta = loader.load_match(match_id)
    hr = loader.load_player_hr(match_id, player_id)
    gsr = loader.load_player_gsr(match_id, player_id)
    print(f"=== match {match_id}, player {player_id} | {meta['team']} vs {meta['opponent_type']} "
          f"| result: {meta['result']} | duration {meta['match_duration']}s ===")
    for name, df, col in [("HEART RATE (bpm)", hr, "heart_rate"), ("GSR resistance (Ohm)", gsr, "gsr"),
                          ("GSR conductance (approx uS)", gsr, "conductance")]:
        s = check_signal(df, col, meta["match_duration"])
        print(f"\n{name}")
        if not s["present"]:
            print("   FILE MISSING")
            continue
        for k, val in s.items():
            if k != "present":
                print(f"   {k:16}: {val}")
        if col == "heart_rate":
            bad = int(((df[col] < HR_MIN) | (df[col] > HR_MAX)).sum())
            print(f"   impossible values ({HR_MIN}-{HR_MAX} bpm rule): {bad}")


def dataset_summary():
    """Check every player-match and print an overall picture."""
    idx = loader.build_index()
    rows = []
    for _, r in idx.iterrows():
        m, p, dur = int(r["match"]), int(r["player"]), r["match_duration_s"]
        hr = loader.load_player_hr(m, p)
        gsr = loader.load_player_gsr(m, p)
        hs = check_signal(hr, "heart_rate", dur)
        gs = check_signal(gsr, "gsr", dur)
        rows.append({
            "match": m, "player": p,
            "hr_present": hs["present"],
            "hr_coverage_pct": hs.get("coverage_pct", np.nan),
            "hr_min": hs.get("min", np.nan), "hr_max": hs.get("max", np.nan),
            "hr_missing_values": hs.get("missing_values", np.nan),
            "hr_bad": int(((hr["heart_rate"] < HR_MIN) | (hr["heart_rate"] > HR_MAX)).sum()) if hr is not None else np.nan,
            "gsr_present": gs["present"],
            "gsr_coverage_pct": gs.get("coverage_pct", np.nan),
            "gsr_min": gs.get("min", np.nan), "gsr_max": gs.get("max", np.nan),
            "gsr_missing_values": gs.get("missing_values", np.nan),
            "gsr_step_s": gs.get("median_step_s", np.nan),
            "hr_step_s": hs.get("median_step_s", np.nan),
        })
    q = pd.DataFrame(rows)
    q.to_csv("quality_summary.csv", index=False)

    print("=== DATASET-WIDE QUALITY SUMMARY (110 player-matches) ===")
    print(f"HR files present:     {int(q.hr_present.sum())} / {len(q)}   (missing: {int((~q.hr_present).sum())})")
    print(f"GSR files present:    {int(q.gsr_present.sum())} / {len(q)}")
    print(f"HR NaN values total:  {int(q.hr_missing_values.sum())}")
    print(f"GSR NaN values total: {int(q.gsr_missing_values.sum())}")
    print(f"HR impossible values: {int(q.hr_bad.sum())}")
    print(f"HR range across all:  {q.hr_min.min():.1f} - {q.hr_max.max():.1f} bpm")
    print(f"GSR range across all: {q.gsr_min.min():.0f} - {q.gsr_max.max():.0f} Ohm")
    print(f"HR sampling step (median of medians):  {q.hr_step_s.median()} s")
    print(f"GSR sampling step (median of medians): {q.gsr_step_s.median()} s")
    print(f"HR coverage of match duration:  min {q.hr_coverage_pct.min()}%, median {q.hr_coverage_pct.median()}%")
    print(f"GSR coverage of match duration: min {q.gsr_coverage_pct.min()}%, median {q.gsr_coverage_pct.median()}%")
    low = q[(q.hr_present) & (q.hr_coverage_pct < 90)]
    print(f"\nHR files covering <90% of the match: {len(low)}")
    if len(low):
        print(low[["match", "player", "hr_coverage_pct"]].to_string(index=False))
    print("\nSaved per-file results to quality_summary.csv")


if __name__ == "__main__":
    if len(sys.argv) == 3:
        report_one(int(sys.argv[1]), int(sys.argv[2]))
    else:
        dataset_summary()
