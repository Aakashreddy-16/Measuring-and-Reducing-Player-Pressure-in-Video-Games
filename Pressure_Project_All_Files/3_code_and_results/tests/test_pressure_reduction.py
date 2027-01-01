"""Unit and integration tests for the pressure reduction module and session store."""
import io
import os
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config  # noqa: E402
import intervention_store as IS  # noqa: E402
import pressure_reduction as PR  # noqa: E402


# ---------------- guided breathing ----------------
def test_breathing_follows_4s_inhale_6s_exhale_and_2min_duration():
    assert config.BREATHING_INHALE_S == 4
    assert config.BREATHING_EXHALE_S == 6
    assert config.BREATHING_DURATION_S == 120

    s0 = PR.breathing_phase(0.0)
    assert s0["phase"] == "Inhale" and s0["cycle_num"] == 1 and s0["total_cycles"] == 12
    assert s0["phase_remaining_s"] == pytest.approx(4.0)

    s4 = PR.breathing_phase(4.0)
    assert s4["phase"] == "Exhale" and s4["cycle_num"] == 1
    assert s4["phase_remaining_s"] == pytest.approx(6.0)

    s12 = PR.breathing_phase(12.0)
    assert s12["phase"] == "Inhale" and s12["cycle_num"] == 2

    done = PR.breathing_phase(120.0)
    assert done["phase"] == "Complete" and done["progress_frac"] == pytest.approx(1.0)


# ---------------- pre-match relaxation & cognitive reframing ----------------
def test_relaxation_steps_cover_full_session():
    first = PR.relaxation_step(5)
    mid = PR.relaxation_step(65)
    done = PR.relaxation_step(120)
    assert first["step_num"] == 1 and first["total_steps"] == 4
    assert mid["step_num"] == 3
    assert done["title"] == "Complete" and done["progress_frac"] == pytest.approx(1.0)


def test_cognitive_prompts_include_required_process_cues():
    prompts = [item["prompt"] for item in PR.COGNITIVE_PROMPTS]
    for expected in (
        "Focus on your decisions rather than winning or losing.",
        "Treat mistakes as learning opportunities.",
        "Concentrate on one action at a time.",
        "Stay calm and maintain focus.",
    ):
        assert expected in prompts


def test_experimental_conditions_include_control_and_three_interventions():
    assert set(PR.CONDITIONS.keys()) == {
        "control",
        "guided_breathing",
        "pre_match_relaxation",
        "cognitive_reframing",
    }


# ---------------- participant anonymization & sensor parsing ----------------
def test_anonymize_participant_id_hides_raw_name_and_preserves_code():
    code = PR.anonymize_participant_id("Aakash Reddy")
    assert code.startswith("P-") and "Aakash" not in code
    assert PR.anonymize_participant_id(code) == code
    assert PR.anonymize_participant_id("p-0012") == "P-0012"
    with pytest.raises(ValueError):
        PR.anonymize_participant_id("   ")


def test_parse_hr_csv_valid_and_out_of_range():
    csv_ok = io.StringIO("time,heart_rate\n0,80\n1,84\n2,88\n")
    res = PR.parse_hr_csv(csv_ok)
    assert res["mean_hr_bpm"] == pytest.approx(84.0)
    assert res["n_samples"] == 3

    csv_bad = io.StringIO("time,heart_rate\n0,0\n1,85\n")
    with pytest.raises(ValueError):
        PR.parse_hr_csv(csv_bad)


def test_parse_eda_csv_accepts_conductance_or_resistance_ohms():
    t = np.arange(180, dtype=float)
    base = 40.0 + sum(4.0 * np.exp(-((t - c) ** 2) / 18.0) for c in (30, 80, 130))
    df_cond = pd.DataFrame({"time": t, "conductance": base})
    res_cond = PR.parse_eda_csv(io.StringIO(df_cond.to_csv(index=False)))
    assert res_cond["n_peaks"] == 3

    df_ohm = pd.DataFrame({"time": t, "gsr": 1e6 / base})
    res_ohm = PR.parse_eda_csv(io.StringIO(df_ohm.to_csv(index=False)))
    assert res_ohm["n_peaks"] == 3
    assert res_ohm["eda_peaks_per_min"] == pytest.approx(res_cond["eda_peaks_per_min"])


# ---------------- deltas, storage & statistical gating ----------------
def test_compute_pre_post_deltas():
    pre = {"hr_bpm": 90.0, "eda_peaks_per_min": 2.0, "mental_load": 4.0, "perceived_pressure": 4.0}
    post = {"hr_bpm": 81.0, "eda_peaks_per_min": 1.5, "mental_load": 3.0, "perceived_pressure": 2.0}
    d = PR.compute_pre_post_deltas(pre, post)
    assert d["hr_bpm"]["diff"] == pytest.approx(-9.0)
    assert d["hr_bpm"]["pct_change"] == pytest.approx(-10.0)
    assert d["eda_peaks_per_min"]["pct_change"] == pytest.approx(-25.0)
    assert d["perceived_pressure"]["diff"] == pytest.approx(-2.0)


def test_store_save_load_and_withholds_inferential_tests_for_small_n(tmp_path):
    store = str(tmp_path / "sessions.csv")
    assert IS.load_sessions(store).empty

    pre = {"hr_bpm": 88.0, "eda_peaks_per_min": 1.4, "mental_load": 4, "perceived_pressure": 4}
    post = {"hr_bpm": 82.0, "eda_peaks_per_min": 1.1, "mental_load": 3, "perceived_pressure": 3}

    # Same participant twice + 1 other participant => only 2 unique participants (< 5)
    for pid in ("P-0001", "P-0001", "P-0002"):
        rec = IS.build_session_record(pid, "guided_breathing", pre, post, 120, "manual_entry")
        IS.save_session(rec, path=store)

    df = IS.load_sessions(store)
    assert len(df) == 3
    summ = IS.summarize_conditions(df)
    assert (summ["n_sessions"] == 3).all()
    assert (summ["n_participants"] == 2).all()
    assert summ["wilcoxon_p"].isna().all()
    assert summ["ci_low"].isna().all()
    assert summ["inferential_status"].str.startswith("insufficient_data").all()


def test_store_runs_inferential_tests_only_when_five_paired_participants_exist(tmp_path):
    store = str(tmp_path / "sessions_five.csv")
    for i in range(5):
        pre = {"hr_bpm": 90.0 + i, "eda_peaks_per_min": 1.6, "mental_load": 4, "perceived_pressure": 4}
        post = {"hr_bpm": 84.0 + i, "eda_peaks_per_min": 1.1, "mental_load": 3, "perceived_pressure": 3}
        rec = IS.build_session_record(f"P-000{i}", "guided_breathing", pre, post, 120, "uploaded_sensor_csv")
        IS.save_session(rec, path=store)

    df = IS.load_sessions(store)
    summ = IS.summarize_conditions(df)
    hr_row = summ[summ["metric"] == "Heart rate (BPM)"].iloc[0]
    assert hr_row["n_participants"] == 5
    assert hr_row["mean_diff"] == pytest.approx(-6.0)
    assert hr_row["inferential_status"] == "computed"
    assert hr_row["wilcoxon_p"] == pytest.approx(0.0625)


def test_comparison_plots_render_without_error(tmp_path):
    pre = {"hr_bpm": 88.0, "eda_peaks_per_min": 1.4, "mental_load": 4, "perceived_pressure": 4}
    post = {"hr_bpm": 82.0, "eda_peaks_per_min": 1.1, "mental_load": 3, "perceived_pressure": 3}
    fig1 = IS.plot_pre_post_comparison(pre, post, " — Guided Breathing")
    plt.close(fig1)

    rec = IS.build_session_record("P-0001", "guided_breathing", pre, post, 120, "manual_entry")
    df = pd.DataFrame([rec])
    fig2 = IS.plot_condition_history(df)
    plt.close(fig2)
