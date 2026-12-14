"""Central MySQL/MariaDB data layer for ReviewLens.

ONE database holds MANY datasets (one per brand/upload). Every analytics row is
tagged with dataset_id; the dashboard selects a dataset from the sidebar and
load_all(dataset_id) returns only that dataset's tables.

Connection settings can be overridden with REVIEWLENS_DB_HOST/PORT/USER/
PASSWORD/NAME. Default database: reviewlens_central.
"""
from __future__ import annotations

import os
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import pymysql

HERE = Path(__file__).resolve().parent
SCHEMA_FILE = HERE / "schema.sql"

DB_NAME = os.getenv("REVIEWLENS_DB_NAME", "reviewlens_central")
CONN = dict(
    host=os.getenv("REVIEWLENS_DB_HOST", "127.0.0.1"),
    port=int(os.getenv("REVIEWLENS_DB_PORT", "3306")),
    user=os.getenv("REVIEWLENS_DB_USER", "root"),
    password=os.getenv("REVIEWLENS_DB_PASSWORD", ""),
    charset="utf8mb4",
    autocommit=False,
)

# DB column -> column name expected by the dashboard (same as the CSVs).
TABLES = {
    "reviews": {
        "uuid": "uuid", "store_id": "StoreId", "brand": "Brand",
        "branch": "Branch", "complete_store_name": "CompleteStoreName",
        "city": "City", "food_type": "FoodType", "review_date": "review_date",
        "text_raw": "text_raw", "text_clean": "text_clean", "text_key": "text_key",
        "word_count": "word_count", "is_short": "is_short", "rating": "rating",
        "sentiment": "sentiment", "rider_rating": "rider_rating",
        "rider_blamed": "rider_blamed", "branch_attributable": "branch_attributable",
        "branch_usable": "branch_usable", "label_source": "label_source",
    },
    "predictions": {
        "uuid": "uuid", "branch": "Branch", "city": "City",
        "review_date": "review_date", "rating": "rating", "sentiment": "sentiment",
        "text_raw": "text_raw", "text_clean": "text_clean",
        "word_count": "word_count", "is_short": "is_short",
        "rider_blamed": "rider_blamed", "branch_usable": "branch_usable",
        "predicted": "predicted", "correct": "correct",
        "confidence": "confidence", "prob_negative": "prob_negative",
        "prob_neutral": "prob_neutral", "prob_positive": "prob_positive",
        "label_source": "label_source",
    },
    "cv_results": {
        "rank": "rank", "config": "config", "vectorizer": "vectorizer",
        "ngram_range": "ngram_range", "model": "model", "note": "note",
        "macro_f1_mean": "macro_f1_mean", "macro_f1_std": "macro_f1_std",
        "macro_precision_mean": "macro_precision_mean",
        "macro_precision_std": "macro_precision_std",
        "macro_recall_mean": "macro_recall_mean", "macro_recall_std": "macro_recall_std",
        "accuracy_mean": "accuracy_mean", "accuracy_std": "accuracy_std",
        "f1_negative_mean": "f1_negative_mean", "f1_negative_std": "f1_negative_std",
        "f1_neutral_mean": "f1_neutral_mean", "f1_neutral_std": "f1_neutral_std",
        "f1_positive_mean": "f1_positive_mean", "f1_positive_std": "f1_positive_std",
        "fit_seconds": "fit_seconds", "in_proposed_grid": "in_proposed_grid",
        "is_best": "is_best",
    },
    "complaint_terms_chain": {
        "rank": "rank", "term": "term", "n_words": "n_words",
        "n_reviews": "n_reviews", "count": "count", "pct_reviews": "pct_reviews",
    },
    "complaint_terms_branch": {
        "branch": "Branch", "term": "term", "n_words": "n_words",
        "n_reviews": "n_reviews", "count": "count", "pct_reviews": "pct_reviews",
    },
    "complaint_themes_branch": {
        "branch": "Branch", "city": "City", "n_complaints": "n_complaints",
        "theme": "theme", "theme_label": "theme_label", "n_hits": "n_hits",
        "rate": "rate", "chain_rate": "chain_rate", "lift": "lift", "notable": "notable",
    },
    "branch_priorities": {
        "branch": "Branch", "city": "City", "n_complaints": "n_complaints",
        "share_of_chain_complaints": "share_of_chain_complaints",
        "top_issue_1": "top_issue_1", "top_issue_1_rate": "top_issue_1_rate",
        "top_issue_1_lift": "top_issue_1_lift",
        "top_issue_1_notable": "top_issue_1_notable",
        "top_issue_2": "top_issue_2", "top_issue_2_rate": "top_issue_2_rate",
        "top_issue_2_lift": "top_issue_2_lift",
        "top_issue_2_notable": "top_issue_2_notable",
    },
    "branch_summary": {
        "branch": "Branch", "n_reviews": "n_reviews", "n_negative": "n_negative",
        "n_neutral": "n_neutral", "n_positive": "n_positive",
        "mean_rating": "mean_rating", "pct_negative": "pct_negative", "usable": "usable",
    },
    "complaint_themes_month": {
        "month": "month", "theme": "theme", "theme_label": "theme_label",
        "n_hits": "n_hits", "n_complaints": "n_complaints", "rate": "rate",
    },
}

DATE_COLUMNS = {
    "reviews": ["review_date"], "predictions": ["review_date"],
    "complaint_themes_month": ["month"],
}
DATE_ONLY_COLUMNS = {"complaint_themes_month": ["month"]}
BOOL_COLUMNS = {
    "reviews": ["is_short", "rider_blamed", "branch_attributable", "branch_usable"],
    "predictions": ["is_short", "rider_blamed", "branch_usable", "correct"],
    "cv_results": ["in_proposed_grid", "is_best"],
    "complaint_themes_branch": ["notable"],
    "branch_priorities": ["top_issue_1_notable", "top_issue_2_notable"],
    "branch_summary": ["usable"],
}


# ------------------------------------------------------------------ connection
def connect(use_database: bool = True):
    kw = dict(CONN)
    if use_database:
        kw["database"] = DB_NAME
    return pymysql.connect(**kw)


@contextmanager
def session(use_database: bool = True):
    conn = connect(use_database)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def is_available() -> bool:
    try:
        with session(False) as c:
            with c.cursor() as cur:
                cur.execute("SELECT 1")
                return cur.fetchone() == (1,)
    except Exception:
        return False


def ensure_database() -> None:
    with session(False) as c:
        with c.cursor() as cur:
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )


def ensure_schema() -> None:
    ensure_database()
    statements = [s.strip() for s in SCHEMA_FILE.read_text(encoding="utf-8").split(";")]
    with session() as c:
        with c.cursor() as cur:
            for stmt in statements:
                clean = "\n".join(
                    line for line in stmt.splitlines()
                    if not line.strip().startswith("--")
                ).strip()
                if clean:
                    cur.execute(clean)


def query_df(sql: str, params: tuple = ()) -> pd.DataFrame:
    with session() as c:
        with c.cursor() as cur:
            cur.execute(sql, params)
            columns = [col[0] for col in cur.description]
            return pd.DataFrame(cur.fetchall(), columns=columns)


# ------------------------------------------------------------------ datasets
def datasets() -> pd.DataFrame:
    """All published datasets, newest first."""
    return query_df(
        "SELECT id, brand, source_name, published_at, status, n_reviews, n_test, notes "
        "FROM datasets ORDER BY published_at DESC"
    )


def latest_dataset_id() -> int | None:
    row = query_df("SELECT id FROM datasets ORDER BY published_at DESC LIMIT 1")
    return int(row.iloc[0]["id"]) if not row.empty else None


def meta(dataset_id: int | None = None) -> dict | None:
    if dataset_id is None:
        dataset_id = latest_dataset_id()
    if dataset_id is None:
        return None
    df = query_df(
        "SELECT id, brand, source_name, published_at, status, n_reviews, n_test, notes "
        "FROM datasets WHERE id=%s", (dataset_id,)
    )
    return df.iloc[0].to_dict() if not df.empty else None


def stamp(dataset_id: int | None = None) -> str:
    if dataset_id is None:
        dataset_id = latest_dataset_id()
    if dataset_id is None:
        return "empty"
    df = query_df("SELECT published_at FROM datasets WHERE id=%s", (dataset_id,))
    return str(df.iloc[0]["published_at"]) if not df.empty else "empty"


def published(dataset_id: int | None = None) -> bool:
    m = meta(dataset_id)
    return bool(m and m["status"] == "ready")


# ------------------------------------------------------------------ publishing
def _prepare(table: str, frame: pd.DataFrame, mapping: dict,
             dataset_id: int) -> tuple[list[str], list[tuple]]:
    pairs = [(col, csv) for col, csv in mapping.items() if csv in frame.columns]
    db_cols = ["dataset_id"] + [p[0] for p in pairs]
    csv_cols = [p[1] for p in pairs]
    out = frame[csv_cols].copy()

    for col in DATE_COLUMNS.get(table, []):
        csv_col = mapping[col]
        dates = pd.to_datetime(out[csv_col], utc=True, errors="coerce")
        fmt = "%Y-%m-%d" if col in DATE_ONLY_COLUMNS.get(table, []) else "%Y-%m-%d %H:%M:%S"
        out[csv_col] = dates.dt.strftime(fmt)
    for col in BOOL_COLUMNS.get(table, []):
        csv_col = mapping[col]
        if csv_col in out.columns:
            out[csv_col] = out[csv_col].fillna(False).astype(bool)

    out = out.where(pd.notna(out), None)

    def clean(value):
        if isinstance(value, (list, tuple, dict)):
            return value
        try:
            return None if bool(pd.isna(value)) else value
        except (TypeError, ValueError):
            return value

    rows = [tuple([dataset_id] + [clean(v) for v in row])
            for row in out.itertuples(index=False, name=None)]
    return db_cols, rows


def _dataset_metrics(tables: dict[str, pd.DataFrame], dataset_id: int,
                     source_name: str) -> tuple:
    reviews = tables["reviews"]
    predictions = tables["predictions"]
    negatives = reviews["sentiment"].eq("Negative")
    complaints = (negatives & reviews["branch_attributable"].astype(bool)
                  & reviews["branch_usable"].astype(bool))
    actual, predicted = predictions["sentiment"], predictions["predicted"]
    accuracy = float((actual == predicted).mean())
    f1 = {}
    for label in ("Negative", "Neutral", "Positive"):
        tp = int(((predicted == label) & (actual == label)).sum())
        prec = tp / max(int((predicted == label).sum()), 1)
        rec = tp / max(int((actual == label).sum()), 1)
        f1[label] = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return (
        dataset_id, source_name, datetime.now(), len(reviews),
        float(negatives.mean()), float(reviews["rating"].mean()),
        float(complaints.mean()), accuracy,
        float(np.mean(list(f1.values()))), f1["Neutral"],
    )


def publish(tables: dict[str, pd.DataFrame], source_name: str,
            brand: str = "Unknown", notes: str = "",
            dataset_id: int | None = None) -> int:
    """Add a dataset (or replace an existing one) and return its dataset_id."""
    ensure_schema()
    conn = connect()
    try:
        with conn.cursor() as cur:
            if dataset_id is None:
                cur.execute(
                    "INSERT INTO datasets (brand, source_name, published_at, status, "
                    "n_reviews, n_test, notes) VALUES (%s,%s,%s,'ready',%s,%s,%s)",
                    (brand, source_name, datetime.now(), len(tables["reviews"]),
                     len(tables["predictions"]), notes or None),
                )
                dataset_id = int(cur.lastrowid)
            else:
                cur.execute(
                    "UPDATE datasets SET brand=%s, source_name=%s, published_at=%s, "
                    "status='ready', n_reviews=%s, n_test=%s, notes=%s WHERE id=%s",
                    (brand, source_name, datetime.now(), len(tables["reviews"]),
                     len(tables["predictions"]), notes or None, dataset_id),
                )

            for table, mapping in TABLES.items():
                cur.execute(f"DELETE FROM `{table}` WHERE dataset_id=%s", (dataset_id,))
                db_cols, rows = _prepare(table, tables[table], mapping, dataset_id)
                if rows:
                    placeholders = ", ".join(["%s"] * len(db_cols))
                    columns = ", ".join(f"`{c}`" for c in db_cols)
                    cur.executemany(
                        f"INSERT INTO `{table}` ({columns}) VALUES ({placeholders})", rows
                    )

            cur.execute("DELETE FROM dataset_metrics WHERE dataset_id=%s", (dataset_id,))
            cur.execute(
                "INSERT INTO dataset_metrics (dataset_id, source_name, published_at, "
                "n_reviews, negative_share, avg_rating, complaint_rate, test_accuracy, "
                "test_macro_f1, neutral_f1) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                _dataset_metrics(tables, dataset_id, source_name),
            )
            cur.execute(
                "INSERT INTO ingestion_log (dataset_id, source_name, finished_at, "
                "status, n_reviews, message) VALUES (%s,%s,%s,'ready',%s,%s)",
                (dataset_id, source_name, datetime.now(), len(tables["reviews"]), notes or None),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return dataset_id


# ------------------------------------------------------------------ reading
def history(limit: int = 15, dataset_id: int | None = None) -> pd.DataFrame:
    if dataset_id is None:
        return query_df(
            "SELECT source_name, finished_at, status, n_reviews, message "
            "FROM ingestion_log ORDER BY finished_at DESC LIMIT %s", (limit,)
        )
    return query_df(
        "SELECT source_name, finished_at, status, n_reviews, message "
        "FROM ingestion_log WHERE dataset_id=%s ORDER BY finished_at DESC LIMIT %s",
        (dataset_id, limit),
    )


def metrics_history(limit: int = 10, dataset_id: int | None = None) -> pd.DataFrame:
    if dataset_id is None:
        return query_df(
            "SELECT source_name, published_at, n_reviews, negative_share, avg_rating, "
            "complaint_rate, test_accuracy, test_macro_f1, neutral_f1 "
            "FROM dataset_metrics ORDER BY published_at DESC LIMIT %s", (limit,)
        )
    return query_df(
        "SELECT source_name, published_at, n_reviews, negative_share, avg_rating, "
        "complaint_rate, test_accuracy, test_macro_f1, neutral_f1 "
        "FROM dataset_metrics WHERE dataset_id=%s ORDER BY published_at DESC LIMIT %s",
        (dataset_id, limit),
    )


def flags(status: str = "open", dataset_id: int | None = None) -> pd.DataFrame:
    if dataset_id is None:
        dataset_id = latest_dataset_id()
    return query_df(
        "SELECT id, uuid, branch, reason, notes, flagged_at, status "
        "FROM review_flags WHERE status=%s AND dataset_id=%s ORDER BY flagged_at DESC",
        (status, dataset_id),
    )


def add_flag(uuid: str, branch: str, reason: str, notes: str = "",
             dataset_id: int | None = None) -> None:
    if dataset_id is None:
        dataset_id = latest_dataset_id()
    with session() as c:
        with c.cursor() as cur:
            cur.execute(
                "INSERT INTO review_flags (dataset_id, uuid, branch, reason, notes, "
                "flagged_at, status) VALUES (%s,%s,%s,%s,%s,%s,'open')",
                (dataset_id, uuid, branch, reason, notes or None, datetime.now()),
            )


def set_flag_status(flag_id: int, status: str) -> None:
    with session() as c:
        with c.cursor() as cur:
            cur.execute("UPDATE review_flags SET status=%s WHERE id=%s", (status, flag_id))


def delete_flag(flag_id: int) -> None:
    with session() as c:
        with c.cursor() as cur:
            cur.execute("DELETE FROM review_flags WHERE id=%s", (flag_id,))


def load_all(dataset_id: int | None = None) -> dict[str, pd.DataFrame] | None:
    """Load one dataset's tables as DataFrames with the dashboard's columns."""
    if dataset_id is None:
        dataset_id = latest_dataset_id()
    if dataset_id is None or not published(dataset_id):
        return None

    data: dict[str, pd.DataFrame] = {}
    for table, mapping in TABLES.items():
        columns = ", ".join(f"`{col}`" for col in mapping)
        df = query_df(
            f"SELECT {columns} FROM `{table}` WHERE dataset_id=%s", (dataset_id,)
        )
        df = df.rename(columns={db: csv for db, csv in mapping.items()})
        for col in BOOL_COLUMNS.get(table, []):
            df[col] = df[col].fillna(False).astype(bool)
        data[table] = df

    reviews = data["reviews"]
    reviews["review_date"] = (
        pd.to_datetime(reviews["review_date"], utc=True)
        .dt.tz_convert("Asia/Manila").dt.tz_localize(None)
    )
    reviews["month"] = reviews["review_date"].dt.to_period("M").dt.to_timestamp()
    monthly = data.get("complaint_themes_month")
    if monthly is not None and not monthly.empty:
        monthly["month"] = pd.to_datetime(monthly["month"])
    return data
