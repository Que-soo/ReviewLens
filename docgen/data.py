"""Loads every verified artifact once and exposes the numbers used in the text."""
import json
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "output"
FIG = OUT / "final_doc"


def load():
    cv = pd.read_csv(OUT / "04_training/cv_results.csv")
    tm = json.loads((OUT / "05_evaluation/test_metrics.json").read_text(encoding="utf-8"))
    branch = pd.read_csv(OUT / "02_dataset/jollibee_branch_summary.csv", encoding="utf-8-sig")
    themes = pd.read_csv(OUT / "06_complaints/complaint_themes_branch.csv", encoding="utf-8-sig")
    terms = pd.read_csv(OUT / "06_complaints/complaint_terms_chain.csv", encoding="utf-8-sig")
    priorities = pd.read_csv(OUT / "06_complaints/branch_priorities.csv", encoding="utf-8-sig")
    labeled = pd.read_csv(OUT / "02_dataset/label_check_sample_labeled.csv", encoding="utf-8-sig")
    data = pd.read_csv(OUT / "02_dataset/jollibee_all.csv", encoding="utf-8-sig")

    manual = labeled["manual_label"].astype(str).str.strip().str.capitalize()
    star = labeled["star_label"].astype(str).str.strip().str.capitalize()
    agree = manual == star
    crosstab = (pd.crosstab(star, manual)
                .reindex(index=["Negative", "Neutral", "Positive"],
                         columns=["Negative", "Neutral", "Positive"])
                .fillna(0).astype(int))

    best = cv[cv["is_best"]].iloc[0]
    grid = cv[cv["in_proposed_grid"]].copy()

    n = len(labeled)
    po = agree.mean()
    pe = float((crosstab.sum(axis=1) * crosstab.sum(axis=0)).sum()) / (n * n)
    kappa = (po - pe) / (1 - pe)

    # aggregate effects
    by_model = grid.groupby("model")["macro_f1_mean"].mean().sort_values(ascending=False)
    by_vec = grid.groupby("vectorizer")["macro_f1_mean"].mean().sort_values(ascending=False)
    by_ngram = grid.groupby("ngram_range")["macro_f1_mean"].mean().sort_values(ascending=False)

    # theme rates, chain level
    theme_chain = (themes.groupby(["theme", "theme_label"], as_index=False)
                   .agg(chain_rate=("chain_rate", "first"), hits=("n_hits", "sum"))
                   .sort_values("chain_rate", ascending=False))

    usable = branch[branch["usable"]].sort_values("pct_negative")

    counts = data["sentiment"].value_counts()
    short_n = int(data["is_short"].sum())

    d = dict(
        n_all=len(data),
        n_neg=int(counts["Negative"]), n_neu=int(counts["Neutral"]),
        n_pos=int(counts["Positive"]),
        pct_neg=counts["Negative"] / len(data), pct_neu=counts["Neutral"] / len(data),
        pct_pos=counts["Positive"] / len(data),
        n_short=short_n, pct_short=short_n / len(data),
        n_branches=len(branch), n_usable=int(branch["usable"].sum()),
        n_complaints=2648,
        date_min=str(data["review_date"].min())[:10],
        date_max=str(data["review_date"].max())[:10],
        n_cities=data["City"].nunique(),
        cv=cv, grid=grid, best=best,
        by_model=by_model, by_vec=by_vec, by_ngram=by_ngram,
        tm=tm,
        acc=tm["test_accuracy"], macro=tm["test_macro_f1"],
        rep=tm["test_report"],
        cm=tm["confusion_matrix"]["matrix"],
        baseline=tm["majority_baseline"]["accuracy"],
        short=tm["short_vs_long_accuracy"]["short"],
        long=tm["short_vs_long_accuracy"]["long"],
        branch=branch, usable=usable, themes=themes, theme_chain=theme_chain,
        terms=terms, priorities=priorities,
        labeled=labeled, agree_n=int(agree.sum()), agree_total=len(labeled),
        agree_pct=agree.mean(), crosstab=crosstab, kappa=kappa,
        mean_pct_neg=usable["pct_negative"].mean(),
        median_reviews=int(usable["n_reviews"].median()),
    )
    d["worst"] = usable.tail(5).iloc[::-1]
    d["best_branches"] = usable.head(5)
    d["notable_branches"] = int(priorities["top_issue_1_notable"].sum())
    return d
