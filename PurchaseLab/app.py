"""Rebuild the two demo tables' contents or inspect a previous run."""

import argparse, os, sqlite3
from pathlib import Path
from time import perf_counter
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    confusion_matrix,
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
)

READ = "SELECT id, age, visits, minutes, purchased FROM lab_customers ORDER BY id"
JOIN = """SELECT c.id, c.purchased, p.predicted, p.probability
FROM lab_customers c JOIN lab_predictions p ON c.id = p.customer_id
ORDER BY c.id"""


def generate():
    rng = np.random.default_rng(42)
    n = 1000
    age = rng.integers(18, 70, n)
    visits = rng.integers(1, 21, n)
    minutes = rng.uniform(1, 60, n).round(2)
    prob = 1 / (
        1 + np.exp(-(-4 + 0.22 * visits + 0.065 * minutes - 0.012 * (age - 35)))
    )
    purchased = rng.binomial(1, prob)
    rows = [
        (i + 1, int(a), int(v), float(m), int(y))
        for i, (a, v, m, y) in enumerate(zip(age, visits, minutes, purchased))
    ]
    return rows


def train(db, mark):
    cur = db.cursor()
    for statement in Path(__file__).with_name("schema.sql").read_text().split(";"):
        if statement.strip():
            cur.execute(statement)
    cur.execute("DELETE FROM lab_predictions")
    cur.execute("DELETE FROM lab_customers")
    cur.executemany(
        "INSERT INTO lab_customers VALUES (" + ",".join([mark] * 5) + ")", generate()
    )
    print("01   Load synthetic customer records")
    print("Inserted 1,000 rows into lab_customers  |  seed 42")
    print("02   Read model inputs directly from SQL")
    print(READ)
    start = perf_counter()
    cur.execute(READ)
    rows = cur.fetchall()
    print(f"Fetched {len(rows)} rows in {(perf_counter()-start)*1000:.3f} ms")
    data = (
        pd.DataFrame(rows, columns=["id", "age", "visits", "minutes", "purchased"])
        .dropna()
        .drop_duplicates(subset="id")
    )
    print("03   Train on standardized features")
    print(f"Clean rows: {len(data)}  |  Features: age, visits, minutes")
    X = data[["age", "visits", "minutes"]]
    train_x, test_x, train_y, test_y = train_test_split(
        X, data.purchased, test_size=0.2, random_state=42, stratify=data.purchased
    )
    model = make_pipeline(StandardScaler(), LogisticRegression(random_state=42))
    model.fit(train_x, train_y)
    print(f"Logistic Regression  |  train {len(train_x)}  |  test {len(test_x)}")
    scores = model.predict_proba(test_x)[:, 1]
    labels = (scores >= 0.5).astype(int)
    print("04   Evaluate unseen customers")
    for metric in [accuracy_score, precision_score, recall_score, f1_score]:
        print(f"{metric.__name__.split('_')[0]:12} {metric(test_y,labels):.2%}")
    tn, fp, fn, tp = confusion_matrix(test_y, labels).ravel()
    print(f"TN {tn}   FP {fp}   FN {fn}   TP {tp}")
    print("05   Write results and commit")
    values = [
        (int(data.loc[i, "id"]), int(a), float(b))
        for i, a, b in zip(test_x.index, labels, scores)
    ]
    cur.executemany(
        "INSERT INTO lab_predictions VALUES (" + ",".join([mark] * 3) + ")", values
    )
    db.commit()
    print(f"Saved {len(values)} predictions in lab_predictions")


def inspect(db):
    print("06   Retrieve persisted results")
    print(JOIN)
    rows = db.execute(JOIN).fetchall()
    print("ID     Actual    Predicted    P(purchase)")
    for key, target, label, score in rows[:8]:
        print(f"{key:<7}{target:<10}{label:<13}{score:.4f}")
    correct = sum(a == b for _, a, b, _ in rows)
    print(f"Verified {correct} correct out of {len(rows)} saved rows.")
    if len(rows) != 200:
        raise RuntimeError("Expected 200 predictions")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="Use SQLite")
    parser.add_argument(
        "--inspect", action="store_true", help="Read saved predictions only"
    )
    args = parser.parse_args()
    if args.offline:
        db = sqlite3.connect("demo.db")
        db.execute("PRAGMA foreign_keys=ON")
        print("SQLite", sqlite3.sqlite_version)
    else:
        import psycopg

        db = psycopg.connect(
            os.getenv(
                "DATABASE_URL", "postgresql://postgres:postgres@127.0.0.1:5432/purchase"
            )
        )
        print("PostgreSQL", db.execute("SHOW server_version").fetchone()[0])
    try:
        if not args.inspect:
            train(db, "?" if args.offline else "%s")
        inspect(db)
    finally:
        db.close()
