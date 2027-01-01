# Questions your teacher may ask - with honest answers from your actual work

Say only what the code and results support. "I haven't tested that yet, my plan is..." is always a safe answer.

## About what you built
**1. What did you do?**
I loaded the Smerdov eSports dataset (110 player-matches), built an index and data-quality checks, computed three pressure measures (heart-rate pressure, skin-conductance peaks per minute, survey mental load), compared bots vs real opponents for each player, and built a dashboard.

**2. Why bots vs real opponents?**
The dataset has no numeric skill gap, but the authors had each team play bots (weak) and real players picked by matchmaking to be of similar skill. That is a natural weak-vs-matched contrast. It is a proxy, not a measured skill gap.

**3. Does this prove your hypothesis?**
No. It shows the measures behave sensibly on real data: all 10 players reported higher mental load and showed higher heart-rate elevation against real opponents. It cannot separate pressure from match length, difficulty or losing, and I haven't measured objective performance yet.

## About the measures
**4. How is HR_Pressure computed, and what went wrong?**
(HR - baseline) / baseline x 100, baseline = mean of the first 4 minutes. The recordings start at match start, so there is no true rest. Players' baseline was already higher against real opponents (+2.7 bpm, 9 of 10 players), so the baseline absorbed the effect and HR_Pressure barely separated the conditions (p = 0.19). Measuring against each player's own resting level (5th percentile of their data) did show it (13.0% vs 18.2%, 10 of 10). My own data collection will use a real pre-match rest period.

**5. Why convert the GSR data?**
The file stores skin resistance in ohms. More arousal means lower resistance, so peaks would point downward. I use conductance (1e6 / ohms) so that a stress response is a rise.

**6. How did you choose the peak-detection settings?**
From the data: of 9,903 candidate peaks the median stood out by only 0.6% of the signal level, which is noise. I kept peaks that stand out by at least 3% of the player's median level, with 5 s smoothing and 5 s minimum spacing. They are judgement calls; I checked 1% and 5% and the conclusion did not change.

**7. Skin conductance showed nothing. Why?**
Peaks per minute were 0.98 vs 0.97. Possible reasons: low-cost sensor, data already smoothed, untested detector, or no real difference. I can't tell which, so I report it as "no difference found".

**8. What is mental_load and why is it a proxy?**
A 1-5 survey item. The survey has no pressure or stress question, so it is the closest available. A busy, complex game can raise mental load without pressure.

## About the statistics
**9. Why compare each player with themselves?**
Players differ a lot (raw GSR ranged from about 14,600 to 115,000 ohms). Averaging each player's matches in each condition gives 10 paired comparisons and avoids counting repeated matches as independent evidence.

**10. What does p = 0.002 mean here?**
With 10 players, an exact Wilcoxon test cannot give a smaller p-value than 2/1024. It means all 10 players moved the same direction. It is not strong proof of size or cause.

**11. Didn't you run many tests?**
Yes, about ten measures. The headline results (mental load, heart rate vs own rest) are at the best possible value for n = 10, but this is a pilot, not a confirmed result.

## About data and confounds
**12. What data problems did you find?**
13 of 110 heart-rate files are missing, 3 more are all zeros (sensor failed), and 5 cover under 90% of the match (one at 89.96%), leaving 89 usable. One survey is missing.

**13. What else could explain your result?**
Real-opponent matches were much longer (28 vs 16 min), harder and mostly lost (4 wins, 8 losses; all 10 bot matches were won). Opponents also differ as humans vs software, and teams could communicate.

**14. How do pros and amateurs differ?**
Amateurs showed more heart-rate elevation against real opponents (22% vs 14%), but with 5 players per team it is not significant (p = 0.056).

## About novelty and next steps
**15. What is new compared with the dataset paper?**
The paper reports the mental-load difference and studies team synchrony. I add heart-rate and skin-conductance pressure indices, a data-quality pipeline, and the finding that an in-match baseline is unreliable. I haven't verified that no other paper did similar analysis.

**16. What next?**
Collect own data with a pre-match rest baseline, a direct pressure questionnaire and a numeric skill rating; use kills and deaths from replay.json as objective performance; then test one pressure-reduction method.

## Code questions
**17. What does find_peaks do?** Finds local maxima; `prominence` keeps only peaks that rise clearly above their surroundings; `distance` stops one response being counted twice.
**18. What is the rolling mean for?** It averages neighbouring seconds to remove jitter before peak detection.
**19. What if a heart-rate file is missing?** `loader` returns None, `hr_is_usable` flags it, and the dashboard shows a warning instead of crashing (tested for missing, all-zero and low-coverage files).

## Day 4 questions
**20. How do you know replay player 0 is the same person as sensor player 0?**
The replay's `teams.participants` always covers players 0 to 4 (team id 100 in 19 matches, 200 in 3). As a check, self-rated performance correlates 0.71 with KDA under this mapping, against 0.53 on average for random within-match mappings. That is moderate support, not proof.

**21. Is the heart-rate result just because real matches were longer?**
No. I repeated it on the first 12 minutes of every match (the shortest is 725 s). Heart rate vs the player's own rest level was 12.6% against bots and 16.9% against real opponents, higher for all 10 players. A mixed model controlling for communication gave +4.3 points (95% CI 0.3 to 8.4).

**22. Performance is much lower against real opponents. Does that show pressure hurts performance?**
No. Real opponents are stronger than bots, so lower performance is expected. The fairer test is within a condition, and there I found no robust link between arousal and performance.

**23. You ran 20 correlations. One was significant.**
Heart rate vs minions killed at 12 minutes (rho -0.27, p = 0.012). With 20 tests one false positive is expected by chance, and it does not survive correction (0.05 / 20). I report it as exploratory only.

**24. What does the event-locked analysis show?**
Heart rate rises about 1 bpm after the player's own kills (9 of 10 players) and after deaths (not significant). It starts before the event because the fight begins earlier. It is a validity check that heart rate tracks the game, not evidence of pressure. Skin conductance showed no response.

**25. Did you find that closer games raise heart rate?**
No reliable evidence. Per-player slopes are about zero (p = 0.92). A pooled minute-level model gave p = 0.025, but minute data are autocorrelated, so that is optimistic and I trust the player-level result.

**26. So what is your conclusion?**
Partial support: real opponents go with higher heart-rate elevation and mental load, not explained by match length. I found no evidence that arousal predicts worse performance, and skin conductance did not separate conditions. Next I need my own data with a pre-match rest baseline and a numeric skill rating.

## Effect size and planning questions
**27. How big is the effect and how sure are you?**
Heart rate against real opponents was 4.3 percentage points higher than against bots (bootstrap 95% CI 2.7 to 5.9, effect size 1.5), higher for all 10 players. It barely moves under 8 alternative analysis choices (3.9 to 4.6) and leaving out any one player (3.8 to 4.7). A mixed model gives a much wider interval (0.3 to 8.4), so I report both. It is still 10 players.

**28. How many participants will you need?**
For the heart-rate contrast in a paired design at 80% power: 6 if the pilot effect is real, 10 if it is at the low end of its interval, 16 if the true effect is half the pilot's, 34 for a moderate effect. Pilot effects are usually overestimated, so I plan 16 to 20. Testing whether arousal predicts performance would need more.

**29. Why didn't you build the composite pressure index?**
Within the same player the three measures hardly correlated (heart rate vs skin conductance +0.11, heart rate vs mental load -0.09, skin conductance vs mental load -0.10, all p > 0.3), so combining them would not be justified. I would build it only if they converge in my own data.

**30. Your title says "and Reducing", but you haven't tested reduction.**
Correct. Slide 4 marks it as a later phase, not yet tested. The semester's work is measurement; reduction depends on having a measure that works.

**31. Did you pick the analysis settings to get this result?**
I checked 8 variants (different resting-level definitions, windows, median vs mean, raw bpm) plus leave-one-out and each team alone. None changed the conclusion. The first-12-minute window is the longest that exists in every match (the shortest is 725 s).

## Code quality
**32. How do you know your code is correct?**
Four layers. (1) 44 automated tests: formulas on synthetic signals with known answers, the loader on a small fake dataset, and integrity checks on the real data (110 player-matches, mental load 1.20 vs 3.39 as in the dataset paper, every kill matched by an opposing death in all 22 matches). (2) I injected 7 deliberate bugs and the tests caught all 7, so they are not decorative. (3) Rerunning everything gives byte-identical output files. (4) The dashboard was run headlessly through 10 edge cases. What tests cannot show is whether the measures actually capture pressure; that is a separate question and my results on it are partial.

**33. Why are the settings in a config file?**
Every choice (4-minute baseline, 3% peak threshold, 12-minute window, 10,000 bootstrap resamples) is visible in one place and can be changed to check robustness. Moving them there changed no results, which I verified by comparing all output files before and after.

## Quick facts to know cold
22 matches | 10 players (5 pro, 5 amateur) | 110 player-matches | 10 bot matches (all won) | 12 real matches (4 won) | 89 usable heart-rate files
