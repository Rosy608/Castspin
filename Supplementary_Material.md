# Supplementary Material: CastSpin Behavioral Validation

## Section S1: Preliminary 2AFC Illuminant-Discrimination Feasibility Study (*N* = 7)

Before adopting continuous orientation adjustment in the Pilot Study and Validation Experiment, we ran a small preliminary laboratory test (collected 2026-06-09 to 2026-06-11) examining whether dynamic rotation alters observers' reliance on cast-shadow stem versus cap geometry when discriminating illuminant direction (left vs. right) under consistent versus inconsistent shadows (Casati, 2008; Mamassian, 2004). Because five of seven observers performed near ceiling while two performed poorly, and a keyboard-buffer timing issue affected response times in one condition, we stopped recruitment at *N* = 7 and switched to continuous orientation adjustment.

### Method

Seven students from Soochow University (6 women, 1 man; mean age = 22.57 years) completed three tasks in MATLAB (R2021b) with Psychtoolbox-3 (`Exp_static_80.m`, `Exp_dynamic_80.m`, `Exp_dynamic_200.m`). Stimuli ($400 \times 400$ px, $\approx 6.7^\circ \times 6.7^\circ$ at 80 cm with chinrest on a 27-inch $2560 \times 1440$ 165 Hz LCD, mid-gray `[128, 128, 128]` background) came from a 60-frame pre-rendered bent-rod library organized into 112 condition folders (`{rot}/{light}/{shadow}/{angle}/0001..0060.png`).

Each participant completed Static 80 ms (S80, single frame `0060.png`), Dynamic 80 ms (D80, 8 frames over 80 ms), and Dynamic 200 ms (D200, 8 frames over 200 ms). Crossing 4 rotation trajectories (RB, RF, LB, LF) $\times$ 2 illuminant sides (RL, LL) $\times$ 2 shadow consistencies (Y, N) $\times$ 7 offsets ($0^\circ$–$90^\circ$ in $15^\circ$ steps) yielded 112 cells $\times$ 3 repetitions (336 trials/task; 7,056 raw trials total). Each trial presented a 500 ms fixation cross, stimulus (80 or 200 ms), 200 ms pattern mask, and a 2AFC keypress (`F` = left light, `J` = right light).

### Results and Timing Audit

Reanalysis (`data/01_stick_7subj/analysis/analyze_stick.py`) showed that 35.9% of D200 trials (845/2,352; 10th-percentile RT = 23 ms) fell below 100 ms, compared with 9.4% in D80 (221/2,352) and 1.0% in S80 (24/2,352). Accuracy on these sub-100 ms D200 trials (86.3%) exceeded normal-RT D200 trials (84.0%), indicating early keypresses buffered before RT timer onset rather than guessing; accordingly, D200 RTs were excluded.

Under the $\text{RT} \ge 100\text{ ms}$ filter (5,966 trials), overall accuracy was 84.3% (S80), 88.3% (D80), and 84.0% (D200). On inconsistent-shadow trials (Fig. S1A), mean accuracy was 82.9% (*SD* = 23.1%) in S80, 87.9% (*SD* = 17.7%) in D80, and 86.2% (*SD* = 20.1%) in D200. Across all seven offsets, the $+5.0$ percentage-point advantage of D80 over S80 was non-significant ($t(6) = 2.02, p = .090, d = 0.76$; D200 vs. S80: $+3.3\%, t(6) = 1.98, p = .094$; D200 vs. D80: $-1.7\%, t(6) = -1.59, p = .163$). A cell-level sign test showed directional consistency (26/34 positive non-tied cells, two-sided $p = .0029$), and participant-mean correct RTs were faster in D80 than S80 ($M = 291$ vs. $357$ ms, $\Delta = -67$ ms, $t(6) = -2.60, p = .041, d = -0.98$). Individual variability was large (Fig. S1B): five participants performed near ceiling (88.6%–100.0%), whereas `S05` (36.5%–50.0%) and `S06` (67.9%–82.1%) performed lower.

![Supplementary Figure S1: Preliminary 2AFC Feasibility Study Results](figures/figS1_pilot_stick.png)

**Fig. S1** *Preliminary 2AFC feasibility study (N = 7): illuminant-direction accuracy on inconsistent-shadow trials.* **A** Group mean accuracy across offsets ($0^\circ$–$90^\circ$) for Static 80 ms (S80), Dynamic 80 ms (D80), and Dynamic 200 ms (D200); error bars show $\pm 1$ within-subjects SE (Morey, 2008). **B** Individual trajectories showing ceiling performance in five observers, lower performance in `S05` and `S06`, and sub-100 ms RT rates.

---

## Section S2: Pilot Study (*N* = 21 Primary / *N* = 22 Sensitivity) Full Summary

One session (`S00`) was recorded four days prior to formal pilot data collection (2026-09-10 vs. 2026-09-14) as a pre-study test run (mean RT = 0.829 s vs. 1.011 s; mean error = −4.66 vs. −2.77 frames; individual bias–offset slope = −0.085 frames/deg, vs. steepest primary slope `S09` at −0.284). Table S1 reports condition means and parallel inference for *N* = 21 and *N* = 22.

**Table S1** *Pilot Study: Mean orientation judgment bias (frames) by shadow–object angular offset and rotation speed (N = 21 primary sample; N = 22 sensitivity summary).*

| Factor / Level | Mean Bias (Frames) | SD (Frames) | Primary Inference (*N* = 21) | Sensitivity (*N* = 22) |
|---|---:|---:|---|---|
| **Shadow Offset (`angleDiff`)** | | | $F(4, 80) = 1.28, p = .286$ | $F(4, 84) = 1.31, p = .272$ |
| &nbsp;&nbsp;$0^\circ$ | −2.94 | 3.23 | | |
| &nbsp;&nbsp;$15^\circ$ | −2.51 | 4.50 | | |
| &nbsp;&nbsp;$30^\circ$ | −2.16 | 5.20 | | |
| &nbsp;&nbsp;$45^\circ$ | −2.84 | 6.13 | | |
| &nbsp;&nbsp;$60^\circ$ | −3.41 | 6.71 | Slope $= -0.0086$ frames/deg, $p = .585$, $\mathrm{BF}_{01} = 3.83$ | Slope $= -0.0120$, $p = .435$ |
| **Rotation Speed (`speedStep`)** | | | $F(3, 60) = 52.26, p < .0001$ | $F(3, 63) = 57.40, p < .0001$ |
| &nbsp;&nbsp;0 (Static, 0 frames) | +0.77 | 4.59 | | |
| &nbsp;&nbsp;1 (Slow, 9 frames) | −1.54 | 4.83 | | |
| &nbsp;&nbsp;2 (Medium, 18 frames) | −4.31 | 5.84 | | |
| &nbsp;&nbsp;3 (Fast, 27 frames) | −6.00 | 5.73 | | |
| **Interaction (`angleDiff` $\times$ `speedStep`)** | — | — | $F(12, 240) = 2.47, p = .0046$ (simple slopes $p \ge .223$) | $F(12, 252) = 1.48, p = .133$ |

---

## Section S3: Validation Experiment (*N* = 30) Supplemental Robustness Checks

Table S2 summarizes additional sensitivity, nonparametric, subgroup, and detection checks from `data/03_partD_30subj/analysis/run_analysis.py`. In addition, restricting static mismatch detection to the 26 participants tested at 500 ms (excluding `S01`–`S04` at 800 ms) yielded the same detection profile ($5^\circ$: $d' = -0.001, p = .992$; $10^\circ$: $d' = 0.181, p = .039$; $20^\circ$: $d' = 0.505, p = .0001$; paired $20^\circ$ static $-$ dynamic $= +0.260, t(25) = 1.77, p = .088$).

**Table S2** *Validation Experiment (N = 30): Supplemental robustness and subgroup checks for behavioral shadow reweighting ($w_{\text{diff}} = w_{\text{short}} - w_{\text{long}}$).*

| Check | Estimate / Summary | 95% CI | Test Statistic | *p* | Bayes Factor |
|---|---|---|---|---:|---|
| Primary ($\Delta \neq 0^\circ$, orientation-adjusted) | $w_{\text{diff}} = +0.0815$ | $[+0.0324, +0.1306]$ | $t(29) = 3.39$ | .0020 | $\mathrm{BF}_{10} = 17.91$ |
| Including $\Delta = 0^\circ$ trials | $w_{\text{diff}} = +0.0802$ | $[+0.0317, +0.1288]$ | $t(29) = 3.38$ | .0021 | $\mathrm{BF}_{10} = 17.42$ |
| Uncorrected (no orientation basis) | $w_{\text{diff}} = +0.0662$ | $[+0.0182, +0.1143]$ | $t(29) = 2.82$ | .0086 | $\mathrm{BF}_{10} = 5.13$ |
| Actively adjusted trials (`adjSteps > 0`, 83.4%) | $w_{\text{diff}} = +0.0904$ | $[+0.0321, +0.1487]$ | $t(29) = 3.17$ | .0036 | $\mathrm{BF}_{10} = 10.90$ |
| Nonparametric / robust estimators | Median $+0.0485$; HL $+0.0653$; 10% trim $+0.0629$ | Bootstrap $[+0.0381, +0.1294]$ | Wilcoxon $W = 90.0$ | .0026 | — |
| Omitting largest individual (`S05`, $+0.4386$) | *N* = 29 | — | $t(28) = 3.24$ | .0031 | $\mathrm{BF}_{10} = 12.57$ |
| Worst-case LOO (`S11`, $+0.3315$) | *N* = 29 | — | $t(28) = 3.14$ | .0040 | $\mathrm{BF}_{10} = 10.07$ |
| Illuminant `LL` only | $w_{\text{diff}} = +0.0964$ | $[+0.0149, +0.1780]$ | $t(29) = 2.42$ | .0221 | $\mathrm{BF}_{10} = 2.32$ |
| Illuminant `RL` only | $w_{\text{diff}} = +0.0698$ | $[-0.0059, +0.1455]$ | $t(29) = 1.88$ | .0695 | $\mathrm{BF}_{10} = 0.92$ |
| Paired illuminant contrast (`LL` $-$ `RL`) | $\Delta w = +0.0266$ | — | $t(29) = 0.44$ | .6634 | $\mathrm{BF}_{01} = 4.70$ |
| Offset magnitude $\|\Delta\| = 10^\circ$ only | $w_{\text{diff}} = +0.0972$ | $[-0.0023, +0.1968]$ | $t(29) = 2.00$ | .0553 | $\mathrm{BF}_{10} = 1.10$ |
| Offset magnitude $\|\Delta\| = 20^\circ$ only | $w_{\text{diff}} = +0.0782$ | $[+0.0306, +0.1258]$ | $t(29) = 3.36$ | .0022 | $\mathrm{BF}_{10} = 16.52$ |
| Paired offset contrast ($20^\circ - 10^\circ$) | $\Delta w = -0.0191$ | — | $t(29) = -0.42$ | .6750 | $\mathrm{BF}_{01} = 4.73$ |

*Note.* Exact JZS Bayes factors computed with Cauchy prior scale $r = 0.707$ (Rouder et al., 2009); bootstrap CI uses 20,000 resamples (`seed = 0`); HL = Hodges–Lehmann pseudomedian.

---

## References

Casati, R. (2008). The copycat solution to the shadow correspondence problem. *Perception*, *37*(4), 495–503. https://doi.org/10.1068/p5588

Mamassian, P. (2004). Impossible shadows and the shadow correspondence problem. *Perception*, *33*(11), 1279–1290. https://doi.org/10.1068/p5280

Morey, R. D. (2008). Confidence intervals from normalized data: A correction to Cousineau (2005). *Tutorials in Quantitative Methods for Psychology*, *4*(2), 61–64. https://doi.org/10.20982/tqmp.04.2.p061

Rouder, J. N., Speckman, P. L., Sun, D., Morey, R. D., & Iverson, G. (2009). Bayesian *t* tests for accepting and rejecting the null hypothesis. *Psychonomic Bulletin & Review*, *16*(2), 225–237. https://doi.org/10.3758/PBR.16.2.225
