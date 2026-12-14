"""Append new raw reviews to the published corpus WITHOUT retraining.

The saved best model is reused to label the new text. Only the review corpus,
predictions and derived branch/complaint analytics are rebuilt; cv_results and
test_metrics stay untouched.

    python incremental_publish.py synthetic_jollibee_reviews.csv "New reviews"
"""
from __future__ import annotations

import io
import sys
from pathlib import Path

import joblib
import pandas as pd

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import sentiment_pipeline as sp  # noqa: E402
import config  # noqa: E402

OUT = ROOT / "output"
DATASET_DIR = OUT / "02_dataset"
PRED_DIR = OUT / "05_evaluation"


def _read(path: Path) -> pd.DataFrame:
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return pd.read_csv(path, encoding=enc)
        except UnicodeDecodeError:
            continue
    raise RuntimeError(f"Could not decode {path}")


def _load_model():
    # The model was pickled from sentiment_pipeline's __main__, so make those
    # functions available before unpickling.
    import __main__
    for name in ("normalize", "tokenize", "clean_text", "theme_text", "is_display_term"):
        setattr(__main__, name, getattr(sp, name))
    return joblib.load(sp.BEST_MODEL_PATH)


def _new_reviews(raw: pd.DataFrame, existing: pd.DataFrame, restos: pd.DataFrame):
    restos = restos.copy()
    restos["CompleteStoreName"] = restos["CompleteStoreName"].map(sp.clean_text)
    restos = restos.drop_duplicates(subset="StoreId", keep="first")
    brand_re = sp.re.compile(rf"^\s*{sp.re.escape(sp.BRAND)}\b", sp.re.IGNORECASE)
    stores = restos[restos["CompleteStoreName"].str.match(brand_re, na=False)].copy()
    stores["Brand"] = sp.BRAND
    stores["Branch"] = stores["CompleteStoreName"].map(sp.branch_label)

    df = raw.merge(stores[["StoreId", "Brand", "Branch", "CompleteStoreName",
                            "City", "FoodType"]], on="StoreId", how="inner")
    df = df.drop_duplicates(subset="uuid", keep="first")
    df = df[~df["uuid"].isin(existing["uuid"])].copy()
    if df.empty:
        return df

    df["rating"] = pd.to_numeric(df["overall"], errors="coerce")
    df = df[df["rating"].notna()].copy()
    df["sentiment"] = df["rating"].map(sp.to_sentiment)
    df["rider_rating"] = pd.to_numeric(df["rider"], errors="coerce")
    df["rider_blamed"] = df["rider_rating"] <= sp.RIDER_BLAME_MAX_STAR
    df["branch_attributable"] = ~df["rider_blamed"].fillna(False)
    df["text_raw"] = df["text"]
    df["text_clean"] = df["text"].map(sp.clean_text)
    df["word_count"] = df["text_clean"].str.split().str.len()
    df["is_short"] = df["word_count"] < sp.SHORT_REVIEW_WORDS
    df["review_date"] = pd.to_datetime(df["createdAt"], errors="coerce", utc=True)
    df = df[df["text_clean"].str.len() > 0].copy()

    is_bisaya = df["text_clean"].str.contains(sp.BISAYA_RE)
    df = df[~is_bisaya].copy()
    df["text_key"] = df["text_clean"].map(sp.normalize).str.strip()
    known_keys = set(existing["text_key"].dropna().astype(str))
    spam = (df["word_count"] >= sp.SPAM_MIN_WORDS) & (
        df.duplicated("text_key", keep="first") | df["text_key"].isin(known_keys)
    )
    df = df[~spam].copy()
    return df


def _recompute_branch_flags(combined: pd.DataFrame) -> pd.DataFrame:
    stats = combined.groupby(["StoreId", "Branch", "City"]).agg(
        n_reviews=("uuid", "size"),
        n_negative=("sentiment", lambda s: (s == "Negative").sum()),
        n_neutral=("sentiment", lambda s: (s == "Neutral").sum()),
        n_positive=("sentiment", lambda s: (s == "Positive").sum()),
        mean_rating=("rating", "mean"),
    ).reset_index()
    stats["pct_negative"] = stats["n_negative"] / stats["n_reviews"]
    stats["usable"] = stats["n_reviews"] >= sp.MIN_REVIEWS_PER_BRANCH
    usable_ids = stats.loc[stats["usable"], "StoreId"]
    combined["branch_usable"] = combined["StoreId"].isin(usable_ids)
    stats = stats.sort_values("n_reviews", ascending=False)
    return combined, stats


def _read_bytes(data: bytes) -> pd.DataFrame:
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return pd.read_csv(io.BytesIO(data), encoding=enc, low_memory=False)
        except UnicodeDecodeError:
            continue
    raise RuntimeError("Could not decode the uploaded CSV")


def append_from_csv(data: bytes, source_name: str) -> dict:
    """Append new reviews without retraining; used by the Data Manager."""
    existing = _read(DATASET_DIR / "jollibee_all.csv")
    raw = _read_bytes(data)
    restos = _read(ROOT / "data" / "raw" / "ph_restos_2025.csv")

    new = _new_reviews(raw, existing, restos)
    if new.empty:
        return {"raw_rows": len(raw), "added": 0, "reviews": len(existing),
                "test_rows": len(_read(PRED_DIR / "predictions_test.csv")),
                "branches": int(existing["Branch"].nunique()), "log": ""}

    cols = [c for c in existing.columns if c in new.columns or c == "label_source"]
    new["label_source"] = "Star rating"
    for c in cols:
        if c not in new.columns:
            new[c] = None
    new = new[cols]

    new_uuids = set(new["uuid"])
    combined = pd.concat([existing, new], ignore_index=True)
    combined, stats = _recompute_branch_flags(combined)
    new = combined[combined["uuid"].isin(new_uuids)].copy()

    # Keep the saved model; only predict the new rows.
    model = _load_model()
    predictions_new = model.predict(new["text_clean"].astype(str).to_numpy())
    new_pred = pd.DataFrame({
        "uuid": new["uuid"], "Branch": new["Branch"], "City": new["City"],
        "review_date": new["review_date"], "rating": new["rating"],
        "sentiment": new["sentiment"], "text_raw": new["text_raw"],
        "text_clean": new["text_clean"], "word_count": new["word_count"],
        "is_short": new["is_short"], "rider_blamed": new["rider_blamed"],
        "branch_usable": new["branch_usable"], "predicted": predictions_new,
        "correct": predictions_new == new["sentiment"].to_numpy(),
        "confidence": None, "prob_negative": None, "prob_neutral": None,
        "prob_positive": None, "label_source": "Star rating", "is_test": False,
    })

    old_pred = _read(PRED_DIR / "predictions_test.csv")
    old_pred["is_test"] = True
    for c in new_pred.columns:
        if c not in old_pred.columns:
            old_pred[c] = None
    all_pred = pd.concat([old_pred[new_pred.columns], new_pred], ignore_index=True)

    # Write the updated corpus and predictions. cv_results / model / metrics stay.
    combined.to_csv(DATASET_DIR / "jollibee_all.csv", index=False, encoding="utf-8-sig")
    stats.to_csv(DATASET_DIR / "jollibee_branch_summary.csv", index=False, encoding="utf-8-sig")
    all_pred.to_csv(PRED_DIR / "predictions_test.csv", index=False, encoding="utf-8-sig")

    complaints = combined[
        combined["sentiment"].eq("Negative") & combined["branch_attributable"]
        & combined["branch_usable"]
    ].copy()
    sp.step6_complaints(complaints)

    # Publish to MySQL using the unchanged database layer.
    sys.path.insert(0, str(ROOT / "dashboard"))
    import db
    import setup_database
    tables = setup_database.collect_outputs()
    db.publish(tables, source_name, f"Appended {len(new):,} reviews; model unchanged")

    return {
        "raw_rows": len(raw),
        "added": len(new),
        "reviews": len(combined),
        "test_rows": len(all_pred),
        "branches": int(combined["Branch"].nunique()),
        "log": f"Appended {len(new):,} reviews without retraining. Model and CV unchanged.",
    }


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python incremental_publish.py <new_reviews.csv> [source_name]")
    source = Path(sys.argv[1])
    source_name = sys.argv[2] if len(sys.argv) > 2 else source.name
    result = append_from_csv(source.read_bytes(), source_name)
    print(f"Appended {result['added']:,} reviews (total {result['reviews']:,}) "
          f"without retraining. Published source: {source_name}")


if __name__ == "__main__":
    main()
