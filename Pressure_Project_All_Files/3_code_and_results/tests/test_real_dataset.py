"""
Integrity tests on the real Smerdov dataset. Skipped automatically if it is not available.
These pin down the facts quoted in the slides and README, so a data or code change cannot silently alter them.
"""
import collections
import os

import pytest

import config
import loader

pytestmark = pytest.mark.skipif(not os.path.isdir(loader.MATCHES_DIR), reason="real dataset not found (set ESPORTS_DATA_ROOT)")


@pytest.fixture(scope="module")
def idx():
    return loader.build_index()


def test_headline_counts(idx):
    assert len(idx) == 110
    assert idx.has_hr.sum() == 97 and idx.hr_usable.sum() == 89
    assert idx.has_gsr.sum() == 110 and idx.mental_load.notna().sum() == 109


def test_condition_counts(idx):
    m = idx.drop_duplicates("match")
    assert dict(collections.Counter(zip(m.opponent_type, m.result))) == {("bots", "Win"): 10, ("real", "Win"): 4, ("real", "Fail"): 8}


def test_mental_load_means_match_the_dataset_paper(idx):
    means = idx.groupby("opponent_type").mental_load.mean()
    assert means["bots"] == pytest.approx(1.20, abs=0.01)
    assert means["real"] == pytest.approx(3.39, abs=0.01)


def test_equal_analysis_window_exists_in_every_match(idx):
    assert idx.match_duration_s.min() > config.WINDOW_S


def test_participants_are_always_replay_players_0_to_4():
    for m in loader.list_matches():
        rep = loader.load_replay(m)
        pid, oid = rep["teams"]["participants"]["teamId"], rep["teams"]["opponents"]["teamId"]
        assert {rep[f"player_{k}"]["teamId"] for k in range(5)} == {pid}
        assert {rep[f"player_{k}"]["teamId"] for k in range(5, 10)} == {oid}


def test_every_kill_is_matched_by_an_opposing_death():
    """Strong check that replay players 0-4 and 5-9 really are the two opposing teams (deaths can also come from towers or minions)."""
    for m in loader.list_matches():
        rep = loader.load_replay(m)
        c = lambda ks, key: collections.Counter(round(t, 2) for k in ks for t in rep[f"player_{k}"][key])
        assert not (c(range(5), "killTimes") - c(range(5, 10), "deathTimes"))
        assert not (c(range(5, 10), "killTimes") - c(range(5), "deathTimes"))


def test_event_times_fit_inside_the_match(idx):
    for r in idx.drop_duplicates("match").itertuples():
        ev = [t for p in range(5) for v in loader.player_events(r.match, p).values() for t in v]
        assert max(ev) <= r.match_duration_s + 1


def test_final_team_gold_matches_summed_player_gold():
    for m in (0, 5, 10):
        rep = loader.load_replay(m)
        g = loader.team_gold_timeline(m)
        assert g["participants_gold"].iloc[-1] == sum(rep[f"player_{k}"]["stats"]["goldEarned"] for k in range(5))


def test_why_heart_rate_files_are_unusable(idx):
    """13 missing + 3 all zeros + 5 under 90% coverage = 21 unusable, leaving 89 (the numbers quoted in the slides)."""
    present = idx[idx.has_hr]
    zero, low = [], []
    for r in present.itertuples():
        hr = loader.load_player_hr(r.match, r.player)
        if (hr["heart_rate"] < config.HR_MIN_BPM).any():
            zero.append(r)
        elif (hr["time"].iloc[-1] - hr["time"].iloc[0]) / r.match_duration_s < config.HR_MIN_COVERAGE:
            low.append(r)
    assert (~idx.has_hr).sum() == 13 and len(zero) == 3 and len(low) == 5
    assert idx.hr_usable.sum() == 110 - 13 - 3 - 5
