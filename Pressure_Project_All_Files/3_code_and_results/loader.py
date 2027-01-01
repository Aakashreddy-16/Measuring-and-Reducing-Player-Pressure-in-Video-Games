"""
loader.py - helpers to load the Smerdov eSports Sensors Dataset.

Dataset layout (verified by inspecting the cloned repo):
  players_info.csv                       player_id, team, hours_played, best_rank_achieved, ...
  matches/match_<N>/meta_info.json       team, real_opponents, communication, match_duration, ...
  matches/match_<N>/replay.json          in-game log; teams.participants.win = "Win" / "Fail"
  matches/match_<N>/player_<K>/heart_rate.csv      columns: time, heart_rate   (1 Hz, bpm)
  matches/match_<N>/player_<K>/gsr.csv             columns: time, gsr          (skin RESISTANCE, Ohms)
  matches/match_<N>/player_<K>/player_report.json  role, performance_evaluation (1-5),
                                                   performance_evaluation_teammates (1-5),
                                                   mental_load (1-5), sensing_system_disturbance

Meaning of meta_info fields (from the dataset paper, arXiv:2011.00958):
  real_opponents = 0 -> played against bots ("Intermediate" difficulty)
  real_opponents = 1 -> played against real people chosen by matchmaking to be of similar skill
  communication  = 1 -> team voice communication allowed
"""
import json
import os

import pandas as pd

import config

DATA_ROOT = os.environ.get("ESPORTS_DATA_ROOT", "/home/claude/eSports_Sensors_Dataset")
MATCHES_DIR = os.path.join(DATA_ROOT, "matches")

# Rank percentile from Table II of the paper (lower number = stronger player).
RANK_PERCENTILE = {"no_rank": 100.0, "gold": 34.0, "platinum": 9.66, "diamond": 2.07, "master": 0.09}


# ---------- match level ----------
def list_matches():
    """Return match ids as integers, sorted (0..21)."""
    ids = [int(d.split("_")[1]) for d in os.listdir(MATCHES_DIR) if d.startswith("match_")]
    return sorted(ids)


def _match_dir(match_id):
    return os.path.join(MATCHES_DIR, f"match_{match_id}")


def load_match(match_id):
    """Return a dict with the match's meta information plus the result (win/loss)."""
    with open(os.path.join(_match_dir(match_id), "meta_info.json")) as f:
        meta = json.load(f)
    with open(os.path.join(_match_dir(match_id), "replay.json")) as f:
        replay = json.load(f)
    meta["match_id"] = match_id
    meta["result"] = replay["teams"]["participants"]["win"]   # "Win" or "Fail"
    meta["won"] = int(meta["result"] == "Win")
    meta["opponent_type"] = "real" if meta["real_opponents"] == 1 else "bots"
    return meta


def load_players_info():
    """Return players_info.csv with the team and a numeric rank percentile added."""
    df = pd.read_csv(os.path.join(DATA_ROOT, "players_info.csv"))
    df["rank_percentile"] = df["rank_season_9"].map(RANK_PERCENTILE)
    return df


# ---------- player level ----------
def _player_dir(match_id, player_id):
    return os.path.join(_match_dir(match_id), f"player_{player_id}")


def _read_signal(match_id, player_id, filename):
    """Read one sensor csv. Returns None if the file does not exist (common: HR is missing for 13 of 110)."""
    path = os.path.join(_player_dir(match_id, player_id), filename)
    if not os.path.exists(path):
        return None
    return pd.read_csv(path)


def load_player_hr(match_id, player_id):
    """Heart rate (columns: time [s], heart_rate [bpm]) or None if missing."""
    return _read_signal(match_id, player_id, "heart_rate.csv")


def hr_is_usable(match_id, player_id, match_duration, min_coverage=config.HR_MIN_COVERAGE):
    """
    A heart-rate file is usable if it exists, has no impossible values (<30 or >220 bpm),
    and covers at least `min_coverage` of the match. Found during quality checks:
    3 files are entirely 0 bpm (sensor failed) and 5 more cover <90% of the match.
    """
    df = load_player_hr(match_id, player_id)
    if df is None or df.empty:
        return False
    if ((df["heart_rate"] < config.HR_MIN_BPM) | (df["heart_rate"] > config.HR_MAX_BPM)).any():
        return False
    return bool((df["time"].iloc[-1] - df["time"].iloc[0]) / match_duration >= min_coverage)


def load_player_gsr(match_id, player_id):
    """
    Galvanic skin response. The raw column `gsr` is skin RESISTANCE in Ohms:
    more arousal -> more sweat -> LOWER resistance. We add `conductance` = 1e6 / resistance
    (approximate microsiemens) so that more arousal = HIGHER value, which is what peak
    detection and the 'stress jolt' idea expect. Returns None if the file is missing.
    """
    df = _read_signal(match_id, player_id, "gsr.csv")
    if df is None:
        return None
    df = df.copy()
    df["conductance"] = 1e6 / df["gsr"]
    return df


def load_player_report(match_id, player_id):
    """Post-match survey as a dict, or None if missing (1 of 110 is missing)."""
    path = os.path.join(_player_dir(match_id, player_id), "player_report.json")
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)


# ---------- in-game data from replay.json ----------
def load_replay(match_id):
    """The full replay.json for a match (events, per-player stats, one-row-per-minute timeline)."""
    with open(os.path.join(_match_dir(match_id), "replay.json")) as f:
        return json.load(f)


def player_events(match_id, player_id):
    """
    Kill, death and assist times (seconds from match start) for a sensor-wearing player.
    Replay players 0-4 are always the participants (teams.participants); only the team colour
    (teamId 100 or 200) varies between matches, so it is never assumed here.
    """
    pl = load_replay(match_id)[f"player_{player_id}"]
    return {"kills": list(pl["killTimes"]), "deaths": list(pl["deathTimes"]), "assists": list(pl["assistTimes"])}


def team_gold_timeline(match_id):
    """
    Total team gold once per minute for the participants (replay players 0-4) and their opponents (5-9).
    Returns columns: time, participants_gold, opponents_gold, lead (participants - opponents),
    rel_gap (|lead| / total gold; 0 = perfectly even game).
    """
    rep = load_replay(match_id)
    rows = rep["player_0"]["timelineStats"]
    mine = [sum(rep[f"player_{k}"]["timelineStats"][i]["totalGold"] for k in range(5)) for i in range(len(rows))]
    theirs = [sum(rep[f"player_{k}"]["timelineStats"][i]["totalGold"] for k in range(5, 10)) for i in range(len(rows))]
    df = pd.DataFrame({"time": [r["timestamp"] for r in rows], "participants_gold": mine, "opponents_gold": theirs})
    df["lead"] = df["participants_gold"] - df["opponents_gold"]
    total = (df["participants_gold"] + df["opponents_gold"]).replace(0, float("nan"))
    df["rel_gap"] = df["lead"].abs() / total
    return df


# ---------- one-row-per-player-per-match index ----------
def build_index():
    """
    Build a table with one row per (match, player): who they were, what condition,
    what data exists, and their survey answers. Works as the backbone for later analysis.
    """
    players = load_players_info().rename(columns={"player_id": "player"})
    rows = []
    for m in list_matches():
        meta = load_match(m)
        for p in range(5):
            rep = load_player_report(m, p) or {}
            rows.append({
                "match": m,
                "player": p,
                "team": meta["team"],
                "opponent_type": meta["opponent_type"],
                "communication": meta["communication"],
                "result": meta["result"],
                "won": meta["won"],
                "match_duration_s": meta["match_duration"],
                "day": meta["day_num"],
                "has_hr": os.path.exists(os.path.join(_player_dir(m, p), "heart_rate.csv")),
                "has_gsr": os.path.exists(os.path.join(_player_dir(m, p), "gsr.csv")),
                "mental_load": rep.get("mental_load"),
                "performance_self": rep.get("performance_evaluation"),
                "performance_teammates": rep.get("performance_evaluation_teammates"),
                "role": rep.get("role"),
            })
    idx = pd.DataFrame(rows)
    idx["hr_usable"] = [
        hr_is_usable(int(r.match), int(r.player), r.match_duration_s) if r.has_hr else False
        for r in idx.itertuples()
    ]
    # attach rank info (player ids 0-4 repeat in both teams, so merge on team + player)
    idx = idx.merge(players[["team", "player", "rank_season_9", "rank_percentile", "hours_played"]],
                    on=["team", "player"], how="left")
    return idx


if __name__ == "__main__":
    idx = build_index()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "player_match_index.csv")
    idx.to_csv(out, index=False)
    print(f"Built index with {len(idx)} rows -> {out}")
    print(idx.head(8).to_string(index=False))
