# Incrementality Lab

**If you can reach only one in five customers, who should see the ad?**

[**Open the live dashboard ↗**](https://parag-tiwari.github.io/incrementality-lab/) &nbsp; · &nbsp; [37-second walkthrough](docs/Walkthrough.mp4) &nbsp; · &nbsp; [Four-page report](docs/Incrementality-Lab.pdf) &nbsp; · &nbsp; [Power BI project](powerbi/Incrementality.pbip)

[![Verify analysis](https://github.com/PARAG-TIWARI/incrementality-lab/actions/workflows/verify.yml/badge.svg)](https://github.com/PARAG-TIWARI/incrementality-lab/actions/workflows/verify.yml)
![Source rows](https://img.shields.io/badge/source_rows-13%2C979%2C592-244bcc)
![Test sample](https://img.shields.io/badge/held_out-5%2C588%2C314-121f3a)

**Parag Tiwari** · Marketing analytics · Experimentation · DuckDB SQL · Python · LightGBM · Power BI

[![Dashboard comparing three targeting rules at equal reach](docs/strategy.png)](https://parag-tiwari.github.io/incrementality-lab/)

## The decision

**Run a fresh head-to-head test of response and uplift targeting.** On Criteo’s public benchmark, ranking users by their predicted conversion rate under targeting beat ranking them by the predicted effect of the ad. At 20% reach, the difference was **16.4 additional conversions per 100,000 eligible users**. The paired 95% interval was 11.5 to 21.3.

What makes this result worth testing? Someone who is likely to buy might buy without an ad. An uplift model tries to find people who will change their behavior, but estimating the difference between two uncertain predictions is difficult. Here, the simpler ranking performed better at the example budget.

| Targeting rule | Decision score | Adjusted conversions gained per 100k | Pointwise 95% interval |
|---|---|---:|---:|
| Response | Chance of conversion if targeted | **92.6** | 82.3–102.8 |
| Uplift | Predicted conversion change from targeting | 76.2 | 67.1–85.2 |
| Random | Equal chance of selection | 19.7 | 17.6–21.9 |

All three rules select 20,000 of every 100,000 eligible users. These are estimated **additional** conversions relative to no targeting. Criteo sampled the released data non-uniformly for privacy. The original campaigns’ effects cannot be recovered.

### Try to disprove the recommendation

1. Change **Conversions · adjusted** to **Conversions · raw**. The response advantage remains, at 15.5 conversions.
2. Switch to **Visits · raw**. The paired interval for response minus uplift runs from −23.4 to +13.6 visits. Neither model has a clear lead on this outcome.
3. Set reach to **100%**. All strategies must agree because everyone is selected. The automated tests enforce this property.
4. Open **Economics** and change the contact cost. A positive effect can still lose money.

## When does more reach stop paying?

![Scenario contribution, break-even estimate and cost sensitivity matrix](docs/economics.png)

At the example margin of $40 per additional conversion and $100 per 1,000 selected, response targeting produces an estimated **$1,702** contribution at 20% reach. Expanding to 40% adds only 3.5 estimated conversions and $2,000 in costs, bringing contribution to **−$158**. The cost and margin are hypothetical inputs. The heatmap is a sensitivity analysis, not a forecast of Criteo revenue.

## What should the next experiment look like?

![Sample size and enrollment time at different minimum detectable effects](docs/design.png)

Assign eligible users 50/50 to the two policies before ranking. Target the same share in each arm. Analyze everyone assigned, including people who never saw the ad. With a hypothetical 0.30% baseline and a minimum gain of 20 conversions per 100,000, the calculator gives **2,425,608 eligible users**, or 25 enrollment days at 100,000 users daily. Allow additional time for conversions to mature. [Experiment protocol](docs/protocol.md)

## Why assignment matters

![Holdout arm sizes, conversion rates, exposure counts and standardized feature differences](docs/audit.png)

Only 171,675 of 4,752,188 users assigned to targeting in the holdout were actually exposed. Exposure occurs after assignment. Restricting the analysis to exposed users changes the population being compared.

```mermaid
flowchart LR
  X["Pre-campaign features"] --> E["Ad exposure"]
  X --> Y["Conversion"]
  A["Targeting assignment"] --> E
  E --> Y
  U["Unobserved purchase intent"] -.-> E
  U -.-> Y
```

This diagram illustrates a plausible selection mechanism. The anonymized fields cannot identify the actual cause of an exposure decision.

## From public data to a decision

```mermaid
flowchart TD
  A["Criteo v2.1 · 13,979,592 rows"] --> B["SHA-256 and DuckDB validation"]
  B --> C["Training · 8,391,278"]
  B --> D["Holdout · 5,588,314"]
  C --> E["Two conversion models"]
  C --> F["Assignment model"]
  E --> G["Score and rank holdout users"]
  D --> G
  F --> G
  G --> H["Joint rank cells and adjusted scores"]
  H --> I["Paired estimates at 20 reach levels"]
  I --> J["Interactive report and CSV"]
  I --> K["Power BI and DAX"]
```

| Follow the evidence | Repository links |
|---|---|
| Dataset, license and field definitions | [Source guide](data/README.md) · [Original data card](https://huggingface.co/datasets/criteo/criteo-uplift) |
| Source checks and SQL transformations | [Ingestion](sql/ingest.sql) · [Ranking](sql/rank.sql) · [Balance](sql/balance.sql) · [Adjustment](sql/adjust.sql) |
| Model fitting and paired uncertainty | [Training](src/train.py) · [Evaluation](src/evaluate.py) · [Equations and assumptions](docs/methods.md) |
| Downloadable evidence | [Arm counts](outputs/experiment.csv) · [Balance](outputs/balance.csv) · [180 estimates](outputs/policies.csv) |
| Reproducibility | [Analysis tests](tests/test_analysis.py) · [Browser checks](tests/browser.py) · [GitHub Actions](.github/workflows/verify.yml) |
| Power BI | [Project](powerbi/Incrementality.pbip) · [DAX](powerbi/measures.dax) · [Setup and checks](docs/methods.md#power-bi) |

## Reproduce the analysis

Open [the browser application](https://parag-tiwari.github.io/incrementality-lab/) or save [index.html](index.html) and open it offline. No server is required. To regenerate the analysis from compact aggregate tables, use Python 3.12 from the repository root.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m src.evaluate
.\.venv\Scripts\python.exe -m src.render
.\.venv\Scripts\python.exe -m src.powerbi
.\.venv\Scripts\python.exe -m unittest discover -v
Start-Process .\index.html
```

On macOS or Linux use `python3.12 -m venv .venv` and `.venv/bin/python`. To **retrain on the original data**, run `python -m src.train` before evaluation using the environment interpreter. The full build downloads about 311 MB and creates a local DuckDB database. No user-level predictions are committed.

For browser checks install Playwright, run `python -m playwright install chromium`, then `python tests/browser.py`. To regenerate the four-page report and video, install pypdf and FFmpeg and run `python -m src.presentation`. The CI workflow can also be launched manually with retraining enabled.

## Attribution and scope

Independent noncommercial study using the [Criteo Uplift Prediction Dataset](https://ailab.criteo.com/criteo-uplift-prediction-dataset/). Derived data, charts and reports are shared under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). The source was split, scored, aggregated and visualized. Font licenses are [included](src/fonts/). No employer affiliation is implied.
