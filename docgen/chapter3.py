"""Sections VIII and IX: Results and Discussion, System Evaluation."""
from docx.enum.text import WD_ALIGN_PARAGRAPH

from .setup import add_figure, add_table, bullets, heading, lead_para, para

ABBR = {
    "TfidfVectorizer": "TF-IDF",
    "CountVectorizer": "Count",
    "Word+Char TF-IDF": "Word+char",
    "LogisticRegression": "LR",
    "LinearSVC": "SVC",
    "MultinomialNB": "NB",
}


def short_config(row):
    if row["model"].startswith("Dummy"):
        return "Majority-class baseline"
    if row["vectorizer"] == "AFINN lexicon":
        return "AFINN lexicon baseline"
    if row["vectorizer"] == "Word+Char TF-IDF":
        return f"Word+char TF-IDF + {ABBR[row['model']]}"
    return f"{ABBR[row['vectorizer']]} {row['ngram_range']} + {ABBR[row['model']]}"


def results(doc, d, fig):
    heading(doc, "VIII. RESULTS AND DISCUSSION", 1)
    para(doc,
         "This section reports the results in the order in which they were produced: the shape "
         "of the corpus, the class distribution of the split, the cross-validated comparison of "
         "all 29 configurations, the held-out test performance of the selected model, the "
         "diagnostics that qualify that performance, and the complaint and branch analyses. "
         "Every number is taken from the artifacts written by the pipeline, and the full tables "
         "are reproduced rather than summarized, because the size of the differences is part of "
         "the contribution.")

    heading(doc, "8.1 Profile of the Final Corpus", 2)
    para(doc,
         "Table 6 summarizes the corpus after preparation. Of the 6,491 Jollibee reviews "
         "returned by the join, one had an empty text field, 168 were removed by the Bisaya "
         "language scope, and 35 were removed as long duplicate texts. The final corpus contains "
         "6,287 reviews from 35 branches in 18 cities, posted between 12 February 2024 and 18 "
         "April 2025. Thirty-two branches meet the 30-review viability threshold and account for "
         "6,265 of the 6,287 reviews; the remaining 22 reviews belong to three very small stores "
         "that are reported but not prioritized.")
    add_table(
        doc,
        ["Characteristic", "Value", "Remarks"],
        [
            ["Jollibee reviews returned by the join", "6,491", "Reviews matched to 35 Jollibee stores."],
            ["Reviews with non-empty text", "6,490", "One record dropped for an empty comment."],
            ["Removed by the Bisaya language scope", "168 (2.6%)",
             "Concentrated in Cebu, Lapu-lapu, Davao, Ormoc, Valencia, and Koronadal."],
            ["Removed as long duplicate texts", "35", "Identical normalized text of four or more words."],
            ["Final modelling corpus", "6,287", "The dataset used in stages 03 to 06."],
            ["Branches (matched / usable)", "35 / 32", "Usable means at least 30 reviews."],
            ["Cities covered", "18", "Luzon, Visayas, and Mindanao."],
            ["Observation window", "2024-02-12 to 2025-04-18", "Date posted, UTC-normalized."],
            ["Short reviews (fewer than three words)", "1,129 (18.0%)", "Kept and flagged, not removed."],
            ["Rider-blamed reviews", "458 (7.3%)", "Excluded from the complaint corpus only."],
            ["Complaint corpus", "2,648", "Negative, branch-attributable, usable branch."],
            ["Median reviews per usable branch", "171", "Range from 42 to 503."],
            ["Mean negative share across usable branches", "49.2%", "Computed on branch-level rates."],
        ],
        widths=[2.05, 1.25, 2.7],
        caption="Profile of the Final Corpus",
        font_size=8.7,
    )
    add_figure(doc, fig["funnel"], 5.6,
               "Reviews Retained After Each Preparation Step")

    heading(doc, "8.2 Class Distribution and Train-Test Split", 2)
    para(doc,
         "The corpus is imbalanced in a way that shapes every subsequent decision. Negative "
         f"reviews are the largest class at {d['n_neg']:,} ({d['pct_neg']:.1%}), Positive reviews "
         f"follow at {d['n_pos']:,} ({d['pct_pos']:.1%}), and Neutral reviews are a distant third "
         f"at {d['n_neu']:,} ({d['pct_neu']:.1%}). The imbalance is not an accident of sampling; "
         "it reflects how customers use star ratings, with relatively few people choosing three "
         "stars.")
    para(doc,
         "The stratified 80/20 split preserves those proportions almost exactly. The training "
         "partition contains 5,029 reviews and the test partition contains 1,258, and every "
         "class share moves by less than one-tenth of a percentage point. Because the split is "
         "grouped by normalized text, the test partition shares no review text with the training "
         "partition: the seen-in-train diagnostic returns zero. Table 7 reports the counts and "
         "Figure 4 shows the composition.")
    add_table(
        doc,
        ["Class", "Train (n)", "Train (%)", "Test (n)", "Test (%)", "Total"],
        [
            ["Negative", "2,448", "48.7", "612", "48.6", "3,060"],
            ["Neutral", "492", "9.8", "124", "9.9", "616"],
            ["Positive", "2,089", "41.5", "522", "41.5", "2,611"],
            ["Total", "5,029", "100.0", "1,258", "100.0", "6,287"],
        ],
        widths=[1.3, 0.95, 0.95, 0.9, 0.9, 0.9],
        caption="Class Distribution of the Training and Test Partitions",
        font_size=9,
        center_cols=[1, 2, 3, 4, 5],
        bold_first_col=True,
    )
    add_figure(doc, fig["classes"], 5.2,
               "Sentiment Composition of the Final Corpus")

    heading(doc, "8.3 Cross-Validation Results", 2)
    para(doc,
         "Table 8 reports all 29 configurations, sorted by mean macro-F1 across the five grouped "
         "folds. The spread is wide: the best configuration reaches 0.619 and the worst reaches "
         "0.263, a difference large enough that the choice of representation matters more than "
         "any small tuning gain. The median grid configuration scores 0.546, seventeen of the 24 "
         "grid configurations beat the AFINN baseline's 0.435, and twelve exceed 0.550.")
    para(doc,
         "The selected configuration is TF-IDF over unigram-to-trigram ranges with Logistic "
         "Regression. It reaches a cross-validated macro-F1 of "
         f"{d['best']['macro_f1_mean']:.3f} \u00b1 {d['best']['macro_f1_std']:.3f}, with macro "
         f"precision {d['best']['macro_precision_mean']:.3f}, macro recall "
         f"{d['best']['macro_recall_mean']:.3f}, and accuracy "
         f"{d['best']['accuracy_mean']:.3f}. Its per-class F1 scores are "
         f"{d['best']['f1_negative_mean']:.3f} for Negative, "
         f"{d['best']['f1_neutral_mean']:.3f} for Neutral, and "
         f"{d['best']['f1_positive_mean']:.3f} for Positive. The gap between the Negative and "
         "Positive scores is modest; the gap between either of them and Neutral is not.")
    rows = []
    fills = {}
    for i, (_, r) in enumerate(d["cv"].sort_values("rank").iterrows()):
        star = " *" if r["is_best"] else ""
        rows.append([
            str(int(r["rank"])),
            short_config(r) + star,
            f"{r['macro_f1_mean']:.3f} \u00b1 {r['macro_f1_std']:.3f}",
            f"{r['macro_precision_mean']:.3f}",
            f"{r['macro_recall_mean']:.3f}",
            f"{r['accuracy_mean']:.3f}",
            f"{r['f1_negative_mean']:.3f}",
            f"{r['f1_neutral_mean']:.3f}",
            f"{r['f1_positive_mean']:.3f}",
        ])
        if r["is_best"]:
            fills[i] = "FDE9D9"
    add_table(
        doc,
        ["Rank", "Configuration", "Macro-F1", "P", "R", "Acc", "F1 neg", "F1 neu", "F1 pos"],
        rows,
        widths=[0.42, 1.72, 0.87, 0.51, 0.51, 0.47, 0.5, 0.5, 0.5],
        caption="Five-Fold Grouped Cross-Validation Results for All 29 Configurations",
        font_size=7.9,
        center_cols=[0, 2, 3, 4, 5, 6, 7, 8],
        note="P = macro precision, R = macro recall, Acc = accuracy. * Selected configuration, "
             "the highest mean macro-F1 inside the 24-configuration grid. Rows 25\u201327 are "
             "extra word-plus-character experiments and rows 28\u201329 are baselines; none of "
             "them is eligible for selection. Values are fold means, with the standard "
             "deviation shown for macro-F1.",
        row_fill=fills,
    )
    add_figure(doc, fig["cv_all"], 6.0,
               "Cross-Validated Macro-F1 of All 29 Configurations")
    add_figure(doc, fig["grid"], 5.3,
               "Cross-Validated Macro-F1 Across the 24-Configuration Grid")

    heading(doc, "8.4 Effect of Vectorizer, N-gram Range, and Classifier", 2)
    para(doc,
         "Averaging within the grid separates the three factors. The n-gram range has by far "
         "the largest effect. Unigram-to-trigram and unigram-only ranges average 0.586 and 0.589 "
         "respectively, the bigram range falls to 0.489, and the trigram range collapses to "
         "0.309. Moving from unigrams to pure trigrams therefore costs about 0.28 macro-F1, "
         "which is consistent with the sparsity argument in Ojo et al. (2021): on a six-thousand-"
         "review corpus, three-word sequences are mostly unique, so the feature matrix becomes "
         "wide and thin.")
    para(doc,
         "The vectorizer matters less on average, but it matters at the top. TF-IDF averages "
         "0.501 against 0.486 for raw counts, a difference of about 1.5 points, and every one of "
         "the five highest-ranked configurations in Table 8 uses a TF-IDF representation. The "
         "reason is visible in the term weights: inverse "
         "document frequency suppresses generic complaint words such as \u201corder\u201d and "
         "\u201cJollibee\u201d that appear almost everywhere and amplifies specific ones such as "
         "\u201ckulang\u201d or \u201cundercooked\u201d.")
    para(doc,
         "The classifier effect is larger than the vectorizer effect and smaller than the "
         "n-gram effect. Logistic Regression averages 0.517, Linear SVC 0.510, and Naive Bayes "
         "0.454. Logistic Regression is the best classifier in seven of the eight "
         "representation cells; the exception is TF-IDF unigram, where Linear SVC is marginally "
         "ahead at 0.614 against 0.607. Naive Bayes fails mainly on the Neutral class: all "
         "eight of its configurations produce a Neutral F1 below 0.06, and four produce exactly "
         "zero. The independence assumption and the absence of class weighting let the majority "
         "classes absorb the middle class.")
    para(doc,
         "The interaction between factors is what produces the winner. TF-IDF and Logistic "
         "Regression are individually the best choices, and the combined (1,3) range supplies "
         "phrase-level features that unigrams lack without discarding unigrams, which is why it "
         "edges out the unigram-only variant at the top even though its average across all "
         "classifiers is slightly lower. The extra word-plus-character experiment lands second "
         "at 0.618, statistically indistinguishable from the winner, which suggests that "
         "subword features are a promising direction for future iterations rather than a "
         "necessary ingredient for this one.")

    heading(doc, "8.5 Held-Out Test Performance", 2)
    para(doc,
         "The selected model was refitted on the full training partition and scored once on the "
         "1,258-review test set. It reaches "
         f"{d['acc']:.2%} accuracy and a macro-F1 of {d['macro']:.3f}. The majority-class "
         f"baseline achieves {d['baseline']:.2%} accuracy, so the model improves accuracy by "
         f"{(d['acc'] - d['baseline']) * 100:.1f} percentage points while more than tripling "
         "macro-F1. The cross-validation estimate was 0.619, so the test result is 0.006 lower, "
         "which indicates that the model did not overfit the training folds.")
    add_table(
        doc,
        ["Class", "Precision", "Recall", "F1-score", "Support"],
        [
            ["Negative", f"{d['rep']['Negative']['precision']:.3f}",
             f"{d['rep']['Negative']['recall']:.3f}",
             f"{d['rep']['Negative']['f1-score']:.3f}",
             f"{int(d['rep']['Negative']['support'])}"],
            ["Neutral", f"{d['rep']['Neutral']['precision']:.3f}",
             f"{d['rep']['Neutral']['recall']:.3f}",
             f"{d['rep']['Neutral']['f1-score']:.3f}",
             f"{int(d['rep']['Neutral']['support'])}"],
            ["Positive", f"{d['rep']['Positive']['precision']:.3f}",
             f"{d['rep']['Positive']['recall']:.3f}",
             f"{d['rep']['Positive']['f1-score']:.3f}",
             f"{int(d['rep']['Positive']['support'])}"],
            ["Macro average", f"{d['rep']['macro avg']['precision']:.3f}",
             f"{d['rep']['macro avg']['recall']:.3f}",
             f"{d['rep']['macro avg']['f1-score']:.3f}", "1,258"],
            ["Weighted average", f"{d['rep']['weighted avg']['precision']:.3f}",
             f"{d['rep']['weighted avg']['recall']:.3f}",
             f"{d['rep']['weighted avg']['f1-score']:.3f}", "1,258"],
        ],
        widths=[1.45, 1.05, 1.0, 1.0, 0.9],
        caption="Held-Out Test Performance of the Selected Model, by Class",
        font_size=9,
        center_cols=[1, 2, 3, 4],
        bold_first_col=True,
    )
    para(doc,
         "The class-level picture is asymmetric. Positive reviews are the easiest: precision "
         f"{d['rep']['Positive']['precision']:.3f} means that when the model says a review is "
         "positive it is almost always right, and recall "
         f"{d['rep']['Positive']['recall']:.3f} means it finds most of them. Negative reviews "
         "are found with similar recall but lower precision, because some neutral and positive "
         "reviews are pulled into the negative class. Neutral reviews remain the hard case: "
         f"precision {d['rep']['Neutral']['precision']:.3f} and recall "
         f"{d['rep']['Neutral']['recall']:.3f} mean that fewer than one in four neutral reviews "
         "is identified.")
    cm = d["cm"]
    add_table(
        doc,
        ["Actual \\ Predicted", "Negative", "Neutral", "Positive", "Total"],
        [
            ["Negative", str(cm[0][0]), str(cm[0][1]), str(cm[0][2]), str(sum(cm[0]))],
            ["Neutral", str(cm[1][0]), str(cm[1][1]), str(cm[1][2]), str(sum(cm[1]))],
            ["Positive", str(cm[2][0]), str(cm[2][1]), str(cm[2][2]), str(sum(cm[2]))],
        ],
        widths=[1.5, 1.05, 1.0, 1.0, 0.85],
        caption="Confusion Matrix of the Selected Model on the Test Set",
        font_size=9,
        center_cols=[1, 2, 3, 4],
        bold_first_col=True,
    )
    add_figure(doc, fig["test"], 6.0,
               "Test-Set Confusion Matrix and Per-Class Scores")

    heading(doc, "8.6 Error Analysis and Label Quality", 2)
    para(doc,
         "The confusion matrix locates the errors precisely. Of the 1,258 test reviews, 948 are "
         "classified correctly and 310 are not. The largest single error block is the 86 neutral "
         "reviews predicted as negative, which alone accounts for more than a quarter of all "
         "errors and for 87% of the neutral reviews that the model misses. Negative and "
         "positive reviews are rarely confused with each other directly: only 20 negative "
         "reviews are predicted positive and 66 positive reviews are predicted negative. The "
         "model has learned the polarity extremes and struggles with the ambiguous middle.")
    para(doc,
         "Review length explains part of that pattern. Accuracy on reviews with fewer than three "
         f"words is {d['short']['accuracy']:.1%} on {d['short']['n']:,} reviews, compared with "
         f"{d['long']['accuracy']:.1%} on the {d['long']['n']:,} longer reviews. Short reviews "
         "are often unambiguous in tone (\u201cmasarap\u201d, \u201cwalang gravy\u201d), so the "
         "model can classify them from a single token; longer reviews are more likely to mix "
         "praise and complaint, and the mixed cases are where the middle class is hardest to "
         "separate.")
    para(doc,
         "The proxy-label audit sets an upper bound on what any model trained on these labels "
         "can achieve. On the 99-review balanced sample, the star label and the manual label "
         f"agree on {d['agree_n']} of {d['agree_total']} reviews, or {d['agree_pct']:.1%}, with a "
         f"Cohen's kappa of {d['kappa']:.2f}. The confusion table shows that the disagreement is "
         "concentrated almost entirely in the star-Neutral class: 27 of 33 three-star reviews "
         "were read as negative by the human labeler, and only 6 were confirmed as neutral. "
         "Two-star and five-star reviews are far more reliable, with 32 of 33 and 28 of 33 "
         "confirmed respectively. In other words, the model's difficulty with the Neutral class "
         "is at least partly a labeling problem: many of the reviews it is asked to call neutral "
         "do not read as neutral.")
    ct = d["crosstab"]
    add_table(
        doc,
        ["Star label \\ Manual label", "Negative", "Neutral", "Positive", "Total"],
        [
            ["Negative", str(ct.loc["Negative", "Negative"]),
             str(ct.loc["Negative", "Neutral"]), str(ct.loc["Negative", "Positive"]),
             str(int(ct.loc["Negative"].sum()))],
            ["Neutral", str(ct.loc["Neutral", "Negative"]),
             str(ct.loc["Neutral", "Neutral"]), str(ct.loc["Neutral", "Positive"]),
             str(int(ct.loc["Neutral"].sum()))],
            ["Positive", str(ct.loc["Positive", "Negative"]),
             str(ct.loc["Positive", "Neutral"]), str(ct.loc["Positive", "Positive"]),
             str(int(ct.loc["Positive"].sum()))],
            ["Total", str(int(ct["Negative"].sum())), str(int(ct["Neutral"].sum())),
             str(int(ct["Positive"].sum())), "99"],
        ],
        widths=[1.65, 1.05, 0.95, 1.0, 0.8],
        caption="Star Proxy Label versus Manual Label on the 99-Review Audit Sample",
        font_size=9,
        center_cols=[1, 2, 3, 4],
        bold_first_col=True,
        note=f"Agreement = {d['agree_pct']:.1%} ({d['agree_n']}/{d['agree_total']}); Cohen's "
             f"kappa = {d['kappa']:.2f}. The sample is balanced by star class, so the agreement "
             "rate describes the audit sample, not the corpus prevalence.",
    )
    add_figure(doc, fig["labelcheck"], 6.0,
               "Test Accuracy by Review Length and Star-versus-Manual Label Agreement")

    heading(doc, "8.7 Complaint Terms and Themes", 2)
    para(doc,
         "Complaint extraction translates the classifier's output into operational language. "
         "Table 12 reports the nine themes across the 2,648 branch-attributable negative "
         "reviews. Missing items dominate at 36.9% (977 reviews), followed by wrong orders at "
         "21.8% (578), late delivery at 14.1% (373), small portions at 8.2% (218), and food "
         "quality at 7.6% (202). Staff and service, packaging, and cold food account for 5.1%, "
         "4.3%, and 3.2% respectively, and hygiene is almost absent at 0.3% (nine reviews). A "
         "review can match more than one theme, so the shares do not sum to 100%.")
    add_table(
        doc,
        ["Theme", "Share of complaints", "Reviews", "Rank"],
        [
            ["Missing item", "36.9%", "977", "1"],
            ["Wrong order", "21.8%", "578", "2"],
            ["Late delivery", "14.1%", "373", "3"],
            ["Small portion", "8.2%", "218", "4"],
            ["Food quality", "7.6%", "202", "5"],
            ["Staff and service", "5.1%", "136", "6"],
            ["Packaging", "4.3%", "114", "7"],
            ["Cold food", "3.2%", "86", "8"],
            ["Hygiene", "0.3%", "9", "9"],
        ],
        widths=[2.1, 1.35, 0.95, 0.7],
        caption="Complaint Theme Rates across the Chain",
        font_size=9,
        center_cols=[1, 2, 3],
        note="Base: 2,648 negative, branch-attributable reviews from the 32 usable branches. "
             "Themes are multi-label, so shares do not sum to 100%.",
    )
    para(doc,
         "The term-level view in Table 13 is more concrete. Chicken is mentioned in 482 negative "
         "reviews (18.2%), gravy in 266 (10.0%), and fries in 259 (9.8%). The Tagalog word "
         "\u201ckulang\u201d, which means lacking or insufficient, appears in 179 reviews (6.8%), "
         "and the phrase \u201cno gravy\u201d appears in 90. The list mixes product names "
         "(chicken, burger, spaghetti, rice), missing-item language (missing, kulang, "
         "incomplete), and preparation language (spicy, thigh, breast, leg). This is exactly the "
         "kind of vocabulary that a manager can act on, and it is also the vocabulary that an "
         "English-only lexicon would largely miss.")
    term_rows = []
    for _, r in d["terms"].head(15).iterrows():
        kind = {1: "Unigram", 2: "Bigram", 3: "Trigram"}.get(int(r["n_words"]), "")
        term_rows.append([str(int(r["rank"])), str(r["term"]), kind, f"{int(r['n_reviews']):,}",
                          f"{r['pct_reviews']:.1%}"])
    add_table(
        doc,
        ["Rank", "Term or phrase", "Type", "Reviews", "Share"],
        term_rows,
        widths=[0.55, 1.75, 1.0, 1.0, 0.9],
        caption="Most Frequent Complaint Terms and Phrases, Chain Level",
        font_size=8.8,
        center_cols=[0, 2, 3, 4],
        note="Base: 2,648 branch-attributable negative reviews. Terms are ranked by the number "
             "of reviews containing them; the full top-50 list is in complaint_terms_chain.csv.",
    )
    add_figure(doc, fig["themes"], 5.8,
               "Complaint Themes across the Chain")
    add_figure(doc, fig["terms"], 5.9,
               "Most Frequent Complaint Terms and Phrases")

    heading(doc, "8.8 Branch-Level Insights", 2)
    para(doc,
         "Branch-level aggregation is where the analysis becomes a prioritization tool. The "
         "mean negative share across the 32 usable branches is 49.2%, but the spread is wide. "
         "EDSA Kamias has the highest negative share at 66.7% of 93 reviews, followed by Ayala "
         "Mall Circuit at 64.2% of 165, Makati Avenue at 63.8% of 401, Taft Drive-Thru at 63.3% "
         "of 177, and Greenhills at 60.3% of 58. At the other end, Koronadal HW DT2 has a "
         "negative share of 32.7% of 208 reviews, Gil Fernando 33.4% of 356, and SM Center Ormoc "
         "36.6% of 82. Figure 11 ranks all 32 branches.")
    add_figure(doc, fig["branches"], 5.5,
               "Negative-Review Share by Branch, 32 Usable Branches")
    para(doc,
         "Raw shares identify which branches are unhappy overall, but not what they are unhappy "
         "about. The lift analysis answers the second question. Table 14 lists the twelve "
         "branches with the most concentrated top issue, and Figure 12 displays the same "
         "information as a deviation from the chain average. Lianas Alabang is the clearest "
         "example: 24.0% of its 25 complaints concern small portions, against a chain rate of "
         "8.2%, a lift of 2.92. Puregold E. Rod has a food-quality rate of 20.4% against 7.6%, a "
         "lift of 2.68. Acacia Lane has a cold-food rate of 8.3% against 3.2%, a lift of 2.57, "
         "and a staff-and-service rate of 10.0% against 5.1%.")
    top = d["priorities"].head(12)
    rows = []
    for _, r in top.iterrows():
        rows.append([
            str(r["Branch"]),
            str(int(r["n_complaints"])),
            f"{r['top_issue_1']} ({r['top_issue_1_rate']:.0%})",
            f"\u00d7{r['top_issue_1_lift']:.2f}",
            f"{r['top_issue_2']} ({r['top_issue_2_rate']:.0%})",
            f"\u00d7{r['top_issue_2_lift']:.2f}" if r["top_issue_2_lift"] == r["top_issue_2_lift"]
            else "\u2014",
        ])
    add_table(
        doc,
        ["Branch", "Complaints", "Top issue 1 (rate)", "Lift", "Top issue 2 (rate)", "Lift"],
        rows,
        widths=[1.55, 0.7, 1.35, 0.55, 1.3, 0.55],
        caption="Branches with the Most Concentrated Complaint Issues",
        font_size=8.2,
        center_cols=[1, 3, 5],
        note="Lift = branch theme rate divided by the chain theme rate. Branches are ordered by "
             "the lift of their top issue. The full 32-branch table is in branch_priorities.csv.",
    )
    add_figure(doc, fig["branch_lift"], 6.0,
               "Deviation of Each Branch's Top Issue from the Chain Average")
    para(doc,
         "Two cautions apply to these rankings. First, a small complaint base makes a rate "
         "unstable: Lianas Alabang has only 25 complaints, so its 24.0% rate rests on six "
         "reviews. The notable flag requires at least three matching complaints, which reduces "
         "but does not eliminate that instability. Second, lift identifies concentration, not "
         "volume. A branch with a high lift on a rare theme may matter less than a large branch "
         "with a moderate lift on a common one, which is why Table 14 reports the complaint "
         "count alongside the rate. The two measures are meant to be read together: volume says "
         "where the most customers are affected, and lift says where the problem is most "
         "characteristic of the branch.")

    heading(doc, "8.9 Discussion", 2)
    para(doc,
         "The results answer the research questions in a consistent way. On the first question, "
         "raw reviews can be turned into a usable corpus with a documented sequence of filters, "
         f"and the cost of that sequence is modest: {d['n_all']:,} of 6,491 matched reviews "
         "survive. On the second, a three-class classifier is viable but uneven: overall "
         "accuracy of 75.4% is useful for triage, while Neutral recall of 20.2% means the middle "
         "class should not be used for fine-grained reporting without further work.")
    para(doc,
         "On the third question, the comparison is decisive about the shape of the solution. "
         "The n-gram range matters far more than the choice between Count and TF-IDF, and pure "
         "trigram representations are unusable at this corpus size. The best configuration "
         "combines the combined unigram-to-trigram range with TF-IDF and Logistic Regression, "
         "and it beats both baselines by a wide margin: 0.619 against 0.435 for AFINN and 0.218 "
         "for the majority class on macro-F1, and 75.4% against 48.6% on accuracy. The word-plus-"
         "character experiment ties the winner, which is a useful signal for future work but not "
         "a reason to change the pre-specified selection.")
    para(doc,
         "On the fourth question, complaint extraction produces a readable and differentiated "
         "picture. Missing items, wrong orders, and late delivery dominate the chain, but the "
         "branch-level view shows that the chain average hides local problems: cold food at "
         "Acacia Lane, small portions at Lianas Alabang, and food quality at Puregold E. Rod are "
         "all roughly two and a half to three times the chain rate. That differentiation is the "
         "practical value of the analysis, and it would not appear in a chain-wide word "
         "frequency list.")
    para(doc,
         "On the fifth question, the label audit shows that star ratings are reasonable for the "
         "extremes and weak for the middle. Negative and Positive labels agree with human "
         "readings in 97% and 85% of the audit cases, while Neutral labels agree "
         "only 18% of the time. This is the most important caveat in the study: the model's "
         "Neutral performance is limited as much by the construct as by the algorithm. A future "
         "iteration that collects explicit human labels for ambiguous reviews, or that collapses "
         "the task into a binary positive-versus-negative problem, would likely produce a "
         "cleaner and more defensible result.")
    para(doc,
         "Finally, the results are consistent with the literature and add a Philippine-specific "
         "data point. The n-gram saturation effect reported by Ojo et al. (2021) appears "
         "clearly, the lexicon disadvantage reported by Srivastava et al. (2022) is even larger "
         "than expected because AFINN is English-only, and the language-aware preprocessing "
         "recommended by Matlatipov et al. (2022) proves necessary for Taglish. The study's "
         "addition is the connection between those modelling choices and a branch-level action "
         "list, which is what an operations audience actually needs.")


def evaluation(doc, d):
    heading(doc, "IX. SYSTEM EVALUATION", 1)
    para(doc,
         "Evaluation covers two objects: the classifier and the analytics pipeline that "
         "produces the reports. The classifier is evaluated with the metrics defined in "
         "Evaluation Protocol. The pipeline is evaluated functionally, by checking that each stage produces the "
         "expected artifact with the expected content and that the analytical invariants hold. "
         "The interactive dashboard is excluded from functional testing because it is not yet "
         "implemented, and that exclusion is stated rather than concealed.")

    heading(doc, "9.1 Evaluation Criteria and Results", 2)
    para(doc,
         "Table 15 sets the criteria before the results are read. The targets are deliberately "
         "modest and operational: a corpus large enough to train on, a model that clearly beats "
         "trivial baselines, usable recall on the two polar classes, a reproducible run, and a "
         "label audit that quantifies rather than assumes label quality. Three criteria are met, "
         "one is partially met, and one is not met.")
    add_table(
        doc,
        ["Criterion", "Target", "Result", "Status"],
        [
            ["Corpus size", "At least 5,000 reviews", "6,287 reviews from 35 branches", "Met"],
            ["Accuracy versus majority baseline", "At least 15 points higher",
             f"{d['acc']:.1%} versus {d['baseline']:.1%} (+{100 * (d['acc'] - d['baseline']):.1f} points)",
             "Met"],
            ["Macro-F1 versus AFINN", "Higher than the lexicon baseline",
             f"{d['macro']:.3f} versus 0.435 (CV)", "Met"],
            ["Neutral-class recall", "At least 0.50",
             f"{d['rep']['Neutral']['recall']:.3f}", "Not met"],
            ["Reproducibility", "Same corpus and CV table on re-run",
             "Grouped split, 0 shared texts, seeded run", "Met"],
            ["Proxy-label quality", "At least 80% agreement",
             f"{d['agree_pct']:.1%} agreement, kappa {d['kappa']:.2f}", "Partially met"],
        ],
        widths=[1.6, 1.45, 2.0, 0.95],
        caption="Evaluation Criteria and Results",
        font_size=8.6,
        center_cols=[3],
        bold_first_col=True,
    )
    para(doc,
         "The Neutral-recall failure is the honest headline of the evaluation. It is not a "
         "borderline miss: 0.202 is well below the 0.50 target, and the audit explains why. "
         "Because 27 of 33 star-neutral reviews read as complaints, the class that the model is "
         "asked to learn is internally inconsistent. A model that predicted Neutral more "
         "aggressively would raise recall but would lower precision on the two classes that "
         "managers actually use for triage. The evaluation treats this as a construct problem to "
         "be fixed at the labeling stage, not as a tuning problem to be fixed by adjusting "
         "thresholds.")

    heading(doc, "9.2 Functional Testing of the Pipeline", 2)
    para(doc,
         "Table 16 lists the functional checks performed on the implemented pipeline. Each check "
         "is tied to an observable artifact rather than to a visual impression, so the result "
         "can be reproduced by re-running the corresponding script.")
    add_table(
        doc,
        ["Test case", "Method", "Result"],
        [
            ["End-to-end execution",
             "Run the six numbered stages and the single-file pipeline on the raw CSV inputs.",
             "Passed: all stages completed and wrote their artifacts."],
            ["Corpus counts",
             "Compare the written corpus against the printed preparation funnel.",
             "Passed: 6,491 \u2192 6,490 \u2192 6,322 \u2192 6,287."],
            ["Split integrity",
             "Check the intersection of normalized texts between train and test.",
             "Passed: 0 shared texts; class shares within 0.1 point."],
            ["Leakage control",
             "Confirm vectorizers are fitted inside folds and the test set is scored once.",
             "Passed: pipeline objects are fitted per fold; one evaluation run."],
            ["Model persistence",
             "Reload the saved pipeline in a fresh process and predict on sample text.",
             "Passed: predictions reproduced after importing the text module."],
            ["Metric recomputation",
             "Recompute accuracy and macro-F1 from the prediction file.",
             "Passed: values match test_metrics.json."],
            ["Branch coverage",
             "Count branches and usable branches in the summary.",
             "Passed: 35 branches, 32 usable, 2,648 complaints."],
            ["Dashboard functional tests",
             "Filter correctness, label display, search, empty-input handling.",
             "Not applicable: dashboard not yet implemented."],
        ],
        widths=[1.6, 2.65, 1.75],
        caption="Functional Test Cases and Results",
        font_size=8.5,
    )

    heading(doc, "9.3 Threats to Validity", 2)
    bullets(doc, [
        ("Construct validity. ",
         "Star ratings are a proxy for sentiment, and the audit shows that the proxy is weak "
         "for the middle class. Results describe agreement with star labels, not agreement with "
         "a verified human judgment of every review."),
        ("Internal validity. ",
         "The grouped split and fold-internal vectorization remove the most common leakage "
         "paths, but the same data were inspected repeatedly during development. The test set "
         "was scored once, which limits, but does not eliminate, the risk of implicit "
         "adaptation."),
        ("External validity. ",
         "The corpus covers one brand, 35 branches, and a fourteen-month window from a single "
         "platform. The vocabulary and the theme distribution may differ on other platforms, "
         "other brands, or later periods."),
        ("Measurement validity of themes. ",
         "Regex themes capture the nine predefined categories and miss complaints phrased in "
         "ways the patterns do not anticipate. Untagged complaints remain in the corpus, so "
         "theme shares are lower bounds."),
        ("Statistical stability. ",
         "Small branches produce unstable rates. The three-hit minimum and the lift threshold "
         "reduce the risk of overreacting to a single review, but they do not remove it."),
    ])
    para(doc,
         "None of these threats invalidates the comparison between configurations, because all "
         "configurations share the same labels, the same split, and the same themes. They do "
         "limit the strength of claims about the real world, and the conclusions in Conclusion "
         "and Recommendations are phrased accordingly.")
