"""
pressure_reduction.py - Pressure-reduction interventions, pre/post measurement helpers,
sensor import parsing, and experimental condition definitions.

Implements three evidence-informed intervention activities:
  1. Guided breathing exercise (4 s inhale, 6 s exhale, 2-minute session)
  2. Pre-match relaxation (guided progressive release & readiness)
  3. Cognitive reframing (process-focused mindset prompts)

Plus a control condition (no intervention) for structured experimental testing.
NOTE: This module provides the intervention workflow and measurement tooling; actual
intervention effectiveness requires experimental validation with real participants.
"""
import hashlib
import io

import numpy as np
import pandas as pd

import config
import pressure as P

CONDITIONS = {
    "control": {
        "label": "Control (No Intervention)",
        "short": "Control",
        "duration_s": config.RELAXATION_DURATION_S,
        "description": "Neutral waiting period before post-measurement with no guided stress-reduction technique.",
    },
    "guided_breathing": {
        "label": "Guided Breathing (4s Inhale / 6s Exhale)",
        "short": "Guided Breathing",
        "duration_s": config.BREATHING_DURATION_S,
        "description": "Two-minute slow-paced breathing (4 s inhale, 6 s exhale; 6 breaths/min) to support autonomic settling.",
    },
    "pre_match_relaxation": {
        "label": "Pre-Match Relaxation",
        "short": "Relaxation",
        "duration_s": config.RELAXATION_DURATION_S,
        "description": "Guided physical release (shoulders, jaw, hands) and calm mental reset prior to match start.",
    },
    "cognitive_reframing": {
        "label": "Cognitive Reframing",
        "short": "Cognitive Reframing",
        "duration_s": 90,
        "description": "Process-focused prompts shifting appraisal away from win/loss threat toward controllable actions.",
    },
}

RELAXATION_STEPS = [
    (0, 30, "Posture & Shoulders", "Sit upright, drop both shoulders away from your ears, and rest your forearms comfortably."),
    (30, 60, "Jaw & Facial Tension", "Unclench your jaw, soften your forehead, and let your gaze settle on a neutral point."),
    (60, 90, "Hands & Grip Release", "Open and relax your fingers off the mouse and keyboard, shaking out wrist tension gently."),
    (90, 120, "Calm Readiness", "Take two unhurried breaths and bring quiet attention to your opening play without rushing."),
]

COGNITIVE_PROMPTS = [
    {
        "id": "process_over_outcome",
        "prompt": "Focus on your decisions rather than winning or losing.",
        "rationale": "Shifts attention from uncontrollable final outcomes to immediate tactical choices.",
    },
    {
        "id": "mistakes_as_learning",
        "prompt": "Treat mistakes as learning opportunities.",
        "rationale": "Reduces threat appraisal and self-criticism after an early error or lost trade.",
    },
    {
        "id": "one_action",
        "prompt": "Concentrate on one action at a time.",
        "rationale": "Prevents cognitive overload by narrowing focus to the current wave, angle, or objective.",
    },
    {
        "id": "stay_calm",
        "prompt": "Stay calm and maintain focus.",
        "rationale": "Anchors composure during high-uncertainty moments when opponent skill is closely matched.",
    },
    {
        "id": "challenge_appraisal",
        "prompt": "View a tough opponent as a chance to test your skill, not a threat.",
        "rationale": "Applies the Challenge vs. Threat framework (Porter & Goolkasian, 2019) to reframe demand.",
    },
]

EXPERIMENTAL_WORKFLOW_STEPS = [
    "1. Register participant using an anonymized ID (no personal names or emails).",
    "2. Assign or select condition: Control, Guided Breathing, Pre-Match Relaxation, or Cognitive Reframing.",
    "3. Record pre-intervention baseline measurements (HR BPM, EDA peaks/min, Mental Load 1-5, Perceived Pressure 1-5).",
    "4. Complete the assigned intervention activity (or neutral control wait period) and record exact duration.",
    "5. Record post-intervention measurements using the same sensor or self-report protocol.",
    "6. Store session record with explicit measurement source (uploaded sensor CSV vs. manual entry).",
    "7. Compare pre/post deltas across conditions; run paired inferential tests only once n >= 5 paired participants are collected.",
]


def anonymize_participant_id(raw_id):
    """Create a stable anonymized participant code (e.g., P-8A3F1C2D) or preserve already-anonymized codes."""
    cleaned = str(raw_id).strip()
    if not cleaned:
        raise ValueError("Participant ID cannot be empty.")
    if cleaned.upper().startswith("P-") and len(cleaned) >= 6:
        return cleaned.upper()
    digest = hashlib.sha256(cleaned.encode("utf-8")).hexdigest()[:8].upper()
    return f"P-{digest}"


def breathing_phase(elapsed_s, inhale_s=config.BREATHING_INHALE_S, exhale_s=config.BREATHING_EXHALE_S,
                    total_s=config.BREATHING_DURATION_S):
    """
    Compute the current breathing phase and visual progress for a 4s-inhale / 6s-exhale cycle.

    Returns a dict with: phase ('Inhale' | 'Exhale' | 'Complete'), instruction, cycle_num,
    total_cycles, phase_elapsed_s, phase_remaining_s, circle_scale (0.35 to 1.0), progress_frac.
    """
    cycle_s = inhale_s + exhale_s
    total_cycles = max(1, int(total_s // cycle_s))
    clamped = max(0.0, min(float(elapsed_s), float(total_s)))
    if clamped >= total_s:
        return {
            "phase": "Complete",
            "instruction": "2-minute breathing session complete. Proceed to post-intervention measurement.",
            "cycle_num": total_cycles,
            "total_cycles": total_cycles,
            "phase_elapsed_s": float(exhale_s),
            "phase_remaining_s": 0.0,
            "circle_scale": 0.45,
            "progress_frac": 1.0,
        }

    cycle_num = min(total_cycles, int(clamped // cycle_s) + 1)
    in_cycle = clamped % cycle_s
    if in_cycle < inhale_s:
        frac = in_cycle / inhale_s
        return {
            "phase": "Inhale",
            "instruction": f"Inhale slowly through your nose ({inhale_s} s)",
            "cycle_num": cycle_num,
            "total_cycles": total_cycles,
            "phase_elapsed_s": in_cycle,
            "phase_remaining_s": inhale_s - in_cycle,
            "circle_scale": 0.35 + 0.65 * frac,
            "progress_frac": clamped / total_s,
        }
    ex_elapsed = in_cycle - inhale_s
    frac = ex_elapsed / exhale_s
    return {
        "phase": "Exhale",
        "instruction": f"Exhale gently and relax your shoulders ({exhale_s} s)",
        "cycle_num": cycle_num,
        "total_cycles": total_cycles,
        "phase_elapsed_s": ex_elapsed,
        "phase_remaining_s": exhale_s - ex_elapsed,
        "circle_scale": 1.0 - 0.65 * frac,
        "progress_frac": clamped / total_s,
    }


def relaxation_step(elapsed_s, total_s=config.RELAXATION_DURATION_S):
    """Return the active guided relaxation step for `elapsed_s` inside a pre-match relaxation session."""
    clamped = max(0.0, min(float(elapsed_s), float(total_s)))
    if clamped >= total_s:
        return {
            "step_num": len(RELAXATION_STEPS),
            "total_steps": len(RELAXATION_STEPS),
            "title": "Complete",
            "instruction": "Pre-match relaxation complete. Record post-intervention measurements.",
            "progress_frac": 1.0,
        }
    for idx, (start, end, title, instruction) in enumerate(RELAXATION_STEPS, start=1):
        if start <= clamped < end:
            return {
                "step_num": idx,
                "total_steps": len(RELAXATION_STEPS),
                "title": title,
                "instruction": instruction,
                "progress_frac": clamped / total_s,
            }
    last = RELAXATION_STEPS[-1]
    return {
        "step_num": len(RELAXATION_STEPS),
        "total_steps": len(RELAXATION_STEPS),
        "title": last[2],
        "instruction": last[3],
        "progress_frac": clamped / total_s,
    }


def parse_hr_csv(file_bytes_or_buf):
    """
    Parse an uploaded live/session heart-rate CSV (`time`, `heart_rate`) and compute mean HR (BPM).
    Applies the same physiological range filter (30-220 bpm) as `loader.hr_is_usable`.
    """
    df = pd.read_csv(io.BytesIO(file_bytes_or_buf) if isinstance(file_bytes_or_buf, (bytes, bytearray)) else file_bytes_or_buf)
    cols = {c.strip().lower(): c for c in df.columns}
    if "heart_rate" not in cols:
        raise ValueError("Heart-rate CSV must contain a 'heart_rate' column.")
    hr_col = cols["heart_rate"]
    vals = pd.to_numeric(df[hr_col], errors="coerce").dropna()
    if vals.empty:
        raise ValueError("Heart-rate CSV contains no numeric readings.")
    if ((vals < config.HR_MIN_BPM) | (vals > config.HR_MAX_BPM)).any():
        raise ValueError(f"Heart-rate CSV contains out-of-range values outside {config.HR_MIN_BPM}-{config.HR_MAX_BPM} BPM.")
    return {
        "mean_hr_bpm": round(float(vals.mean()), 2),
        "n_samples": int(len(vals)),
        "duration_s": float(df[cols["time"]].iloc[-1] - df[cols["time"]].iloc[0]) if "time" in cols and len(df) > 1 else float(len(vals)),
    }


def parse_eda_csv(file_bytes_or_buf):
    """
    Parse an uploaded live/session EDA CSV (`time`, plus `conductance` in uS or `gsr` resistance in Ohms)
    and compute EDA peaks/min using `pressure.eda_pressure`.
    """
    df = pd.read_csv(io.BytesIO(file_bytes_or_buf) if isinstance(file_bytes_or_buf, (bytes, bytearray)) else file_bytes_or_buf)
    cols = {c.strip().lower(): c for c in df.columns}
    if "time" not in cols:
        raise ValueError("EDA CSV must contain a 'time' column in seconds.")
    work = pd.DataFrame({"time": pd.to_numeric(df[cols["time"]], errors="coerce")})
    if "conductance" in cols:
        work["conductance"] = pd.to_numeric(df[cols["conductance"]], errors="coerce")
    elif "gsr" in cols:
        res = pd.to_numeric(df[cols["gsr"]], errors="coerce").replace(0, np.nan)
        work["conductance"] = 1e6 / res
    else:
        raise ValueError("EDA CSV must contain either a 'conductance' (uS) or 'gsr' (Ohms) column.")
    work = work.dropna().reset_index(drop=True)
    if len(work) < 5 or (work["time"].iloc[-1] - work["time"].iloc[0]) <= 0:
        raise ValueError("EDA CSV needs at least 5 valid samples spanning positive duration.")
    res = P.eda_pressure(work)
    return {
        "eda_peaks_per_min": round(float(res["peaks_per_min"]), 3),
        "n_peaks": int(res["n_peaks"]),
        "n_samples": int(len(work)),
    }


def validate_measurements(hr_bpm, eda_peaks_per_min, mental_load, perceived_pressure):
    """Validate physiological and self-report measurements before saving a session."""
    if not (config.HR_DEFAULT_MANUAL_MIN <= float(hr_bpm) <= config.HR_DEFAULT_MANUAL_MAX):
        raise ValueError(f"Heart rate must be between {config.HR_DEFAULT_MANUAL_MIN} and {config.HR_DEFAULT_MANUAL_MAX} BPM.")
    if not (config.EDA_MIN_PEAKS_PER_MIN <= float(eda_peaks_per_min) <= config.EDA_MAX_PEAKS_PER_MIN):
        raise ValueError(f"EDA peaks/min must be between {config.EDA_MIN_PEAKS_PER_MIN} and {config.EDA_MAX_PEAKS_PER_MIN}.")
    for name, val in [("Mental load", mental_load), ("Perceived pressure", perceived_pressure)]:
        if not (config.LIKERT_MIN <= float(val) <= config.LIKERT_MAX):
            raise ValueError(f"{name} must be on the {config.LIKERT_MIN}-{config.LIKERT_MAX} scale.")


def compute_pre_post_deltas(pre, post):
    """
    Compute absolute differences (post - pre) and percentage changes where pre > 0
    for heart rate, EDA peaks/min, mental load, and perceived pressure.
    """
    metrics = {}
    for key in ("hr_bpm", "eda_peaks_per_min", "mental_load", "perceived_pressure"):
        v_pre = float(pre[key])
        v_post = float(post[key])
        diff = v_post - v_pre
        pct = (diff / v_pre * 100.0) if v_pre > 0 else np.nan
        metrics[key] = {"pre": v_pre, "post": v_post, "diff": diff, "pct_change": pct}
    return metrics
