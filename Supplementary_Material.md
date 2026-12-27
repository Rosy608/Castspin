# Supplementary Material S1: Exploratory 2AFC Pilot Study (*N* = 7)

Before adopting continuous orientation adjustment in Experiments 1 and 2, we ran an exploratory laboratory pilot (collected 2026-06-09 to 2026-06-11) testing whether dynamic rotation alters observers' reliance on cast-shadow stem versus cap geometry when discriminating illuminant direction (left vs. right) under consistent versus inconsistent shadows (Casati, 2008; Mamassian, 2004). Because five of seven observers performed near ceiling while two performed poorly, and a timing-buffer issue affected response times in one condition, we stopped recruitment at *N* = 7 and transitioned to continuous orientation-adjustment tasks. The method and reanalysis are archived here for completeness.

## Method

**Participants and apparatus.** Seven students from Soochow University (6 women, 1 man; mean age = 22.57 years) completed three sessions programmed in MATLAB (R2021b) with Psychtoolbox-3 (`Exp_static_80.m`, `Exp_dynamic_80.m`, `Exp_dynamic_200.m`). Stimuli ($400 \times 400$ px, subtending $\approx 6.7^\circ \times 6.7^\circ$ with a chinrest maintaining a viewing distance of 80 cm on a 27-inch $2560 \times 1440$ 165 Hz LCD monitor, centered on a mid-gray `[128, 128, 128]` background with a vertically matched gradient in dynamic blocks) came from a 60-frame pre-rendered bent-rod library organized into 112 separate condition folders (`{rot}/{light}/{shadow}/{angle}/0001..0060.png`).

**Design and procedure.** Each participant completed three tasks: Static 80 ms (S80, single frame `0060.png` shown for 80 ms), Dynamic 80 ms (D80, 8 frames uniformly subsampled across 60 frames over 80 ms), and Dynamic 200 ms (D200, 8 frames over 200 ms). A fully crossed 4 (rotation trajectory: RB, RF, LB, LF) $\times$ 2 (illuminant side: RL, LL) $\times$ 2 (shadow consistency: consistent Y, inconsistent N) $\times$ 7 (angular offset: $0^\circ, 15^\circ, 30^\circ, 45^\circ, 60^\circ, 75^\circ, 90^\circ$) design produced 112 cells repeated 3 times (336 trials/task across 3 blocks; 7,056 raw trials total). Each trial consisted of a 500 ms fixation cross, stimulus presentation (80 or 200 ms), a 200 ms pattern mask, and a 2AFC keypress indicating whether the light source originated from the left (`F`) or right (`J`). On inconsistent-shadow (`N`) trials, responding according to the true illuminant (termed *stem-matching rate* in the original analysis code) is numerically identical to accuracy.

## Results and Timing Audit

Reanalysis of the raw `.mat` files (`data/01_stick_7subj/analysis/analyze_stick.py`) showed that the original summary excluded trials with $\text{RT} < 100\text{ ms}$ (leaving 5,966 of 7,056 trials), primarily in D200: 35.9% of D200 trials (845/2,352; 10th percentile RT = 23 ms) fell below 100 ms, compared with 9.4% in D80 (221/2,352) and 1.0% in S80 (24/2,352). Accuracy on these sub-100 ms D200 trials (86.3%) was slightly higher than on normal-RT D200 trials (84.0%), indicating early keypresses buffered before RT timer onset rather than random guessing. Accordingly, D200 response times were excluded, while accuracy remained interpretable.

Under the original $\text{RT} \ge 100\text{ ms}$ filter (5,966 trials), overall accuracy was 84.3% (S80), 88.3% (D80), and 84.0% (D200). On inconsistent-shadow trials (Fig. S1A), mean illuminant-discrimination accuracy was 82.9% (*SD* = 23.1%) in S80, 87.9% (*SD* = 17.7%) in D80, and 86.2% (*SD* = 20.1%) in D200. Across all seven offsets, the $+5.0$ percentage-point advantage of D80 over S80 was not significant ($t(6) = 2.02$, $p = .090$, $d = 0.76$; D200 vs. S80: $+3.3\%$, $t(6) = 1.98$, $p = .094$; D200 vs. D80: $-1.7\%$, $t(6) = -1.59$, $p = .163$). A cell-level sign test across 7 participants $\times$ 7 angles showed directional consistency (26/34 positive non-tied cells, two-sided $p = .0029$), and participant-mean correct RTs were faster in D80 than S80 ($M = 291$ vs. $357$ ms, $\Delta = -67$ ms, $t(6) = -2.60$, $p = .041$, $d = -0.98$), whereas accuracy reached significance only on a post-hoc subset of angles ($45^\circ + 75^\circ$: $+7.1\%$, $t(6) = 2.69$, $p = .036$). Individual variability was large (Fig. S1B): five participants performed near ceiling (88.6%–100.0%), while `S05` performed near chance (36.5% / 50.0% / 43.4%) and `S06` performed lower than the rest (67.9% / 82.1% / 78.0%).

![Supplementary Figure S1: Pilot Feasibility Study Results](figures/figS1_pilot_stick.png)

**Fig. S1** *Exploratory pilot study (N = 7): 2AFC illuminant-direction accuracy on inconsistent-shadow trials.* **A** Group mean accuracy across angular offsets ($0^\circ$–$90^\circ$) for Static 80 ms (S80), Dynamic 80 ms (D80), and Dynamic 200 ms (D200); error bars show $\pm 1$ within-subjects Cousineau–Morey SE (Morey, 2008). **B** Individual participant trajectories showing ceiling performance in five observers, lower performance in `S05` and `S06`, and sub-100 ms RT rates across tasks.

---

## References

Casati, R. (2008). The copycat solution to the shadow correspondence problem. *Perception*, *37*(4), 495–503. https://doi.org/10.1068/p5588

Mamassian, P. (2004). Impossible shadows and the shadow correspondence problem. *Perception*, *33*(11), 1279–1290. https://doi.org/10.1068/p5280

Morey, R. D. (2008). Confidence intervals from normalized data: A correction to Cousineau (2005). *Tutorials in Quantitative Methods for Psychology*, *4*(2), 61–64. https://doi.org/10.20982/tqmp.04.2.p061
