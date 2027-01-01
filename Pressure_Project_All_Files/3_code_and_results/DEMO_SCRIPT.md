# Two-minute dashboard demo

Start it before the meeting: `streamlit run app.py`, open the browser tab, and keep the terminal visible in case it needs a restart.

1. **Pick Match 5, Player 0 (pros vs real opponents).** Say what is on screen: heart rate over time, the baseline from the first minutes (89.2 bpm), skin-conductance peaks (1.19 per minute), and the kills, deaths and assists (5 / 1 / 4).
2. **Switch markers on.** Point at the first kill at about 2.9 minutes, which coincides with a heart-rate spike. Say this is a validity check that heart rate follows the game, not proof of pressure.
3. **Compare with Match 4, Player 0 (pros vs bots).** Baseline 82.2 bpm, 1.40 peaks per minute. Say the baseline was already higher against real opponents, which is why the first-minutes baseline failed.
4. **Show the gold-lead panel.** In Match 5 the team finished about 16,000 gold ahead. Say a closer game did not reliably raise heart rate in the pilot, so this is context only.
5. **Open the "Bots vs real opponents" tab.** One line per player: mental load and heart rate rose for all 10 players, skin conductance did not.
6. **Close with the limits:** 10 players, bots are not a pure skill difference, mental load is a proxy, and the code has 44 automated tests.

**If the live demo fails:** show `plots/hr_example.png`, `plots/event_locked.png` and `plots/paired_core.png` from the project folder, and say the dashboard shows the same things interactively.

**Do not say:** that this proves pressure hurts performance, or that skin conductance is useless. Say "no difference found in this data".
