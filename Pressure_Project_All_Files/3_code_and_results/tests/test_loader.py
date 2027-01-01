"""Loader tests on a tiny fake dataset (see conftest.py), so they run anywhere without the real data."""
import numpy as np
import pytest

import loader


def test_match_result_and_opponent_type(fake_dataset):
    m0, m1 = loader.load_match(0), loader.load_match(1)
    assert (m0["result"], m0["won"], m0["opponent_type"]) == ("Win", 1, "bots")
    assert (m1["result"], m1["won"], m1["opponent_type"]) == ("Fail", 0, "real")


def test_list_matches_is_sorted_numerically(fake_dataset):
    assert loader.list_matches() == [0, 1]


def test_gsr_is_converted_from_resistance_to_conductance(fake_dataset):
    g = loader.load_player_gsr(0, 0)
    assert g["conductance"].iloc[0] == pytest.approx(1e6 / 20000.0)   # 50 microsiemens


def test_higher_arousal_means_lower_resistance_and_higher_conductance(fake_dataset):
    g = loader.load_player_gsr(0, 0)
    assert (g["conductance"] * g["gsr"]).round(6).eq(1e6).all()


def test_missing_files_return_none(fake_dataset):
    assert loader.load_player_hr(0, 2) is None
    assert loader.load_player_report(1, 4) is None


@pytest.mark.parametrize("player, expected", [(0, True), (1, False), (2, False), (3, False), (4, True)])
def test_heart_rate_usability_rules(fake_dataset, player, expected):
    """good file / all zeros / missing file / covers only 55% of the match / good file"""
    assert loader.hr_is_usable(0, player, 900) is expected


def test_index_has_one_row_per_player_and_match(fake_dataset):
    idx = loader.build_index()
    assert len(idx) == 10 and set(idx["match"]) == {0, 1}
    assert idx["has_hr"].sum() == 9 and idx["hr_usable"].sum() == 7
    assert idx["has_gsr"].all()
    assert idx["mental_load"].notna().sum() == 9           # one survey is missing
    assert set(idx[idx.match == 1]["team"]) == {"amateurs"}


def test_index_merges_rank_by_team_and_player(fake_dataset):
    idx = loader.build_index()
    assert idx[idx.team == "pros"]["rank_season_9"].eq("diamond").all()
    assert idx[idx.team == "amateurs"]["rank_season_9"].eq("gold").all()


def test_player_events(fake_dataset):
    ev = loader.player_events(0, 0)
    assert ev == {"kills": [100.5, 200.25], "deaths": [300.0], "assists": [150.0]}
    assert loader.player_events(0, 3) == {"kills": [], "deaths": [], "assists": []}


def test_gold_timeline_uses_players_0_to_4_whatever_the_team_colour(fake_dataset):
    for m in (0, 1):                                        # match 1 has participants with teamId 200
        g = loader.team_gold_timeline(m)
        assert len(g) == 16
        assert g["participants_gold"].iloc[-1] == 5 * (2500 + 100 * 15)
        assert g["opponents_gold"].iloc[-1] == 5 * (2500 + 50 * 15)
        assert g["lead"].iloc[-1] == 3750


def test_even_game_has_zero_relative_gap(fake_dataset):
    g = loader.team_gold_timeline(0)
    assert g["rel_gap"].iloc[0] == 0.0                      # equal gold at the start
    assert g["rel_gap"].iloc[-1] == pytest.approx(3750 / 36250)
