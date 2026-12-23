# Analytical design

## Question and unit

Estimate the incremental conversions associated with offering targeting to a fixed share of an eligible audience, relative to offering no targeting. Compare response, uplift and random selection at identical capacity. The default 20% is an illustrative operating point. No threshold was chosen by maximizing a holdout result.

The treatment variable is assignment to targeting. Actual ad delivery depends on behavior after assignment. Using delivery as treatment or a model feature would change the comparison. Visits are a separate secondary outcome.

## Split, scoring and ranking

The ingestion query uses one ordered reader, assigns source row numbers and hashes each row number with seed 2026. Buckets 0–59 train models. Buckets 60–99 are scored without refitting. This is a random row split because the source lacks timestamps and campaign identifiers. It does not establish generalization to future campaigns.

Three LightGBM binary classifiers use the same 12 anonymized inputs and fixed configuration (65 boosting rounds, learning rate 0.08, 15 leaves, at least 1,500 observations per leaf). Two model conversion separately in each arm. A third models assignment probability in the released sample. No outcome, assignment, exposure or generated ID enters the model feature matrix.

Write the two conversion predictions as $m_1(X)$ and $m_0(X)$. Rank by $m_1$ for response and $m_1-m_0$ for uplift. SQL NTILE assigns 20 equally sized bins, using an independent deterministic row hash to break ties. Bin counts differ by at most one. The 20% selection takes bins 1–4. All visits analyses keep these conversion rankings fixed.

## Estimators

At reach $r$ expressed as a fraction, the raw estimate is the difference in observed outcome rates between assigned and control users inside the selected set, multiplied by $100000r$. Random targeting uses the full-sample rate difference at the same reach. This benchmark is the expectation over random draws.

For the adjusted conversion comparison, $A$ is assignment, $Y$ is conversion and $e(X)$ is the predicted chance of assignment clipped to [0.02, 0.98]. No predictions required clipping in the published run. The augmented inverse probability weighted (AIPW) score is

$$
S_i=m_1(X_i)-m_0(X_i)+
\frac{A_i(Y_i-m_1(X_i))}{e(X_i)}
-\frac{(1-A_i)(Y_i-m_0(X_i))}{1-e(X_i)}.
$$

For a policy with selection weight $w_i$, report $100000$ times the sample average of $w_i S_i$ over **all** held-out users. The weight is one inside the selected set and zero otherwise. For random targeting it is $r$ for everyone. Under overlap, consistency and conditional exchangeability, AIPW is robust to misspecification of either the outcome models or the assignment model if the other component is correctly specified. Those assumptions cannot be fully verified here.

Criteo’s sampling can distort the original treatment effect even if features appear balanced. Adjustment is a sensitivity analysis within the released sample. It cannot reconstruct the original randomized population or prove how a future campaign will behave.

## Uncertainty

For adjusted comparisons, compute a paired contrast by replacing $w_i$ with the difference between two selection weights. Joint rank cells preserve both the sum and squared sum of scores, enough to recover the paired sample variance. For raw effects, use the within-arm residual divided by that arm’s selected sample size and multiplied by the signed scale. Subtract the two rules’ per-user contributions before summing squares. This accounts for customers selected by both rules.

Intervals are estimate ± 1.96 standard errors. They condition on fitted models and empirical rank cutoffs, assume independent users, and do not cover campaign clustering, training variation, sample-selection bias or simultaneous searches over 20 thresholds. The holdout contains 16,264 conversions. Estimated negative effects remain possible and are not truncated in the calculations.

## Costs

For 100,000 eligible users, a reach of 20% means 20 groups of 1,000 selected users. Net contribution equals estimated incremental conversions times marginal contribution per conversion less the number of groups times cost per 1,000. The slider charges for selection, not delivered impressions. Inputs are hypothetical and the interval holds both fixed. At 20% reach, $40 margin and $100 cost per thousand, response targeting yields about $1,702. The break-even cost is about $185 per thousand.

## Power BI

Open [Incrementality.pbip](../powerbi/Incrementality.pbip) and refresh the embedded Power Query table. The model includes 60 adjusted rows, one per policy and reach. A slicer, four cards, a line chart and a bar chart use [six DAX measures](../powerbi/measures.dax). Select a single reach for the cards. With no single reach selected, they use 20%. Expected values are 92.6, 76.2, 19.7 and a paired difference of 16.4.

The source and field bindings have been validated programmatically. Power BI Desktop rendering has not been verified. To reconstruct the report, import [policies.csv](../outputs/policies.csv), filter metric to adjusted, name the table Policies and create each DAX measure separately.

## Audit trail

The download is pinned by SHA-256 and the source totals are checked against the release. The warehouse retains original and predicted rows locally. The published joint tables reconcile to the held-out counts. Tests include a hand-calculated rate difference, malformed counts, matched bin sizes, equality at 100% coverage and reconstruction of all 180 estimates from aggregates.
