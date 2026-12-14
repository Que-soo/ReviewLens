"""Regenerate the ten midterm demonstration figures from THIS project's outputs.

Every figure is derived from the manual-labeled pipeline results, so the PNGs
in output/midterm_demo/ match the console run of midterm_demonstration_.py.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import PercentFormatter
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

BASE = Path(__file__).resolve().parent
OUT = BASE / "output"
FIG = OUT / "midterm_demo"
RAW = BASE / "data" / "raw"
FIG.mkdir(parents=True, exist_ok=True)

BLUE = "#2f6fdb"
TEAL = "#15a37e"
AMBER = "#f2a93b"
RED = "#d94a5e"
GREY = "#8892a4"
NAVY = "#12263f"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9,
    "axes.titlesize": 11, "axes.titleweight": "bold",
    "axes.labelsize": 9, "axes.edgecolor": "#cbd2dc", "axes.linewidth": 0.8,
    "xtick.labelsize": 8, "ytick.labelsize": 8, "figure.dpi": 150,
    "savefig.dpi": 150, "legend.frameon": False,
})


def read(path: Path) -> pd.DataFrame:
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return pd.read_csv(path, encoding=enc, low_memory=False)
        except UnicodeDecodeError:
            continue
    raise RuntimeError(f"Could not decode {path}")


def save(fig, name: str) -> None:
    fig.savefig(FIG / name, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("  wrote", name)


def clean_axes(ax, axis: str = "y") -> None:
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis=axis, color="#e8ebf0", linewidth=0.6)
    ax.set_axisbelow(True)


def main() -> None:
    print("Generating midterm figures from the manual-labeled outputs ...")

    reviews = read(OUT / "02_dataset" / "jollibee_all.csv")
    train = read(OUT / "03_split" / "jollibee_train.csv")
    test = read(OUT / "03_split" / "jollibee_test.csv")
    cv = read(OUT / "04_training" / "cv_results.csv")
    tm = json.loads((OUT / "05_evaluation" / "test_metrics.json").read_text(encoding="utf-8"))
    predictions = read(OUT / "05_evaluation" / "predictions_test.csv")
    terms = read(OUT / "06_complaints" / "complaint_terms_chain.csv")
    themes = read(OUT / "06_complaints" / "complaint_themes_branch.csv")
    priorities = read(OUT / "06_complaints" / "branch_priorities.csv")
    labels = ["Negative", "Neutral", "Positive"]
    colors = [RED, AMBER, TEAL]

    # ---------------------------------------------------------------- 1 raw data
    raw = read(RAW / "ph_reviews_2025.csv")
    stars = pd.to_numeric(raw["overall"], errors="coerce")
    raw_sent = pd.cut(stars, bins=[-1, 2, 3, 5], labels=labels).value_counts().reindex(labels)
    fig, ax = plt.subplots(figsize=(7.2, 3.0))
    bars = ax.bar(labels, raw_sent.values, color=colors, width=0.55)
    for b, v in zip(bars, raw_sent.values):
        ax.text(b.get_x() + b.get_width() / 2, v + 2000, f"{v:,}\n({v / raw_sent.sum():.1%})",
                ha="center", va="bottom", fontsize=8)
    ax.set_ylim(0, raw_sent.max() * 1.25)
    ax.set_ylabel("reviews (all brands)")
    ax.set_title(f"Raw Foodpanda reviews by star-derived sentiment (n = {len(raw):,})")
    clean_axes(ax, "y")
    save(fig, "fig01_raw_data.png")

    # ------------------------------------------------------ 2 data preparation
    restos = read(RAW / "ph_restos_2025.csv")
    names = restos["CompleteStoreName"].astype(str)
    jollibee_ids = set(restos.loc[names.str.match(r"^\s*Jollibee\b", case=False), "StoreId"])
    matched = int(raw["StoreId"].isin(jollibee_ids).sum())
    stages = ["Raw reviews", "Jollibee reviews", "Final corpus", "Train", "Test"]
    values = [len(raw), matched, len(reviews), len(train), len(test)]
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    bars = ax.barh(stages[::-1], values[::-1], color=[GREY, "#8fbcef", BLUE, TEAL, NAVY][::-1],
                   height=0.6)
    for b, v in zip(bars, values[::-1]):
        ax.text(v + max(values) * 0.01, b.get_y() + b.get_height() / 2, f"{v:,}",
                va="center", fontsize=8.5, fontweight="bold")
    ax.set_xlim(0, max(values) * 1.18)
    ax.set_xlabel("number of reviews")
    ax.set_title("Preparation funnel — manual-labeled edition")
    clean_axes(ax, "x")
    save(fig, "fig02_data_preparation.png")

    # ------------------------------------------------------- 3 tokens by class
    stop = set(ENGLISH_STOP_WORDS) | {
        "jollibee", "foodpanda", "order", "ordered", "food", "item", "branch",
        "rider", "please", "thank", "thanks", "delivery", "store", "app",
    }
    token_re = re.compile(r"[a-z]{3,}")
    counts = {}
    for sent in labels:
        text = " ".join(reviews.loc[reviews["sentiment"] == sent, "text_clean"].astype(str))
        words = [w for w in token_re.findall(text.lower()) if w not in stop]
        counts[sent] = pd.Series(words).value_counts().head(12)
    vocab = sorted(set().union(*[set(s.index) for s in counts.values()]))
    mat = np.array([[counts[s].get(w, 0) for w in vocab] for s in labels])
    fig, ax = plt.subplots(figsize=(8.2, 3.4))
    im = ax.imshow(mat, cmap=LinearSegmentedColormap.from_list("b", ["white", BLUE]),
                   aspect="auto")
    ax.set_xticks(range(len(vocab)))
    ax.set_xticklabels(vocab, rotation=45, ha="right", fontsize=7.2)
    ax.set_yticks(range(3)); ax.set_yticklabels(labels)
    for i in range(3):
        for j in range(len(vocab)):
            if mat[i, j]:
                ax.text(j, i, int(mat[i, j]), ha="center", va="center", fontsize=6.5,
                        color="white" if mat[i, j] > mat.max() * 0.55 else NAVY)
    ax.set_title("Most frequent words in each manual-label class")
    fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02)
    save(fig, "fig03_tokens_by_class.png")

    # -------------------------------------------------------- 4 train/test split
    fig, axes = plt.subplots(1, 2, figsize=(8.2, 3.0))
    ax = axes[0]
    parts = ["Train", "Test"]
    sizes = [len(train), len(test)]
    bars = ax.bar(parts, sizes, color=[BLUE, TEAL], width=0.5)
    for b, v in zip(bars, sizes):
        ax.text(b.get_x() + b.get_width() / 2, v + 80, f"{v:,}", ha="center", fontsize=9)
    ax.set_title("Grouped 80/20 split")
    clean_axes(ax, "y")
    ax = axes[1]
    x = np.arange(3); w = 0.35
    tr = train["sentiment"].value_counts(normalize=True).reindex(labels).values
    te = test["sentiment"].value_counts(normalize=True).reindex(labels).values
    ax.bar(x - w / 2, tr, w, label="Train", color=BLUE)
    ax.bar(x + w / 2, te, w, label="Test", color=TEAL)
    ax.set_xticks(x); ax.set_xticklabels(labels)
    ax.yaxis.set_major_formatter(PercentFormatter(1.0))
    ax.set_ylim(0, max(tr.max(), te.max()) * 1.25)
    ax.set_title("Class balance after split")
    ax.legend()
    clean_axes(ax, "y")
    fig.tight_layout()
    save(fig, "fig04_train_test_split.png")

    # ----------------------------------------------------- 5 all CV configurations
    d = cv.sort_values("macro_f1_mean")
    fig, ax = plt.subplots(figsize=(8.0, max(5.0, 0.25 * len(d))))
    bar_colors = [AMBER if bool(r["is_best"]) else (GREY if not r["in_proposed_grid"] else BLUE)
                  for _, r in d.iterrows()]
    names = [f"{r['vectorizer']} {r['ngram_range']} + {r['model']}" for _, r in d.iterrows()]
    y = np.arange(len(d))
    ax.barh(y, d["macro_f1_mean"], xerr=d["macro_f1_std"], color=bar_colors, height=0.7,
            error_kw=dict(elinewidth=0.7, capsize=1.5, ecolor="#374151"))
    ax.set_yticks(y); ax.set_yticklabels(names, fontsize=6.8)
    ax.set_xlim(0, max(d["macro_f1_mean"].max() + 0.06, 0.7))
    ax.set_xlabel("5-fold CV macro-F1 (mean ± SD)")
    ax.set_title(f"All {len(cv)} configurations — selected model in amber")
    for yy, v in zip(y, d["macro_f1_mean"]):
        ax.text(v + 0.006, yy, f"{v:.3f}", va="center", fontsize=6.4)
    clean_axes(ax, "x")
    save(fig, "fig05_cv_all_configs.png")

    # ---------------------------------------------------------- 6 grid heatmap
    grid = cv[cv["in_proposed_grid"]]
    feats = sorted(grid["vectorizer"].unique())
    ranges = sorted(grid["ngram_range"].unique())
    models = sorted(grid["model"].unique())
    mat = np.full((len(feats) * len(ranges), len(models)), np.nan)
    rows = []
    for f in feats:
        for rg in ranges:
            rows.append(f"{f} {rg}")
            for j, m in enumerate(models):
                s = grid[(grid["vectorizer"] == f) & (grid["ngram_range"] == rg)
                         & (grid["model"] == m)]
                if len(s):
                    mat[len(rows) - 1, j] = s.iloc[0]["macro_f1_mean"]
    fig, ax = plt.subplots(figsize=(7.0, 4.6))
    im = ax.imshow(mat, cmap=LinearSegmentedColormap.from_list("r", ["#f3f4f6", "#a9c8f1", BLUE]),
                   aspect="auto", vmin=np.nanmin(mat), vmax=np.nanmax(mat))
    ax.set_xticks(range(len(models))); ax.set_xticklabels(models, rotation=20, ha="right")
    ax.set_yticks(range(len(rows))); ax.set_yticklabels(rows, fontsize=7.5)
    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            if np.isfinite(mat[i, j]):
                ax.text(j, i, f"{mat[i, j]:.3f}", ha="center", va="center", fontsize=7,
                        color="white" if mat[i, j] > np.nanmax(mat) * 0.93 else NAVY)
    ax.set_title("CV macro-F1 grid (proposed configurations)")
    fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02)
    save(fig, "fig06_cv_grid_heatmap.png")

    # -------------------------------------------------------- 7 test evaluation
    cm = np.array(tm["confusion_matrix"]["matrix"])
    fig, axes = plt.subplots(1, 2, figsize=(8.6, 3.4), gridspec_kw={"width_ratios": [1, 1.1]})
    ax = axes[0]
    im = ax.imshow(cm, cmap=LinearSegmentedColormap.from_list("g", ["white", BLUE]))
    ax.set_xticks(range(3)); ax.set_yticks(range(3))
    ax.set_xticklabels(labels); ax.set_yticklabels(labels)
    ax.set_xlabel("predicted (manual labels)"); ax.set_ylabel("actual (manual labels)")
    ax.set_title(f"Confusion matrix (test n = {len(test):,})")
    for i in range(3):
        for j in range(3):
            ax.text(j, i, int(cm[i, j]), ha="center", va="center", fontsize=9,
                    color="white" if cm[i, j] > cm.max() * 0.6 else NAVY)
    ax = axes[1]
    report = tm["test_report"]
    x = np.arange(3); w = 0.25
    for k, (metric, color) in enumerate([("precision", BLUE), ("recall", AMBER), ("f1-score", TEAL)]):
        vals = [report[c][metric] for c in labels]
        ax.bar(x + (k - 1) * w, vals, w, label=metric.capitalize(), color=color)
    ax.set_xticks(x); ax.set_xticklabels(labels)
    ax.yaxis.set_major_formatter(PercentFormatter(1.0)); ax.set_ylim(0, 1.05)
    ax.set_title("Per-class scores on held-out test set")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=3)
    clean_axes(ax, "y")
    fig.tight_layout()
    save(fig, "fig07_test_evaluation.png")

    # ------------------------------------------------------ 8 model vs baseline
    acc = float((predictions["sentiment"] == predictions["predicted"]).mean())
    baseline = float(tm["majority_baseline"]["accuracy"])
    fig, ax = plt.subplots(figsize=(6.6, 3.0))
    bars = ax.bar(["Selected model", f"Always {tm['majority_baseline']['label']}"],
                  [acc, baseline], color=[TEAL, GREY], width=0.5)
    for b, v in zip(bars, [acc, baseline]):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.02, f"{v:.1%}", ha="center", fontsize=9)
    ax.yaxis.set_major_formatter(PercentFormatter(1.0)); ax.set_ylim(0, 1.05)
    ax.set_title(f"Test accuracy vs majority baseline — {tm['config']}")
    clean_axes(ax, "y")
    save(fig, "fig08_model_vs_baseline.png")

    # ------------------------------------------------ 9 complaint terms + themes
    fig, axes = plt.subplots(1, 2, figsize=(9.0, 4.4))
    ax = axes[0]
    top = terms.head(12).iloc[::-1]
    ax.barh(top["term"], top["n_reviews"], color=BLUE, height=0.65)
    ax.set_title("Top complaint terms")
    clean_axes(ax, "x")
    ax = axes[1]
    mix = (themes.groupby("theme_label", as_index=False)
           .agg(rate=("chain_rate", "first"), hits=("n_hits", "sum"))
           .sort_values("rate"))
    ax.barh(mix["theme_label"], mix["rate"], color=TEAL, height=0.65)
    ax.xaxis.set_major_formatter(PercentFormatter(1.0))
    for i, (r, h) in enumerate(zip(mix["rate"], mix["hits"])):
        ax.text(r + 0.005, i, f"{r:.1%} ({h:,})", va="center", fontsize=7)
    ax.set_xlim(0, mix["rate"].max() * 1.35)
    ax.set_title("Complaint themes across the chain")
    clean_axes(ax, "x")
    fig.tight_layout()
    save(fig, "fig09_complaint_terms_themes.png")

    # ---------------------------------------------------- 10 branch theme lift
    p = priorities.head(12).iloc[::-1]
    fig, ax = plt.subplots(figsize=(8.0, 4.2))
    vals = p["top_issue_1_lift"]
    bar_colors = [AMBER if n else BLUE for n in p["top_issue_1_notable"]]
    ax.barh(p["Branch"] + " – " + p["top_issue_1"].astype(str), vals,
            color=bar_colors, height=0.65)
    for i, (v, r) in enumerate(zip(vals, p["top_issue_1_rate"])):
        ax.text(v + 0.03, i, f"×{v:.2f} ({r:.0%} of complaints)", va="center", fontsize=7.4)
    ax.axvline(1.0, color=NAVY, linewidth=1)
    ax.set_xlim(0, max(vals.max() * 1.35, 2.0))
    ax.set_xlabel("lift of the branch's top issue vs the chain average")
    ax.set_title("Branches with the most concentrated complaint issues")
    clean_axes(ax, "x")
    save(fig, "fig10_branch_theme_lift.png")

    print("done")


if __name__ == "__main__":
    main()
