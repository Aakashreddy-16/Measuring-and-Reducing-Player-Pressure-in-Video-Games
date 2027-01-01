"""Run the dashboard headlessly (no browser) across normal and edge cases and report errors."""
import os
import tempfile

from streamlit.testing.v1 import AppTest

import intervention_store as IS


def run(match=None, player=None, events=True, gold=True, **sliders):
    at = AppTest.from_file("app.py", default_timeout=120).run()
    if not events:
        at.sidebar.checkbox[0].uncheck().run()
    if not gold:
        at.sidebar.checkbox[1].uncheck().run()
    if match is not None:
        at.sidebar.selectbox[0].set_value(match).run()
    if player is not None:
        at.sidebar.selectbox[1].set_value(player).run()
    for i, v in sliders.items():
        at.sidebar.slider[int(i[1:])].set_value(v).run()
    return at

cases = {
    "default (match 0, player 0)": dict(),
    "pros vs real, player 0 (match 5)": dict(match=5, player=0),
    "HR file missing (match 0, player 2)": dict(match=0, player=2),
    "HR all zeros (match 18, player 4)": dict(match=18, player=4),
    "HR low coverage (match 3, player 1)": dict(match=3, player=1),
    "sliders changed (baseline 2, thr 5%, smooth 9)": dict(match=4, player=0, s0=2, s1=5, s2=9),
    "event markers switched off": dict(match=5, player=0, events=False),
    "gold-lead panel switched off": dict(match=5, player=0, gold=False),
    "team colour 200 match (match 10, player 1)": dict(match=10, player=1),
    "HR missing AND events on (match 0, player 2)": dict(match=0, player=2, events=True, gold=True),
}
bad = 0
for name, kw in cases.items():
    at = run(**kw)
    errs = [str(e.value) for e in at.exception]
    warns = [w.value[:70] for w in at.warning]
    metrics = [(m.label, m.value) for m in at.metric]
    status = "OK " if not errs else "ERR"
    bad += bool(errs)
    print(f"[{status}] {name}")
    print("      metrics:", metrics)
    if warns: print("      warnings shown:", warns)
    if errs: print("      EXCEPTIONS:", errs)
print("\nFAILED CASES:", bad)
at = AppTest.from_file("app.py", default_timeout=120).run()
print("compare tab: tables =", len(at.dataframe), "| exceptions =", len(at.exception))

# ---------- Pressure Reduction Analysis tab headless checks ----------
with tempfile.TemporaryDirectory() as tmpdir:
    orig_store = IS.DEFAULT_STORE_PATH
    IS.DEFAULT_STORE_PATH = os.path.join(tmpdir, "test_sessions.csv")
    try:
        pr_bad = 0
        for cond in ("guided_breathing", "pre_match_relaxation", "cognitive_reframing", "control"):
            at = AppTest.from_file("app.py", default_timeout=120).run()
            at.selectbox(key="pr_condition").set_value(cond).run()
            at.button(key="pr_lock_pre").click().run()
            at.button(key="pr_mark_done").click().run()
            at.button(key="pr_save").click().run()
            errs = [str(e.value) for e in at.exception]
            pr_bad += bool(errs)
            print(f"[{'OK ' if not errs else 'ERR'}] intervention tab ({cond}) | exceptions = {len(errs)}")
        saved = IS.load_sessions(IS.DEFAULT_STORE_PATH)
        print(f"intervention tab saved rows (isolated temp store): {len(saved)} | failed: {pr_bad}")
        assert len(saved) == 4 and pr_bad == 0
    finally:
        IS.DEFAULT_STORE_PATH = orig_store
