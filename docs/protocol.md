# Proposed validation experiment

**Decision.** Determine whether to replace response targeting with uplift targeting at fixed 20% reach. Keep the existing response rule unless the challenger shows a practically useful gain with acceptable cost and guardrails.

1. Freeze eligibility, exclusions, spending limits, scoring code and models before enrollment. Use a fresh population with no overlap with model training.
2. Assign users persistently 50/50 within market and device strata. Rank users within each arm in the same time batches and target 20%. Apply the same creative, frequency cap and buying constraints.
3. Count at most one conversion per randomized user in a predeclared 14-day window. This window is a proposed design choice, not a property of the Criteo file. Analyze users as assigned. Report the difference in conversions per 100,000 eligible users and a two-sided 95% interval.
4. Check assignment ratios, sample contamination, delivery, spend per eligible user, opt-outs and conversion tracking. Investigate broken randomization before interpreting effects. If interference is likely, randomize clusters and redo the power calculation.
5. Estimate baseline conversion from the intended population. Choose the minimum detectable effect from unit economics. Fix the sample size before starting. Do not stop early for favorable results. Wait through the full follow-up window.
6. Compare actual net contribution and guardrails with agreed thresholds. A head-to-head test measures the difference between rules. To measure absolute incrementality, design and power an additional no-targeting arm separately.

The dashboard uses a normal approximation for two independent proportions with equal allocation, 80% power and a two-sided 5% test. For baseline p, alternative q, and mean m, the per-arm sample is the ceiling of

$$
n = \frac{(1.959964\sqrt{2m(1-m)}+0.841621\sqrt{p(1-p)+q(1-q)})^2}{(q-p)^2}.
$$

Enrollment days are rounded up. They exclude follow-up time. The calculator assumes independent users, complete measurement and no attrition.
