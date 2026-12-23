# Source register

**Criteo AI Lab · Uplift Prediction Dataset v2.1.** Read the [publisher’s overview](https://ailab.criteo.com/criteo-uplift-prediction-dataset/) and [official dataset card](https://huggingface.co/datasets/criteo/criteo-uplift). The pipeline obtains [the versioned gzip](https://huggingface.co/datasets/criteo/criteo-uplift/resolve/main/criteo-research-uplift-v2.1.csv.gz) directly from the Criteo account.

| Source property | Value |
|---|---|
| Compressed size | 311,422,618 bytes |
| SHA-256 | `2716e1bf0fd157a93b5bf86924d9088419dfbac2022c6cd90030220634f616dc` |
| Users | 13,979,592 |
| Assigned to targeting | 11,882,655 |
| Assigned to control | 2,096,937 |
| Visits | 656,929 |
| Conversions | 40,774 |
| Recorded exposures | 428,212 |

The source combines several randomized advertising experiments. Criteo anonymized and projected user features and applied non-uniform subsampling. The dataset version identifies the file, not the date of the campaigns. The file provides no campaign IDs, timestamps, ad costs, margins or actual transaction amounts.

| Column | Interpretation | Use |
|---|---|---|
| f0 through f11 | Anonymous numeric features | Only inputs used at ranking time |
| treatment | Assignment to targeting (1) or control (0) | Training arms and effect estimation |
| conversion | Binary conversion event | Primary endpoint |
| visit | Binary site visit | Secondary endpoint |
| exposure | Ad actually served | Audit only |

## Published tables

- [experiment.csv](../outputs/experiment.csv) gives counts for each split and assignment arm.
- [balance.csv](../outputs/balance.csv) compares feature means in the holdout. Standardized difference divides their difference by the square root of the average within-arm variance.
- [cells.csv](../outputs/cells.csv) contains counts and outcomes by two rank bins and assignment. Rank 1 is the highest-scoring 5%.
- [adjusted_cells.csv](../outputs/adjusted_cells.csv) stores sample size, sum and sum of squares of adjusted scores for each two-dimensional rank cell, plus the count of clipped assignment probabilities.
- [policies.csv](../outputs/policies.csv) contains three analysis views, three policies and 20 reach levels. Estimates are incremental events per 100,000 eligible people. The targeted and control fields are unadjusted observed rates even for the adjusted view. The random benchmark uses the entire holdout for estimating rates. Contrast columns subtract the named comparator.

Criteo’s [CC BY-NC-SA 4.0 license](https://creativecommons.org/licenses/by-nc-sa/4.0/) applies to the dataset. Aggregated adaptations retain that license. Raw observations and model scores remain local.
