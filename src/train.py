"""Recreate the experiment warehouse and anonymized ranking aggregates."""

import hashlib
import shutil
from pathlib import Path
from urllib.request import urlopen

import duckdb
import lightgbm as lgb

SOURCE = "https://huggingface.co/datasets/criteo/criteo-uplift/resolve/main/criteo-research-uplift-v2.1.csv.gz"
SHA = "2716e1bf0fd157a93b5bf86924d9088419dfbac2022c6cd90030220634f616dc"
RAW = Path("data/criteo.csv.gz")
FEATURES = [f"f{i}" for i in range(12)]
N = 13_979_592


def source():
    if not RAW.exists():
        with (
            urlopen(SOURCE, timeout=180) as response,
            RAW.with_suffix(".part").open("wb") as f,
        ):
            shutil.copyfileobj(response, f)
        RAW.with_suffix(".part").replace(RAW)
    with RAW.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != SHA:
            raise ValueError("Check the downloaded file and version before training.")


def train(db):
    db.execute("SET threads=4; SET memory_limit='2GB';")
    invalid = " OR ".join(f"{k} IS NULL OR NOT isfinite({k})" for k in FEATURES)
    flags = " OR ".join(
        f"{k} IS NULL OR {k} NOT IN (0,1)"
        for k in ("arm", "conversion", "visit", "exposure")
    )
    n, errors = db.execute(
        f"SELECT count(*), count(*) FILTER (WHERE {invalid} OR {flags}) FROM experiment"
    ).fetchone()
    if n != N or errors:
        raise ValueError("Source count or domain check failed.")
    audit = db.execute("""SELECT IF(bucket<60,'train','test') AS split,arm,COUNT(*) users,
                    SUM(visit)::BIGINT visits,SUM(conversion)::BIGINT conversions,
                    SUM(exposure)::BIGINT exposed FROM experiment GROUP BY ALL ORDER BY 1,2""").df()
    if audit.conversions.sum() != 40774 or audit.visits.sum() != 656929:
        raise ValueError("Check visit and conversion totals against the release.")
    audit.to_csv("outputs/experiment.csv", index=False)
    print(audit, flush=True)
    columns = ",".join(FEATURES)
    models = []
    for arm in [0, 1]:
        data = db.execute(
            f"SELECT {columns},conversion FROM experiment WHERE bucket<60 AND arm={arm} ORDER BY id"
        ).df()
        labels = data.pop("conversion")
        model = lgb.train(
            {
                "objective": "binary",
                "learning_rate": 0.08,
                "num_leaves": 15,
                "min_data_in_leaf": 1500,
                "num_threads": 4,
                "seed": 42,
                "deterministic": True,
                "force_col_wise": True,
                "verbosity": -1,
            },
            lgb.Dataset(data, label=labels),
            num_boost_round=65,
        )
        models.append(model)
        del data, labels
        print("Trained arm", arm, flush=True)
    db.execute(
        "CREATE OR REPLACE TABLE predictions(id BIGINT,arm TINYINT,conversion TINYINT,visit TINYINT,p0 DOUBLE,p1 DOUBLE)"
    )
    for start in range(0, N, 1_000_000):
        batch = db.execute(
            f"SELECT id,arm,conversion,visit,{columns} FROM experiment WHERE bucket>=60 AND id>? AND id<=? ORDER BY id",
            [start, start + 1_000_000],
        ).df()
        scored = batch[["id", "arm", "conversion", "visit"]].copy()
        for arm, model in enumerate(models):
            scored[f"p{arm}"] = model.predict(batch[FEATURES], num_threads=4)
        db.execute("INSERT INTO predictions SELECT * FROM scored")
    cells = db.execute(Path("sql/rank.sql").read_text()).df()
    if cells.users.sum() != audit.query("split=='test'").users.sum():
        raise ValueError("Test population mismatch")
    cells.to_csv("outputs/cells.csv", index=False)
    print("Saved", len(cells), "cells", flush=True)


def diagnostics(db):
    balance = db.execute(Path("sql/balance.sql").read_text()).df()
    balance.to_csv("outputs/balance.csv", index=False, float_format="%.10f")
    columns = ",".join(FEATURES)
    data = db.execute(
        f"SELECT {columns},arm FROM experiment WHERE bucket<60 ORDER BY id"
    ).df()
    labels = data.pop("arm")
    model = lgb.train(
        {
            "objective": "binary",
            "learning_rate": 0.08,
            "num_leaves": 15,
            "min_data_in_leaf": 1500,
            "num_threads": 4,
            "seed": 42,
            "deterministic": True,
            "force_col_wise": True,
            "verbosity": -1,
        },
        lgb.Dataset(data, label=labels),
        num_boost_round=65,
    )
    del data, labels
    db.execute("CREATE OR REPLACE TABLE assignment(id BIGINT,propensity DOUBLE)")
    for start in range(0, N, 1_000_000):
        batch = db.execute(
            f"SELECT id,{columns} FROM experiment WHERE bucket>=60 AND id>? AND id<=? ORDER BY id",
            [start, start + 1_000_000],
        ).df()
        scored = batch[["id"]].copy()
        scored["propensity"] = model.predict(batch[FEATURES], num_threads=4)
        db.execute("INSERT INTO assignment SELECT * FROM scored")
    adj = db.execute(Path("sql/adjust.sql").read_text()).df()
    adj.to_csv("outputs/adjusted_cells.csv", index=False, float_format="%.12f")
    print(adj.sum())


if __name__ == "__main__":
    source()
    with duckdb.connect("data/experiment.duckdb") as db:
        db.execute(Path("sql/ingest.sql").read_text())
        train(db)
        diagnostics(db)
