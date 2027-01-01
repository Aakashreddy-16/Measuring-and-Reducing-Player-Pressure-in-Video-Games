"""Tests for the shared statistics helper, using inputs with known answers."""
import numpy as np
import pytest

from stats_utils import summarize


def test_known_values():
    s = summarize([1, 2, 3, 4, 5], np.random.default_rng(0), 2000)
    assert s["mean_diff"] == 3.0
    assert s["d_z"] == pytest.approx(3 / np.std([1, 2, 3, 4, 5], ddof=1))
    assert s["players_up"] == 5 and s["n_players"] == 5
    assert s["wilcoxon_p"] == pytest.approx(0.0625)      # 2 / 2**5, the smallest possible with n = 5
    assert s["ci_low"] <= s["mean_diff"] <= s["ci_high"]
    assert 1 <= s["ci_low"] and s["ci_high"] <= 5


def test_same_seed_gives_same_interval():
    a = summarize([1, 3, 2, 5, 4, 6], np.random.default_rng(7), 3000)
    b = summarize([1, 3, 2, 5, 4, 6], np.random.default_rng(7), 3000)
    assert (a["ci_low"], a["ci_high"]) == (b["ci_low"], b["ci_high"])


def test_negative_effect_counts_nobody_up():
    s = summarize([-1, -2, -3, -4, -5], np.random.default_rng(0), 500)
    assert s["players_up"] == 0 and s["mean_diff"] == -3.0 and s["d_z"] < 0


def test_all_zero_differences_have_no_p_or_effect_size():
    s = summarize([0, 0, 0, 0, 0, 0], np.random.default_rng(0), 500)
    assert np.isnan(s["wilcoxon_p"]) and np.isnan(s["d_z"])


def test_too_few_players_gives_no_p_value():
    assert np.isnan(summarize([1, 2, 3], np.random.default_rng(0), 500)["wilcoxon_p"])
