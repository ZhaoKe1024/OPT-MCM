# Summary of New Experiments of Rebuttal phase

> This document organizes the experiments newly added/supplemented in the rebuttal into concise descriptions and result tables, grouped by theme.

Overview of new experiments:

- **§1 Evaluation Validity**: expert-alignment recalculation (1.1); per-task consistency extended to 17 tasks (1.2, with two ablations: de-surface and de-baseline); adjacent-level discrimination (1.3); six-route route invariance (1.4); CPMCM2026D held-out route (1.5).
- **§2 Data Contamination & Scope**: CPMCM2026D held-out sample (2.1); clarification of the role of Task Analysis (2.2).
- **§3 Scale & Near-Real-World Grounding**: task-scale statistics (3.1); near-real-world provenance audit (3.2).
- **§4 LLM Dependence**: evaluator-backbone sensitivity (4.1); execution-budget profiles (4.2).
- **§5 Significance**: category-level paired t-tests (5.1).

---

## §1 Evaluation Validity, Expert Alignment, and Fine-Grained Discrimination (Reviewers yrk1, Ch7x, qdJC)

### 1.1 Expert-alignment recalculation

Following Reviewer yrk1's suggestion, we recalculated the correlation using the 14 baseline means in Table 6, excluding the two OPT-MCM summary rows.

| Metric | OPT-MCM | MM-Bench |
| --- | ---: | ---: |
| Pearson | 0.9249 | 0.9196 |
| Spearman | 0.7415 | 0.7099 |

Conclusion: after excluding the two high-scoring reports, OPT-MCM's Pearson increased while its Spearman decreased, indicating that these two samples had a substantial influence on the correlation estimates.

### 1.2 Extension to all 17 tasks (per-task consistency)

Experts scored the reports of 14 baselines from all 17 CUMCM tasks using the official rubrics (CPMCM is excluded since it has no officially published guidelines), under the per-task Spearman metric (Spearman within each task across solvers, averaged over tasks; n=235, 17 tasks).

| Metric | OPT-MCM vs Expert |
| --- | ---: |
| per-task Spearman mean | 0.418 |
| bootstrap 95% CI | [0.296, 0.542] |
| one-sample t-test | p < 0.0001 |

Up to 0.7–0.9 on rubric-aligned tasks:

| Task | per-task Spearman |
| --- | ---: |
| 2017D | 0.82 |
| 2018B | 0.80 |
| 2023D | 0.73 |
| 2025A | 0.70 |
| 2025C | 0.68 |

The case study (Table 2) exceeds the 17-task mean because it additionally uses 5-repeat aggregation to suppress single-rating noise (0.741 is the "denoised upper bound"); the single-rating 17-task estimate is a conservative 0.418.

**Ablation A — de-surface (writing + highlights):** the official total score includes "writing (10 pts) + highlights (10 pts)" surface dimensions, whereas OPT-MCM is a pure obligation evaluator with no surface component. After aligning the dimensions (surface set to 0):

| Metric | With surface | Without surface |
| --- | ---: | ---: |
| OPT-MCM − Expert bias | −11.49 | −1.53 (nearly unbiased) |
| Change in ranking agreement | — | pooled +0.001 / per-task −0.005 (negligible) |

Conclusion: OPT-MCM's "underestimation" stems almost entirely from its by-design exclusion of surface dimensions; it aligns closely with experts on the substantive dimensions.

**Ablation B — de-baseline:** variance decomposition shows OPT-MCM's between-task variance is 46.3% (MM-Bench only 21.8%), and its task-difficulty baseline barely correlates with the experts' (Spearman 0.16). After subtracting each score's task mean (removing the task baseline):

| Metric | Before de-baselining | After de-baselining |
| --- | ---: | ---: |
| pooled correlation | 0.229 | 0.436 |

Conclusion: the "low" pooled correlation is an artifact of task-specific scores being non-comparable across tasks, not a scoring-capability deficiency.

### 1.3 Adjacent-level discrimination

Ordering accuracy and paired score differences between adjacent quality levels in the controlled-quality validation set:

| Adjacent levels | Ordering accuracy | Score difference (mean, 95% CI) |
| --- | ---: | ---: |
| Unsuccessful → Poor | 63.5% | +2.80 [0.12, 5.47] |
| Poor → Average | 90.4% | +8.62 [6.37, 10.86] |
| Average → Good | 61.5% | +1.00 [−0.57, 2.57] |
| Good → Outstanding | 57.7% | +1.47 [−0.77, 3.71] |

Conclusion: all four adjacent pairs are correctly ordered more than half the time, with the strongest discrimination between Poor and Average. The weak high-end discrimination stems from the sample generator — "Good" samples use only L-series "softening" (weakening assumptions / shallow analysis / vague injections, no hard flaws), and "Average" shares L1/L2/L3 with "Good" while M1's intensity is ignored, so the two levels overlap heavily; only "Poor" introduces the H2 "data fabrication" hard flaw, producing the sharp boundary.

### 1.4 Six-route route invariance

| Route | Key criterion scores | Notes |
| --- | --- | --- |
| Direction 06 | A03 (Diversion Rules) = 5/20; conservativeness criteria 92/95 | Permits upward water flow, deviating from "diversion only horizontal/downward"; the main factor in the Expert's severe penalty (56.80) |
| Direction 04 | A10/A11/A13 = 4/12, 5/15, 6/18 | Non-strict lower bounds, earliest-arrival only, missing flow-balance constraints; final score 78.18 |

Conclusion: the ranking reversal stems from differences in evaluation-dimension emphasis; "route invariance" means evaluating heterogeneous solution paradigms without requiring a particular formulation, not identical scores across routes.

### 1.5 Held-out route (CPMCM2026D)

A newly released OR problem CPMCM2026D, six routes plus one task-level rubric, five independent evaluations:

| Evaluation target | Score |
| --- | ---: |
| OPT-MCM rubric | 65.57 ± 4.66 |
| MM-Bench rubric | 74.42 ± 6.92 |
| Expert assessment | 62.49 ± 7.99 |
| Human-written report (held-out, 90+ pages) | 73.85 ± 5.85 (p=0.03) |

Conclusion: the human held-out sample scores higher than the mean of the generated routes, providing evidence that the rubric does not inflate scores due to memorization or because evaluation and solving share the same LLM backbone.

---

## §2 Data Contamination and the Scope of Evaluation (Reviewers bQvC, qdJC)

### 2.1 Clarification of data contamination

- Even the strongest models reach only ~50–60 points, suggesting substantial challenges remain on historical tasks.
- The new CPMCM2026D (privately emailed 2026-09-23) provides a more recent evaluation setting.
- The human held-out report scores higher than the generated routes, suggesting the rubric recognizes report-specific quality rather than inflating scores.

### 2.2 The role of Task Analysis

The baseline agents do not receive the shared structured task analysis when generating solutions (their task understanding is not artificially restricted); the analysis stage only decomposes the task and organizes information, providing no problem-solving strategies.

---

## §3 Benchmark Scale and Near-Real-World Grounding (Reviewers Ch7x, qdJC)

### 3.1 Task scale and extensibility

| Statistic | Count |
| --- | ---: |
| Task rubrics | 36 |
| Solution routes | 187 |
| Evaluable criteria | 1,362 |
| Key checks | 5,363 |
| Failure modes | 4,797 |

### 3.2 Near-real-world provenance audit

| Task | Real-world source |
| --- | --- |
| 2022B / 2022D | Huawei- / ZTE-related problems |
| 2018F | China Eastern Airlines + Shanghai Pudong International Airport (modified data) |
| 2023D | Government documents and historical statistics |
| 2025B | Measurements from operational wireless base stations |
| 2025D | Meteorological observations from multiple sensing systems |
| 2026 flood scenario | Underground logistics in Nanjing + UAV coordination |

"Near real-world" = real-world grounding + controlled abstraction: tasks retain practical context and modeling choices while providing the data required for reproducible evaluation.

---

## §4 LLM Dependence and the Impact of Task Analysis (Reviewers Ch7x, qdJC, yrk1)

### 4.1 Evaluator-backbone sensitivity

Replicated the experiment with GPT-6-sol and compared against DeepSeek:

| Metric | Value |
| --- | ---: |
| Pearson | 0.8357 |
| Spearman | 0.8747 |

Both evaluators show a monotonically increasing trend: unsuccessful < poor < average < good < outstanding, indicating the discrimination behavior is not exclusive to the original evaluator backbone.

### 4.2 Execution-budget profiles

| Agent category | Execution time | Tokens | Other |
| --- | ---: | ---: | --- |
| Workflow-based | 1463–1776 s | 2–2.5 M | fewer |
| Autonomous + workflow | 823–925 s | 4.28–5.09 M | 3.1–4.8 failed attempts/retries |
| Coding | mean 711 s | — | mean 72 tool calls, more failures/retries |

---

## §5 Statistical Significance (Reviewers yrk1, Ch7x)

### 5.1 Category-level paired t-tests

Grouping methods by category (averaging within each category per task), the autonomous-agent-plus-methodology category versus the others:

| Comparison | Δ | p |
| --- | ---: | ---: |
| vs Coding agents | +5.8 | 4.40 × 10⁻⁵ |
| vs Autonomous agents | +6.1 | 0.0045 |
| vs Manually designed workflows | +18.0 | 0.0002 |

Conclusion: supports a category-level difference, but does not establish that every methodology-augmented agent outperforms every coding/autonomous agent, nor resolve the small differences between the top individual methods.
