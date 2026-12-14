"""Publish the McDonald's pipeline outputs to their own database.

    python dashboard/setup_database_mcdonalds.py

Database: reviewlens_mcdonalds (set before importing db.py).
"""
from __future__ import annotations

import os
from pathlib import Path

os.environ["REVIEWLENS_DB_NAME"] = "reviewlens_mcdonalds"

import sys  # noqa: E402

import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(PROJECT))
sys.path.insert(0, str(HERE))

import db  # noqa: E402

OUT = PROJECT / "output_mcdonalds"


def read(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Missing pipeline output: {path}")
    return pd.read_csv(path, encoding="utf-8-sig")


def collect_outputs(root: Path = OUT) -> dict[str, pd.DataFrame]:
    return {
        "reviews": read(root / "02_dataset" / "mcdonalds_all.csv"),
        "predictions": read(root / "05_evaluation" / "predictions_test.csv"),
        "cv_results": read(root / "04_training" / "cv_results.csv"),
        "complaint_terms_chain": read(root / "06_complaints" / "complaint_terms_chain.csv"),
        "complaint_terms_branch": read(root / "06_complaints" / "complaint_terms_branch.csv"),
        "complaint_themes_branch": read(root / "06_complaints" / "complaint_themes_branch.csv"),
        "branch_priorities": read(root / "06_complaints" / "branch_priorities.csv"),
        "branch_summary": read(root / "02_dataset" / "mcdonalds_branch_summary.csv"),
        "complaint_themes_month": read(root / "06_complaints" / "complaint_themes_month.csv"),
    }


def main() -> None:
    if not db.is_available():
        raise SystemExit("Start XAMPP MySQL first, then retry.")
    db.ensure_schema()
    force = "--force" in sys.argv
    if db.published() and not force:
        print(f"A dataset is already published in {db.DB_NAME}; use --force to replace it.")
        print(db.meta())
        return
    tables = collect_outputs()
    db.publish(tables, "mcdonalds pipeline outputs",
               "Seeded from output_mcdonalds/ by setup_database_mcdonalds.py")
    print(f"Published {len(tables['reviews']):,} McDonald's reviews to `{db.DB_NAME}`.")
    print(db.meta())


if __name__ == "__main__":
    main()
