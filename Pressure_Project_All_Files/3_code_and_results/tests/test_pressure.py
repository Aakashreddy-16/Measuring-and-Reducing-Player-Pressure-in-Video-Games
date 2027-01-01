"""Unit tests for the pressure formulas, using synthetic signals where the right answer is known."""
import numpy as np
import pandas as pd
import pytest

import pressure as P


def hr_frame(values):
    return pd.DataFrame({"time": np.arange(len(values), dtype=float), "heart_rate": np.asarray(values, float)})


def eda_frame(conductance):
    c = np.asarray(conductance, float)
    return pd.DataFrame({"time": np.arange(len(c), dtype=float), "conductance": c})


# ---------------- heart-rate pressure ----------------
def test_constant_heart_rate_gives_zero_pressure():
    hp = P.hr_pressure(hr_frame(np.full(600, 75.0)))
    assert hp["hr_pressure_pct"].abs().max() == pytest.approx(0.0)


def test_known_increase_is_expressed_in_percent():
    hp = P.hr_pressure(hr_frame([80.0] * 240 + [88.0] * 360), baseline_minutes=4)
    assert hp["hr_baseline"].iloc[0] == pytest.approx(80.0)
    assert hp.loc[hp["time"] >= 240, "hr_pressure_pct"].mean() == pytest.approx(10.0)


def test_decrease_gives_negative_pressure():
    hp = P.hr_pressure(hr_frame([100.0] * 240 + [90.0] * 360))
    assert hp["hr_pressure_pct"].iloc[-1] == pytest.approx(-10.0)


def test_baseline_uses_only_the_first_n_minutes():
    values = [80.0] * 120 + [100.0] * 480
    assert P.hr_pressure(hr_frame(values), baseline_minutes=2)["hr_baseline"].iloc[0] == pytest.approx(80.0)
    expected = (120 * 80 + 240 * 100) / 360
    assert P.hr_pressure(hr_frame(values), baseline_minutes=6)["hr_baseline"].iloc[0] == pytest.approx(expected)


def test_input_is_not_modified():
    df = hr_frame([80.0] * 300)
    before = df.copy()
    P.hr_pressure(df)
    pd.testing.assert_frame_equal(df, before)


def test_highlighted_moments_are_only_after_the_baseline_window():
    values = np.full(900, 80.0)
    values[100] = 130.0     # a huge spike inside the baseline window
    values[500] = 110.0     # a smaller spike after it
    moments = P.top_pressure_moments(P.hr_pressure(hr_frame(values)))
    assert moments and all(t >= 240 for t, _ in moments)


# ---------------- skin-conductance peaks ----------------
def pulses(centres, amplitude=4.0, length=300, base=40.0, sigma=3.0):
    t = np.arange(length, dtype=float)
    return base + sum(amplitude * np.exp(-((t - c) ** 2) / (2 * sigma ** 2)) for c in centres)


def test_flat_signal_has_no_peaks():
    res = P.eda_pressure(eda_frame(np.full(300, 40.0)))
    assert res["n_peaks"] == 0 and res["peaks_per_min"] == 0


def test_known_number_of_pulses_is_found():
    res = P.eda_pressure(eda_frame(pulses([30, 80, 130, 180, 230])))
    assert res["n_peaks"] == 5


def test_peaks_per_minute_equals_count_over_minutes():
    df = eda_frame(pulses([30, 80, 130, 180, 230]))
    res = P.eda_pressure(df)
    assert res["peaks_per_min"] == pytest.approx(res["n_peaks"] / ((df["time"].iloc[-1] - df["time"].iloc[0]) / 60))


def test_count_does_not_depend_on_signal_scale():
    base = pulses([30, 80, 130, 180, 230])
    assert P.eda_pressure(eda_frame(base))["n_peaks"] == P.eda_pressure(eda_frame(base * 3))["n_peaks"]


def test_small_noise_is_not_counted_as_peaks():
    noise = 40 + np.random.default_rng(0).normal(0, 0.01, 300)
    assert P.eda_pressure(eda_frame(noise))["n_peaks"] == 0


def test_stricter_threshold_never_finds_more_peaks():
    df = eda_frame(pulses([30, 80, 130, 180, 230]))
    counts = [P.eda_pressure(df, prominence_frac=f)["n_peaks"] for f in (0.01, 0.03, 0.05, 0.2)]
    assert counts == sorted(counts, reverse=True) and counts[-1] == 0


def test_detected_peak_times_are_near_the_true_centres():
    res = P.eda_pressure(eda_frame(pulses([30, 80, 130])))
    assert np.allclose(sorted(res["peak_times"]), [30, 80, 130], atol=2)


# ---------------- survey ----------------
def test_missing_report_gives_nan_values():
    out = P.self_report_pressure(None)
    assert all(np.isnan(v) for v in out.values())


def test_report_fields_are_mapped_correctly():
    out = P.self_report_pressure({"mental_load": 3, "performance_evaluation": 4, "performance_evaluation_teammates": 2})
    assert out == {"mental_load": 3, "performance_self": 4, "performance_teammates": 2}
