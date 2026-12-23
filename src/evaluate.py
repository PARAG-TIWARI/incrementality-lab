"""Compare equally sized targeting rules with paired, held-out uncertainty."""

from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path("outputs")
POLICIES = ["uplift", "response", "random"]


def estimate(cells, outcome, depth, policy):
    """Influences for the two possible binary outcomes in each aggregate cell."""
    eligible = (
        np.ones(len(cells), bool)
        if policy == "random"
        else cells[policy].to_numpy() <= depth
    )
    n = cells.users.to_numpy()
    y = cells[outcome].to_numpy()
    influence = np.zeros((2, len(cells)))
    scale = 100000 * depth / 20
    result = {}
    for arm, name, sign in [(1, "targeted", 1), (0, "control", -1)]:
        mask = (cells.arm.to_numpy() == arm) & eligible
        count = n[mask].sum()
        if count <= 0:
            raise ValueError("Missing comparison arm")
        rate = y[mask].sum() / count
        result[name] = rate
        result[name + "_n"] = int(count)
        for value in (0, 1):
            influence[value, mask] = sign * scale * (value - rate) / count
    result["incremental"] = scale * (result["targeted"] - result["control"])
    return result, influence


def evaluate(cells):
    if (
        cells.duplicated(["uplift", "response", "arm"]).any()
        or cells.isna().any().any()
    ):
        raise ValueError("Invalid joint ranks")
    rows = []
    for outcome in ["conversions", "visits"]:
        y = cells[outcome].to_numpy()
        counts = np.array([cells.users.to_numpy() - y, y])
        if counts.min() < 0:
            raise ValueError("Impossible event counts")
        for depth in range(1, 21):
            scores = {p: estimate(cells, outcome, depth, p) for p in POLICIES}
            for policy, (record, influence) in scores.items():
                row = dict(metric=outcome, reach=depth * 5, policy=policy, **record)
                for key, baseline in [
                    ("estimate", None),
                    ("vs_random", "random"),
                    ("vs_response", "response"),
                ]:
                    effect = record["incremental"]
                    delta = influence
                    if baseline:
                        effect -= scores[baseline][0]["incremental"]
                        delta = delta - scores[baseline][1]
                    se = np.sqrt((counts * delta**2).sum())
                    row[key] = effect
                    row[key + "_low"] = effect - 1.96 * se
                    row[key + "_high"] = effect + 1.96 * se
                rows.append(row)
    return pd.DataFrame(rows).drop(columns="incremental")


def adjusted(cells, report):
    """Paired AIPW policy contrasts at fixed empirical ranking thresholds."""
    n = cells.n.sum()
    records = []
    for d in range(1, 21):
        weights = {
            "random": np.full(len(cells), d / 20),
            "uplift": (cells.uplift.to_numpy() <= d).astype(float),
            "response": (cells.response.to_numpy() <= d).astype(float),
        }
        for key, w in weights.items():
            result = {"metric": "adjusted", "policy": key, "reach": 5 * d}
            for label, base in [
                ("estimate", 0),
                ("vs_response", weights["response"]),
                ("vs_random", weights["random"]),
            ]:
                a = w - base
                mu = a @ cells.total / n
                variance = max(0, (a**2 @ cells.squares - n * mu**2) / (n - 1))
                width = 1.96 * np.sqrt(variance / n)
                for suffix, value in [
                    ("", mu),
                    ("_low", mu - width),
                    ("_high", mu + width),
                ]:
                    result[label + suffix] = 100000 * value
            records.append(result)
    return pd.DataFrame(records).merge(
        report.query("metric=='conversions'")[
            ["policy", "reach", "targeted", "control", "targeted_n", "control_n"]
        ],
        on=["policy", "reach"],
        validate="one_to_one",
    )


def main():
    cells = pd.read_csv(OUT / "cells.csv")
    audit = pd.read_csv(OUT / "experiment.csv")
    expected = audit.query("split=='test'").set_index("arm")
    for column in ["users", "visits", "conversions"]:
        if not cells.groupby("arm")[column].sum().equals(expected[column]):
            raise ValueError("Holdout reconciliation failed: " + column)
    report = evaluate(cells)
    adj = pd.read_csv(OUT / "adjusted_cells.csv")
    if adj.n.sum() != cells.users.sum():
        raise ValueError("Adjusted count mismatch")
    report = pd.concat([report, adjusted(adj, report)], ignore_index=True)
    report.to_csv(OUT / "policies.csv", index=False, float_format="%.10f")
    print(
        report.query("metric=='conversions' and reach in (10,20,30,50,100)")
        .round(4)
        .to_string(index=False)
    )


if __name__ == "__main__":
    main()
