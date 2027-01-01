"""
app.py - Player Pressure Analyzer (Streamlit dashboard).
Run:  streamlit run app.py
Needs: the dataset cloned locally (see README) and, for the second tab, `python3 analysis_day2.py` run once.
"""
import os

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

import loader
import pressure as P
import pressure_reduction_ui as PRUI

HERE = os.path.dirname(os.path.abspath(__file__))   # find our own files wherever the app is launched from

st.set_page_config(page_title="Player Pressure Analyzer", layout="wide")
st.title("Player Pressure Analyzer")
st.caption("Smerdov eSports Sensors Dataset (League of Legends). Pressure measures are research heuristics, not clinical tests.")

# Stop early with a clear message if the dataset is not where we expect it
if not os.path.isdir(loader.MATCHES_DIR):
    st.error(f"Dataset not found at '{loader.DATA_ROOT}'. Clone https://github.com/smerdov/eSports_Sensors_Dataset "
             "and set the ESPORTS_DATA_ROOT environment variable to its folder.")
    st.stop()


@st.cache_data
def get_index():
    return loader.build_index()


@st.cache_data
def get_signals(m, p):
    return loader.load_player_hr(m, p), loader.load_player_gsr(m, p), loader.load_player_report(m, p)


@st.cache_data
def get_events(m, p):
    return loader.player_events(m, p)


@st.cache_data
def get_gold(m):
    return loader.team_gold_timeline(m)


idx = get_index()
tab_player, tab_compare, tab_reduce = st.tabs(["Player & match", "Bots vs real opponents", "Pressure Reduction Analysis"])

with tab_player:
    # ---------- controls ----------
    side = st.sidebar
    side.header("Choose data")
    labels = {r.match: f"Match {r.match} - {r.team} vs {r.opponent_type} ({r.result})"
              for r in idx.drop_duplicates("match").itertuples()}
    match = side.selectbox("Match", list(labels), format_func=labels.get)
    player = side.selectbox("Player", [0, 1, 2, 3, 4], format_func=lambda p: f"Player {p}")
    side.header("Settings")
    base_min = side.slider("HR baseline (first N minutes)", 1, 8, 4)
    prom = side.slider("EDA peak threshold (% of median level)", 1, 10, 3) / 100
    smooth = side.slider("EDA smoothing window (seconds)", 3, 15, 5)
    side.header("Display")
    show_events = side.checkbox("Show kills, deaths and assists", value=True)
    show_gold = side.checkbox("Show game context (team gold lead)", value=True)

    row = idx[(idx.match == match) & (idx.player == player)].iloc[0]
    hr, gsr, report = get_signals(match, player)
    st.subheader(labels[match] + f" - Player {player}")
    st.write(f"Match length: {row.match_duration_s / 60:.1f} min | Communication: {'on' if row.communication else 'off'}"
             f" | Team rank this season: {row.rank_season_9}")

    # ---------- numbers ----------
    hp = P.hr_pressure(hr, base_min) if row.hr_usable else None
    eda = P.eda_pressure(gsr, smooth, prom) if gsr is not None else None
    survey = P.self_report_pressure(report)
    events = get_events(match, player)
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    if hp is not None:
        c1.metric("HR baseline (bpm)", f"{hp.hr_baseline.iloc[0]:.1f}")
        c2.metric("HR_Pressure after baseline", f"{hp[hp.time >= base_min * 60].hr_pressure_pct.mean():+.1f} %")
    else:
        c1.metric("HR baseline (bpm)", "n/a")
        c2.metric("HR_Pressure after baseline", "n/a")
    c3.metric("EDA peaks / min", f"{eda['peaks_per_min']:.2f}" if eda else "n/a")
    c4.metric("Mental load (1-5)", survey["mental_load"])
    c5.metric("Self-rated performance (1-5)", survey["performance_self"])
    c6.metric("Kills / deaths / assists", f"{len(events['kills'])} / {len(events['deaths'])} / {len(events['assists'])}")

    # ---------- plots ----------
    left, right = st.columns(2)
    with left:
        if hp is not None:
            fig, ax = plt.subplots(figsize=(7, 3.6), facecolor=P.BG)
            P.plot_hr_pressure(hp, ax, "Heart rate", baseline_minutes=base_min)
            if show_events:
                P.add_event_markers(ax, events)
            st.pyplot(fig)
            plt.close(fig)
        else:
            why = "file is missing" if not row.has_hr else "file failed the quality check (all zeros or under 90% coverage)"
            st.warning(f"No usable heart-rate data for this player-match: {why}.")
    with right:
        if eda is not None:
            fig, ax = plt.subplots(figsize=(7, 3.6), facecolor=P.BG)
            P.plot_eda(eda, ax, "Skin conductance and detected peaks")
            if show_events:
                P.add_event_markers(ax, events)
            st.pyplot(fig)
            plt.close(fig)
        else:
            st.warning("No skin-conductance file for this player-match.")
    if show_gold:
        fig, ax = plt.subplots(figsize=(14, 3), facecolor=P.BG)
        P.plot_gold_gap(get_gold(match), ax)
        st.pyplot(fig)
        plt.close(fig)
        st.caption("Near zero = an even game. In the pilot data a closer game did not reliably raise heart rate "
                   "(per-player slopes about zero), so treat this as context, not as a pressure measure.")
    st.info("The baseline is the first minutes of the match, not true rest, so it can hide real pressure if the player "
            "was already tense. Mental load is only a proxy for pressure.")

with tab_compare:
    st.write("Each player's average against bots vs against real (matchmade) opponents. Run `python3 analysis_day2.py` to refresh.")
    if os.path.exists(os.path.join(HERE, "paired_comparison.csv")):
        st.dataframe(pd.read_csv(os.path.join(HERE, "paired_comparison.csv")), width="stretch")
    else:
        st.warning("paired_comparison.csv not found - run `python3 analysis_day2.py` first.")
    if os.path.exists(os.path.join(HERE, "plots", "paired_players.png")):
        st.image(os.path.join(HERE, "plots", "paired_players.png"), caption="One line per player (10 players)")
    with st.expander("Read before quoting these results"):
        st.markdown("- Only 10 players; p = 0.002 is the best a 10-player exact test can give.\n"
                    "- Real-opponent matches were much longer (28 vs 16 min) and harder, which is confounded with pressure.\n"
                    "- Skin conductance showed no difference; the detector's thresholds are untested heuristics.\n"
                    "- Bots vs real is a proxy for weak vs skill-matched opponents, not a measured skill gap.")

with tab_reduce:
    PRUI.render_pressure_reduction_tab()
