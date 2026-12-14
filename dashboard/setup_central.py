"""Build the CENTRAL ReviewLens database with both published datasets.

    python dashboard/setup_central.py            # add/replace datasets
    python dashboard/setup_central.py --force    # wipe and rebuild everything

One database (`reviewlens_central`) holds every brand. Each dataset is tagged
with dataset_id so the dashboard can switch brands without switching databases.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(PROJECT))

import db  # noqa: E402


def read(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Missing pipeline output: {path}")
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return pd.read_csv(path, encoding=enc)
        except UnicodeDecodeError:
            continue
    raise RuntimeError(f"Could not decode {path}")


def collect(root: Path, prefix: str) -> dict[str, pd.DataFrame]:
    return {
        "reviews": read(root / "02_dataset" / f"{prefix}_all.csv"),
        "predictions": read(root / "05_evaluation" / "predictions_test.csv"),
        "cv_results": read(root / "04_training" / "cv_results.csv"),
        "complaint_terms_chain": read(root / "06_complaints" / "complaint_terms_chain.csv"),
        "complaint_terms_branch": read(root / "06_complaints" / "complaint_terms_branch.csv"),
        "complaint_themes_branch": read(root / "06_complaints" / "complaint_themes_branch.csv"),
        "complaint_themes_month": read(root / "06_complaints" / "complaint_themes_month.csv"),
        "branch_priorities": read(root / "06_complaints" / "branch_priorities.csv"),
        "branch_summary": read(root / "02_dataset" / f"{prefix}_branch_summary.csv"),
    }


def wipe() -> None:
    with db.session() as c:
        with c.cursor() as cur:
            for table in list(db.TABLES) + ["dataset_metrics", "review_flags",
                                            "ingestion_log", "datasets"]:
                cur.execute(f"DELETE FROM `{table}`")


def main() -> None:
    if not db.is_available():
        raise SystemExit("Start XAMPP MySQL first, then retry.")
    db.ensure_schema()
    if "--force" in sys.argv:
        wipe()

    specs = [
        (PROJECT / "output", "jollibee", "Jollibee", "manual-labeled pipeline outputs"),
        (PROJECT / "output_mcdonalds", "mcdonalds", "McDonald's",
         "mcdonalds pipeline outputs"),
    ]
    for root, prefix, brand, source in specs:
        if not (root / "02_dataset" / f"{prefix}_all.csv").exists():
            print(f"skip {brand}: outputs not found at {root}")
            continue
        tables = collect(root, prefix)
        dataset_id = db.publish(tables, source, brand=brand,
                                notes=f"Central dataset from {root.name}")
        print(f"published id={dataset_id} {brand}: {len(tables['reviews']):,} reviews")

    print("\nDatasets in", db.DB_NAME)
    print(db.datasets().to_string(index=False))


if __name__ == "__main__":
    main()
