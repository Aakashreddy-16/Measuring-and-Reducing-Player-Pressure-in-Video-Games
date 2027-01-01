"""
pressure_reduction_ui.py - Streamlit UI for the "Pressure Reduction Analysis" tab.

Keeps the dark theme and visual style of `app.py` / `pressure.py` while separating the
live/experimental intervention prototype from the historical Smerdov et al. dataset.
"""
import html
import json

import matplotlib.pyplot as plt
import streamlit as st
import streamlit.components.v1 as components

import config
import intervention_store as IS
import pressure as P
import pressure_reduction as PR


def _breathing_widget_html():
    """Return an interactive HTML/CSS/JS guided breathing widget (4s inhale / 6s exhale, 2 min)."""
    inhale = config.BREATHING_INHALE_S
    exhale = config.BREATHING_EXHALE_S
    total = config.BREATHING_DURATION_S
    return f"""
    <div style="background:#16161C;border:1px solid #2C2C36;border-radius:12px;padding:18px;color:#E6E9EE;font-family:Calibri,sans-serif;">
      <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:18px;">
        <div style="display:flex;align-items:center;gap:22px;">
          <div style="width:132px;height:132px;display:flex;align-items:center;justify-content:center;position:relative;">
            <div id="br-ring" style="width:52px;height:52px;border-radius:50%;background:rgba(0,212,255,0.18);border:3px solid #00D4FF;transition:width 0.25s linear,height 0.25s linear,border-color 0.25s linear,background 0.25s linear;display:flex;align-items:center;justify-content:center;">
              <span id="br-phase-short" style="font-size:13px;font-weight:700;color:#FFFFFF;">READY</span>
            </div>
          </div>
          <div>
            <div id="br-phase" style="font-size:20px;font-weight:700;color:#00D4FF;">Guided Breathing (4s Inhale / 6s Exhale)</div>
            <div id="br-instr" style="font-size:14px;color:#C3C8D1;margin-top:4px;">Press Start for a 2-minute (12-cycle) paced breathing session.</div>
            <div style="margin-top:10px;font-size:13px;color:#9AA0AA;">
              Remaining: <strong id="br-time" style="color:#FFFFFF;">02:00</strong> &nbsp;|&nbsp;
              Cycle: <strong id="br-cycle" style="color:#FFFFFF;">0 / 12</strong> &nbsp;|&nbsp;
              Status: <strong id="br-status" style="color:#F2994A;">Ready</strong>
            </div>
          </div>
        </div>
        <div style="display:flex;gap:8px;">
          <button id="br-start" style="background:#00D4FF;color:#0A0A0D;border:none;border-radius:6px;padding:8px 14px;font-weight:700;cursor:pointer;">Start</button>
          <button id="br-pause" style="background:#2C2C36;color:#E6E9EE;border:none;border-radius:6px;padding:8px 14px;font-weight:600;cursor:pointer;">Pause</button>
          <button id="br-reset" style="background:#1D1D25;color:#C3C8D1;border:1px solid #2C2C36;border-radius:6px;padding:8px 14px;cursor:pointer;">Reset</button>
        </div>
      </div>
    </div>
    <script>
    (function() {{
      const inhale = {inhale}, exhale = {exhale}, cycle = inhale + exhale, total = {total};
      const totalCycles = Math.floor(total / cycle);
      let elapsed = 0, running = false, timer = null;
      const ring = document.getElementById('br-ring');
      const pShort = document.getElementById('br-phase-short');
      const pTitle = document.getElementById('br-phase');
      const instr = document.getElementById('br-instr');
      const timeEl = document.getElementById('br-time');
      const cycEl = document.getElementById('br-cycle');
      const statEl = document.getElementById('br-status');

      function fmt(sec) {{
        const s = Math.max(0, Math.ceil(sec));
        return String(Math.floor(s / 60)).padStart(2, '0') + ':' + String(s % 60).padStart(2, '0');
      }}
      function render() {{
        timeEl.textContent = fmt(total - elapsed);
        if (elapsed >= total) {{
          ring.style.width = '88px'; ring.style.height = '88px';
          ring.style.borderColor = '#6FCF97'; ring.style.background = 'rgba(111,207,151,0.24)';
          pShort.textContent = 'DONE'; pTitle.textContent = 'Breathing Session Complete';
          pTitle.style.color = '#6FCF97';
          instr.textContent = '2-minute guided breathing complete. Proceed to post-intervention measurement.';
          cycEl.textContent = totalCycles + ' / ' + totalCycles;
          statEl.textContent = 'Completed'; statEl.style.color = '#6FCF97';
          running = false; clearInterval(timer); return;
        }}
        const cyc = Math.min(totalCycles, Math.floor(elapsed / cycle) + 1);
        const inCyc = elapsed % cycle;
        cycEl.textContent = cyc + ' / ' + totalCycles;
        if (inCyc < inhale) {{
          const frac = inCyc / inhale;
          const sz = Math.round(52 + 72 * frac);
          ring.style.width = sz + 'px'; ring.style.height = sz + 'px';
          ring.style.borderColor = '#00D4FF'; ring.style.background = 'rgba(0,212,255,0.22)';
          pShort.textContent = 'INHALE ' + Math.ceil(inhale - inCyc) + 's';
          pTitle.textContent = 'Inhale Slowly (' + inhale + 's)'; pTitle.style.color = '#00D4FF';
          instr.textContent = 'Breathe in smoothly through your nose as the circle expands.';
        }} else {{
          const ex = inCyc - inhale;
          const frac = ex / exhale;
          const sz = Math.round(124 - 72 * frac);
          ring.style.width = sz + 'px'; ring.style.height = sz + 'px';
          ring.style.borderColor = '#6FCF97'; ring.style.background = 'rgba(111,207,151,0.20)';
          pShort.textContent = 'EXHALE ' + Math.ceil(exhale - ex) + 's';
          pTitle.textContent = 'Exhale Gently (' + exhale + 's)'; pTitle.style.color = '#6FCF97';
          instr.textContent = 'Breathe out slowly and let your shoulders drop as the circle contracts.';
        }}
      }}
      document.getElementById('br-start').onclick = function() {{
        if (running) return;
        if (elapsed >= total) elapsed = 0;
        running = true; statEl.textContent = 'Active'; statEl.style.color = '#00D4FF';
        render();
        timer = setInterval(function() {{ elapsed = Math.min(total, elapsed + 0.25); render(); }}, 250);
      }};
      document.getElementById('br-pause').onclick = function() {{
        running = false; clearInterval(timer);
        if (elapsed < total) {{ statEl.textContent = 'Paused'; statEl.style.color = '#F2994A'; }}
      }};
      document.getElementById('br-reset').onclick = function() {{
        running = false; clearInterval(timer); elapsed = 0;
        ring.style.width = '52px'; ring.style.height = '52px';
        ring.style.borderColor = '#00D4FF'; ring.style.background = 'rgba(0,212,255,0.18)';
        pShort.textContent = 'READY'; pTitle.textContent = 'Guided Breathing (' + inhale + 's Inhale / ' + exhale + 's Exhale)';
        pTitle.style.color = '#00D4FF';
        instr.textContent = 'Press Start for a 2-minute (12-cycle) paced breathing session.';
        timeEl.textContent = '02:00'; cycEl.textContent = '0 / ' + totalCycles;
        statEl.textContent = 'Ready'; statEl.style.color = '#F2994A';
      }};
    }})();
    </script>
    """


def _timer_widget_html(title, steps_json, total_s, accent="#6FCF97", idle_msg="Press Start when ready."):
    """Reusable HTML/JS guided timer widget for Pre-Match Relaxation and Control waiting period."""
    return f"""
    <div style="background:#16161C;border:1px solid #2C2C36;border-radius:12px;padding:18px;color:#E6E9EE;font-family:Calibri,sans-serif;">
      <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:14px;">
        <div>
          <div id="tm-step" style="font-size:18px;font-weight:700;color:{accent};">{html.escape(title)}</div>
          <div id="tm-instr" style="font-size:14px;color:#C3C8D1;margin-top:4px;">{html.escape(idle_msg)}</div>
          <div style="margin-top:10px;font-size:13px;color:#9AA0AA;">
            Remaining: <strong id="tm-rem" style="color:#FFFFFF;">02:00</strong> &nbsp;|&nbsp;
            Status: <strong id="tm-stat" style="color:#F2994A;">Ready</strong>
          </div>
        </div>
        <div style="display:flex;gap:8px;">
          <button id="tm-start" style="background:{accent};color:#0A0A0D;border:none;border-radius:6px;padding:8px 14px;font-weight:700;cursor:pointer;">Start</button>
          <button id="tm-pause" style="background:#2C2C36;color:#E6E9EE;border:none;border-radius:6px;padding:8px 14px;font-weight:600;cursor:pointer;">Pause</button>
          <button id="tm-reset" style="background:#1D1D25;color:#C3C8D1;border:1px solid #2C2C36;border-radius:6px;padding:8px 14px;cursor:pointer;">Reset</button>
        </div>
      </div>
    </div>
    <script>
    (function() {{
      const total = {int(total_s)}, steps = {steps_json};
      let elapsed = 0, running = false, timer = null;
      const stepEl = document.getElementById('tm-step');
      const instrEl = document.getElementById('tm-instr');
      const remEl = document.getElementById('tm-rem');
      const statEl = document.getElementById('tm-stat');
      function fmt(sec) {{
        const s = Math.max(0, Math.ceil(sec));
        return String(Math.floor(s / 60)).padStart(2, '0') + ':' + String(s % 60).padStart(2, '0');
      }}
      function render() {{
        remEl.textContent = fmt(total - elapsed);
        if (elapsed >= total) {{
          stepEl.textContent = 'Session Complete';
          instrEl.textContent = 'Activity complete. Proceed to post-intervention measurement.';
          statEl.textContent = 'Completed'; statEl.style.color = '#6FCF97';
          running = false; clearInterval(timer); return;
        }}
        for (const st of steps) {{
          if (elapsed >= st[0] && elapsed < st[1]) {{
            stepEl.textContent = st[2];
            instrEl.textContent = st[3];
            break;
          }}
        }}
      }}
      document.getElementById('tm-start').onclick = function() {{
        if (running) return;
        if (elapsed >= total) elapsed = 0;
        running = true; statEl.textContent = 'Active'; statEl.style.color = '{accent}';
        render();
        timer = setInterval(function() {{ elapsed = Math.min(total, elapsed + 0.5); render(); }}, 500);
      }};
      document.getElementById('tm-pause').onclick = function() {{
        running = false; clearInterval(timer);
        if (elapsed < total) {{ statEl.textContent = 'Paused'; statEl.style.color = '#F2994A'; }}
      }};
      document.getElementById('tm-reset').onclick = function() {{
        running = false; clearInterval(timer); elapsed = 0;
        stepEl.textContent = {json.dumps(title)}; instrEl.textContent = {json.dumps(idle_msg)};
        remEl.textContent = fmt(total); statEl.textContent = 'Ready'; statEl.style.color = '#F2994A';
      }};
    }})();
    </script>
    """


def _measurement_inputs(prefix, label):
    """Collect pre- or post-intervention physiological and self-report values (manual or sensor CSV)."""
    st.markdown(f"**{label}**")
    mode = st.radio(
        f"{label} input source",
        ["Manual entry", "Upload live sensor CSV(s)"],
        key=f"{prefix}_mode",
        horizontal=True,
    )

    hr_val, eda_val = 80.0, 1.0
    hr_from_csv = False
    eda_from_csv = False

    if mode == "Upload live sensor CSV(s)":
        up_hr = st.file_uploader(
            f"{label} Heart-Rate CSV (columns: time, heart_rate)",
            type=["csv"],
            key=f"{prefix}_hr_csv",
        )
        up_eda = st.file_uploader(
            f"{label} EDA / GSR CSV (columns: time, conductance or gsr)",
            type=["csv"],
            key=f"{prefix}_eda_csv",
        )
        if up_hr is not None:
            try:
                parsed = PR.parse_hr_csv(up_hr.getvalue())
                hr_val = parsed["mean_hr_bpm"]
                hr_from_csv = True
                st.success(f"Parsed HR CSV: mean = {hr_val:.2f} BPM ({parsed['n_samples']} samples)")
            except Exception as exc:
                st.error(f"HR CSV error: {exc}")
        if up_eda is not None:
            try:
                parsed = PR.parse_eda_csv(up_eda.getvalue())
                eda_val = parsed["eda_peaks_per_min"]
                eda_from_csv = True
                st.success(f"Parsed EDA CSV: {eda_val:.2f} peaks/min ({parsed['n_peaks']} peaks)")
            except Exception as exc:
                st.error(f"EDA CSV error: {exc}")

    c1, c2 = st.columns(2)
    hr_bpm = c1.number_input(
        "Heart rate (BPM)",
        min_value=config.HR_DEFAULT_MANUAL_MIN,
        max_value=config.HR_DEFAULT_MANUAL_MAX,
        value=float(hr_val),
        step=0.5,
        key=f"{prefix}_hr_num",
        disabled=hr_from_csv,
    )
    eda_ppm = c2.number_input(
        "Skin conductance (EDA peaks/min)",
        min_value=config.EDA_MIN_PEAKS_PER_MIN,
        max_value=config.EDA_MAX_PEAKS_PER_MIN,
        value=float(eda_val),
        step=0.05,
        key=f"{prefix}_eda_num",
        disabled=eda_from_csv,
    )
    c3, c4 = st.columns(2)
    mental_load = c3.slider("Mental load (1-5)", 1, 5, 3, key=f"{prefix}_ml")
    perceived_pressure = c4.slider("Self-reported pressure (1-5)", 1, 5, 3, key=f"{prefix}_pp")

    if hr_from_csv and eda_from_csv:
        source = "uploaded_sensor_csv"
    elif hr_from_csv or eda_from_csv:
        source = "mixed_sensor_and_manual"
    else:
        source = "manual_entry"

    return {
        "hr_bpm": float(hr_bpm),
        "eda_peaks_per_min": float(eda_ppm),
        "mental_load": float(mental_load),
        "perceived_pressure": float(perceived_pressure),
    }, source


def _render_delta_cards(pre, post, source):
    """Display styled pre/post delta cards without polluting initial AppTest metric counts."""
    deltas = PR.compute_pre_post_deltas(pre, post)
    items = [
        ("Heart Rate (BPM)", f"{deltas['hr_bpm']['post']:.1f}", f"{deltas['hr_bpm']['diff']:+.1f} BPM ({deltas['hr_bpm']['pct_change']:+.1f}%)", "#00D4FF"),
        ("EDA (peaks/min)", f"{deltas['eda_peaks_per_min']['post']:.2f}", f"{deltas['eda_peaks_per_min']['diff']:+.2f}/min", "#B983FF"),
        ("Mental Load (1-5)", f"{deltas['mental_load']['post']:.1f}", f"{deltas['mental_load']['diff']:+.1f}", "#F2994A"),
        ("Perceived Pressure (1-5)", f"{deltas['perceived_pressure']['post']:.1f}", f"{deltas['perceived_pressure']['diff']:+.1f}", "#6FCF97"),
    ]
    cols = st.columns(4)
    for col, (title, val, delta_txt, accent) in zip(cols, items):
        col.markdown(
            f"""
            <div style="background:#16161C;border:1px solid #2C2C36;border-left:4px solid {accent};border-radius:8px;padding:12px;">
              <div style="font-size:12px;color:#9AA0AA;">{title}</div>
              <div style="font-size:24px;font-weight:700;color:#FFFFFF;margin-top:2px;">{val}</div>
              <div style="font-size:12px;color:{accent};margin-top:2px;">Change: {delta_txt}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    st.caption(f"Recorded measurement source: `{source}` (session data only — historical Smerdov dataset is never mixed here).")


def render_pressure_reduction_tab():
    """Render the complete Pressure Reduction Analysis module inside its Streamlit tab."""
    st.subheader("Pressure Reduction Analysis")
    st.info(
        "Prototype Intervention & Experimental Evaluation Module: collects pre- and post-intervention measurements "
        "(manual entry or uploaded live sensor CSVs). Historical Smerdov et al. dataset files in Tabs 1-2 are never "
        "used as live measurements. Effectiveness of these techniques requires real participant validation."
    )

    # ---------- Step 1: Participant & Condition Selection ----------
    st.markdown("### 1. Participant & Intervention Selection")
    s1_left, s1_right = st.columns([1, 2])
    raw_pid = s1_left.text_input("Participant ID (will be anonymized)", value="P-0001", key="pr_pid")
    try:
        anon_pid = PR.anonymize_participant_id(raw_pid)
        s1_left.caption(f"Stored anonymized ID: `{anon_pid}`")
    except ValueError as exc:
        anon_pid = None
        s1_left.error(str(exc))

    cond_keys = list(PR.CONDITIONS.keys())
    cond_key = s1_right.selectbox(
        "Select condition / pressure-reduction technique",
        cond_keys,
        index=1,
        format_func=lambda k: PR.CONDITIONS[k]["label"],
        key="pr_condition",
    )
    cond_meta = PR.CONDITIONS[cond_key]
    s1_right.caption(cond_meta["description"])

    st.divider()

    # ---------- Step 2: Pre-Intervention Baseline ----------
    st.markdown("### 2. Pre-Intervention Baseline Measurement")
    pre_vals, pre_src = _measurement_inputs("pr_pre", "Pre-Intervention Baseline")
    if st.button("Lock Pre-Intervention Baseline", key="pr_lock_pre"):
        st.session_state["pr_locked_pre"] = pre_vals
        st.session_state["pr_pre_src"] = pre_src
        st.session_state["pr_activity_done"] = False
    if "pr_locked_pre" in st.session_state:
        lp = st.session_state["pr_locked_pre"]
        st.success(
            f"Pre-baseline locked ({st.session_state.get('pr_pre_src', pre_src)}): "
            f"HR {lp['hr_bpm']:.1f} BPM | EDA {lp['eda_peaks_per_min']:.2f}/min | "
            f"Mental Load {lp['mental_load']:.0f}/5 | Perceived Pressure {lp['perceived_pressure']:.0f}/5"
        )

    st.divider()

    # ---------- Step 3: Intervention Activity ----------
    st.markdown(f"### 3. Intervention Activity — {cond_meta['short']}")
    duration_s = float(cond_meta["duration_s"])

    if cond_key == "guided_breathing":
        components.html(_breathing_widget_html(), height=190)
        duration_s = float(st.number_input("Completed breathing duration (seconds)", 10, 600, config.BREATHING_DURATION_S, 10, key="pr_dur_br"))
    elif cond_key == "pre_match_relaxation":
        components.html(
            _timer_widget_html(
                "Pre-Match Relaxation (2-Minute Guided Reset)",
                json.dumps(PR.RELAXATION_STEPS),
                config.RELAXATION_DURATION_S,
                accent="#6FCF97",
                idle_msg="Sit comfortably and follow the 4 progressive release cues.",
            ),
            height=155,
        )
        with st.expander("View all 4 relaxation steps"):
            for idx, (s_t, e_t, title, instr) in enumerate(PR.RELAXATION_STEPS, start=1):
                st.markdown(f"**Step {idx} ({s_t}-{e_t}s) — {title}:** {instr}")
        duration_s = float(st.number_input("Completed relaxation duration (seconds)", 10, 600, config.RELAXATION_DURATION_S, 10, key="pr_dur_rel"))
    elif cond_key == "cognitive_reframing":
        st.markdown("Review each process-focused prompt below and select your cue(s) for the upcoming match:")
        selected_cues = []
        for item in PR.COGNITIVE_PROMPTS:
            checked = st.checkbox(f"**{item['prompt']}** — _{item['rationale']}_", key=f"pr_cue_{item['id']}")
            if checked:
                selected_cues.append(item["prompt"])
        duration_s = float(st.number_input("Reframing review duration (seconds)", 10, 600, 90, 10, key="pr_dur_cog"))
    else:
        ctrl_steps = [[0, config.RELAXATION_DURATION_S, "Control Waiting Period", "Sit quietly without guided breathing, relaxation, or cognitive prompts."]]
        components.html(
            _timer_widget_html(
                "Control Condition (Neutral 2-Minute Wait)",
                json.dumps(ctrl_steps),
                config.RELAXATION_DURATION_S,
                accent="#9AA0AA",
                idle_msg="Neutral control period before post-measurement.",
            ),
            height=155,
        )
        duration_s = float(st.number_input("Control period duration (seconds)", 10, 600, config.RELAXATION_DURATION_S, 10, key="pr_dur_ctrl"))

    if st.button(f"Mark {cond_meta['short']} Completed", key="pr_mark_done"):
        st.session_state["pr_activity_done"] = True
    if st.session_state.get("pr_activity_done"):
        st.success(f"{cond_meta['short']} marked complete ({duration_s:.0f} s). Proceed to Step 4.")

    st.divider()

    # ---------- Step 4: Post-Intervention Measurement & Save ----------
    st.markdown("### 4. Post-Intervention Measurement & Save Session")
    post_vals, post_src = _measurement_inputs("pr_post", "Post-Intervention Measurement")
    notes = st.text_input("Optional session notes (e.g., match context or sensor notes)", key="pr_notes")

    if st.button("Save Session & Compute Pre/Post Comparison", type="primary", key="pr_save"):
        if anon_pid is None:
            st.error("Provide a valid participant ID first.")
        else:
            active_pre = st.session_state.get("pr_locked_pre", pre_vals)
            active_pre_src = st.session_state.get("pr_pre_src", pre_src)
            if active_pre_src == post_src:
                combined_src = post_src
            else:
                combined_src = "mixed_sensor_and_manual"
            try:
                rec = IS.build_session_record(
                    participant_id=anon_pid,
                    intervention_type=cond_key,
                    pre=active_pre,
                    post=post_vals,
                    session_duration_s=duration_s,
                    measurement_source=combined_src,
                    notes=notes,
                )
                IS.save_session(rec)
                st.session_state["pr_last_pre"] = active_pre
                st.session_state["pr_last_post"] = post_vals
                st.session_state["pr_last_src"] = combined_src
                st.session_state["pr_last_cond"] = cond_meta["short"]
                st.success(f"Saved session `{rec['session_id']}` for `{rec['participant_id']}` ({cond_meta['short']}).")
            except Exception as exc:
                st.error(f"Could not save session: {exc}")

    # ---------- Step 5: Before-and-After Comparison ----------
    if "pr_last_pre" in st.session_state and "pr_last_post" in st.session_state:
        st.markdown("### 5. Before-and-After Comparison")
        _render_delta_cards(
            st.session_state["pr_last_pre"],
            st.session_state["pr_last_post"],
            st.session_state.get("pr_last_src", "manual_entry"),
        )
        fig = IS.plot_pre_post_comparison(
            st.session_state["pr_last_pre"],
            st.session_state["pr_last_post"],
            title_suffix=f" — {st.session_state.get('pr_last_cond', '')}",
        )
        st.pyplot(fig)
        plt.close(fig)

    st.divider()

    # ---------- Step 6: Session History, Statistics & Experimental Protocol ----------
    st.markdown("### 6. Intervention Session History & Statistical Summary")
    history = IS.load_sessions()
    if history.empty:
        st.info(
            "No intervention sessions recorded yet. Complete Steps 1-4 above with genuine participant data "
            "to populate session history and statistical comparisons."
        )
    else:
        st.dataframe(history, width="stretch")
        st.download_button(
            "Download Intervention Sessions CSV",
            data=history.to_csv(index=False).encode("utf-8"),
            file_name="intervention_sessions.csv",
            mime="text/csv",
            key="pr_dl_csv",
        )
        summ = IS.summarize_conditions(history)
        st.markdown("**Condition-Level Descriptive & Inferential Summary (Participant-Aggregated)**")
        st.dataframe(summ, width="stretch")
        if (summ["n_participants"] < config.INTERVENTION_MIN_PAIRED_N).any():
            st.warning(
                f"Inferential tests (exact Wilcoxon & bootstrap 95% CI) are withheld for conditions with fewer "
                f"than {config.INTERVENTION_MIN_PAIRED_N} valid paired participants to avoid misleading p-values."
            )
        fig_hist = IS.plot_condition_history(history)
        st.pyplot(fig_hist)
        plt.close(fig_hist)

    with st.expander("Experimental Testing Framework & Protocol"):
        st.markdown("**Four Experimental Conditions:**")
        for k, meta in PR.CONDITIONS.items():
            st.markdown(f"- **{meta['label']}**: {meta['description']}")
        st.markdown("**7-Step Testing Workflow:**")
        for step in PR.EXPERIMENTAL_WORKFLOW_STEPS:
            st.markdown(f"- {step}")
        st.caption(
            "Note: This framework supports controlled participant studies; actual intervention effectiveness "
            "cannot be claimed until sufficient real participant data are collected and analyzed."
        )
