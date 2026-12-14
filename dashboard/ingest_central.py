"""Upload handling for the CENTRAL database.

Chooses the right extractor from the selected dataset's brand, runs it in an
isolated workspace, and publishes the results under the same dataset_id.
"""
from __future__ import annotations

import io
import os
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
WORK_ROOT = Path(tempfile.gettempdir()) / "reviewlens_ingest_central"

RAW_REVIEWS = "ph_reviews_2025.csv"
RAW_RESTOS = "ph_restos_2025.csv"
RAW_LEGACY = "restos.csv"
LEXICONS = ("positive_words_tl.txt", "negative_words_tl.txt")
REQUIRED = ("StoreId", "uuid", "createdAt", "text", "overall")
NICE = ("rider", "updatedAt", "likeCount")

BRANDS = {
    "Jollibee": dict(pipeline="sentiment_pipeline.py", output="output",
                     prefix="jollibee", manual=True),
    "McDonald's": dict(pipeline="sentiment_pipeline_mcdonalds.py",
                       output="output_mcdonalds", prefix="mcdonalds", manual=False),
}


class IngestError(Exception):
    pass


def read_upload(data: bytes) -> pd.DataFrame:
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return pd.read_csv(io.BytesIO(data), encoding=enc, low_memory=False)
        except UnicodeDecodeError:
            continue
    raise IngestError("Could not decode the CSV. Save it as UTF-8 and try again.")


def validate(frame: pd.DataFrame) -> None:
    missing = [c for c in REQUIRED if c not in frame.columns]
    if missing:
        raise IngestError("Missing column(s): " + ", ".join(missing))
    if frame.empty or frame["overall"].isna().all():
        raise IngestError("The CSV has no usable rows or star ratings.")


def _brand_config(brand: str) -> dict:
    if brand in BRANDS:
        return BRANDS[brand]
    lowered = brand.lower()
    if "mcdonald" in lowered:
        return BRANDS["McDonald's"]
    return BRANDS["Jollibee"]


def collect(root: Path, prefix: str) -> dict[str, pd.DataFrame]:
    def read(name: str, optional: bool = False) -> pd.DataFrame:
        p = root / name
        if not p.exists():
            if optional:
                return pd.DataFrame()
            raise FileNotFoundError(f"Missing pipeline output: {p}")
        return pd.read_csv(p, encoding="utf-8-sig")

    return {
        "reviews": read(f"02_dataset/{prefix}_all.csv"),
        "predictions": read("05_evaluation/predictions_test.csv"),
        "cv_results": read("04_training/cv_results.csv"),
        "complaint_terms_chain": read("06_complaints/complaint_terms_chain.csv"),
        "complaint_terms_branch": read("06_complaints/complaint_terms_branch.csv"),
        "complaint_themes_branch": read("06_complaints/complaint_themes_branch.csv"),
        "complaint_themes_month": read("06_complaints/complaint_themes_month.csv", True),
        "branch_priorities": read("06_complaints/branch_priorities.csv"),
        "branch_summary": read(f"02_dataset/{prefix}_branch_summary.csv"),
    }


def ingest(data: bytes, source_name: str, brand: str, dataset_id: int,
           progress=None) -> dict:
    import db

    if progress:
        progress("Reading and validating the uploaded CSV ...", 10)
    frame = read_upload(data)
    validate(frame)
    cfg = _brand_config(brand)

    root = WORK_ROOT / uuid.uuid4().hex
    (root / "data" / "raw").mkdir(parents=True)
    (root / "output" / "02_dataset").mkdir(parents=True)
    (root / "81_lang_lexicon" / "sentiment-lexicons").mkdir(parents=True)
    shutil.copy2(PROJECT / cfg["pipeline"], root / Path(cfg["pipeline"]).name)

    manual = PROJECT / "output" / "02_dataset" / "jollibee_all_manual_labeled.csv"
    if cfg["manual"] and manual.exists():
        shutil.copy2(manual, root / "output" / "02_dataset" / manual.name)

    for filename in (RAW_RESTOS, RAW_LEGACY):
        shutil.copy2(PROJECT / "data" / "raw" / filename, root / "data" / "raw" / filename)
    lex_dir = PROJECT / "81_lang_lexicon" / "sentiment-lexicons"
    for filename in LEXICONS:
        shutil.copy2(lex_dir / filename,
                     root / "81_lang_lexicon" / "sentiment-lexicons" / filename)
    keep = [c for c in list(REQUIRED) + list(NICE) if c in frame.columns]
    frame[keep].to_csv(root / "data" / "raw" / RAW_REVIEWS, index=False, encoding="utf-8")

    try:
        if progress:
            progress("Training the model and extracting complaint themes ...", 55)
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
        result = subprocess.run(
            [sys.executable, Path(cfg["pipeline"]).name], cwd=root,
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            env=env, timeout=1800,
        )
        if result.returncode != 0:
            raise IngestError("Pipeline failed:\n" + "\n".join(result.stderr.splitlines()[-20:]))
        if progress:
            progress("Publishing to the central database ...", 88)
        tables = collect(root / "output", cfg["prefix"])
        db.publish(tables, source_name, brand=brand, dataset_id=dataset_id,
                   notes=f"Uploaded raw CSV with {len(frame):,} rows")
        reviews = tables["reviews"]
        return {
            "source_name": source_name,
            "raw_rows": len(frame),
            "reviews": len(reviews),
            "test_rows": len(tables["predictions"]),
            "branches": int(reviews["Branch"].nunique()),
            "log": result.stdout,
        }
    finally:
        shutil.rmtree(root, ignore_errors=True)


def restore_bundled(brand: str, dataset_id: int, progress=None) -> dict:
    import db

    cfg = _brand_config(brand)
    if progress:
        progress("Reading bundled outputs ...", 40)
    tables = collect(PROJECT / cfg["output"], cfg["prefix"])
    db.publish(tables, f"{brand} bundled outputs", brand=brand,
               dataset_id=dataset_id, notes="Restored from bundled outputs")
    return {"reviews": len(tables["reviews"]), "source_name": f"{brand} bundled outputs"}
