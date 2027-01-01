"""Shared test setup: puts the project folder on the import path and builds a tiny fake dataset."""
import json
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import loader  # noqa: E402


def _write_player(root, match, player, hr=None, gsr_ohm=20000.0, report=True, duration=900):
    d = root / "matches" / f"match_{match}" / f"player_{player}"
    d.mkdir(parents=True, exist_ok=True)
    if hr is not None:
        pd.DataFrame({"time": np.arange(len(hr), dtype=float), "heart_rate": hr}).to_csv(d / "heart_rate.csv", index=False)
    t = np.arange(duration, dtype=float)
    pd.DataFrame({"time": t, "gsr": np.full(duration, gsr_ohm)}).to_csv(d / "gsr.csv", index=False)
    if report:
        (d / "player_report.json").write_text(json.dumps(
            {"role": "top", "performance_evaluation": 4, "performance_evaluation_teammates": 3, "mental_load": 2}))


def _replay(participant_team_id, win):
    opp_team_id = 300 - participant_team_id
    rep = {"teams": {"participants": {"teamId": participant_team_id, "win": win},
                     "opponents": {"teamId": opp_team_id, "win": "Fail" if win == "Win" else "Win"}}}
    for k in range(10):
        mine = k < 5
        rep[f"player_{k}"] = {
            "teamId": participant_team_id if mine else opp_team_id,
            "killTimes": [100.5, 200.25] if k == 0 else [], "deathTimes": [300.0] if k == 0 else [],
            "assistTimes": [150.0] if k == 0 else [],
            "timelineStats": [{"timestamp": 60.0 * i, "totalGold": (2500 + 100 * i) if mine else (2500 + 50 * i)}
                              for i in range(16)],
        }
    return rep


@pytest.fixture
def fake_dataset(tmp_path, monkeypatch):
    """
    Two matches, ten players.
      match 0: pros vs bots, won, participants have teamId 100
        player 0 good HR | 1 HR all zeros | 2 no HR file | 3 HR covers only 55% | 4 good HR
      match 1: amateurs vs real, lost, participants have teamId 200 (team colour must not be assumed)
        all five good HR; player 4 has no survey
    """
    root = tmp_path
    pd.DataFrame([{"player_id": p, "team": t, "hours_played": 100, "rank_season_9": r}
                  for t, r in (("pros", "diamond"), ("amateurs", "gold")) for p in range(5)]).to_csv(root / "players_info.csv", index=False)
    good = np.full(900, 80.0)
    (root / "matches").mkdir()
    for m, team, real, win, tid in ((0, "pros", 0, "Win", 100), (1, "amateurs", 1, "Fail", 200)):
        md = root / "matches" / f"match_{m}"
        md.mkdir(exist_ok=True)
        (md / "meta_info.json").write_text(json.dumps({"team": team, "real_opponents": real, "communication": 1,
                                                       "match_duration": 900, "day_num": 1}))
        (md / "replay.json").write_text(json.dumps(_replay(tid, win)))
        for p in range(5):
            if m == 0:
                hr = {0: good, 1: np.zeros(900), 2: None, 3: np.full(500, 80.0), 4: good}[p]
            else:
                hr = good
            _write_player(root, m, p, hr=hr, report=not (m == 1 and p == 4))
    monkeypatch.setattr(loader, "DATA_ROOT", str(root))
    monkeypatch.setattr(loader, "MATCHES_DIR", str(root / "matches"))
    return root
