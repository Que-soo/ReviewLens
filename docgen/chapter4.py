"""Sections X to XIV: Conclusion, Significance, Ethics, References, Appendices."""
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt

from .setup import (add_table, bullets, code_block, heading, lead_para, numbered, para,
                    rich_para)


def conclusion(doc, d):
    heading(doc, "X. CONCLUSION AND RECOMMENDATIONS", 1)
    heading(doc, "10.1 Conclusion", 2)
    para(doc,
         "This study set out to determine whether a small, reproducible text mining system "
         "could turn Jollibee's public delivery reviews into a branch-level action list. The "
         "answer is a qualified yes. The pipeline assembled 6,287 usable reviews from 35 "
         "branches, trained and compared 29 configurations under a leakage-controlled protocol, "
         f"and produced a selected model that reaches {d['acc']:.2%} test accuracy and a "
         f"macro-F1 of {d['macro']:.3f}. Against the majority-class baseline, accuracy improves "
         "by more than 26 percentage points; against the AFINN lexicon, macro-F1 improves by "
         "0.18. Those margins are large enough to conclude that supervised learning over "
         "Philippine review text is worth the effort.")
    para(doc,
         "The comparison also shows where the effort should go. The n-gram range dominates the "
         "choice of vectorizer and, on this corpus, dominates the choice of classifier as well: "
         "pure trigrams lose roughly 0.28 macro-F1 relative to unigrams, while TF-IDF gains only "
         "about 0.015 over raw counts. The best configuration, TF-IDF over unigram-to-trigram "
         "ranges with Logistic Regression, combines the strongest representation with the "
         "classifier that handles the middle class least badly. The word-plus-character "
         "experiment ties that result, which suggests that subword features are a viable "
         "direction but not yet a decisive advantage.")
    para(doc,
         "The class-level conclusion is more sobering. Negative and Positive reviews are "
         "classified with F1 scores of 0.789 and 0.867, which is adequate for triage. Neutral "
         "reviews are classified with an F1 of 0.182, and the audit explains most of the gap: "
         "only 6 of 33 three-star reviews in the manual sample actually read as neutral, while "
         "27 read as complaints. A model cannot reliably learn a class whose labels do not "
         "consistently describe the same construct. The study therefore concludes that the "
         "three-class formulation is useful for describing the extremes and for complaint "
         "mining, but that Neutral predictions should not be used for fine-grained reporting "
         "until the labels are improved.")
    para(doc,
         "The complaint analysis meets its objective. Missing items, wrong orders, and late "
         "delivery dominate the chain, but the branch view shows concentrated local problems "
         "that the chain average hides: cold food at Acacia Lane (2.57 times the chain rate), "
         "small portions at Lianas Alabang (2.92 times), and food quality at Puregold E. Rod "
         "(2.68 times). Twenty-six of the 32 usable branches have at least one notable top "
         "issue under the predefined rule. This is the project's most directly usable output, "
         "because it names a branch, a theme, and a magnitude that a manager can verify on a "
         "store visit.")
    para(doc,
         "Taken together, the results support the general objective at the level of decision "
         "support. ReviewLens can classify sentiment well enough to separate unhappy customers "
         "from satisfied ones, and it can convert that separation into a ranked, branch-specific "
         "list of issues. It is not yet a measurement instrument for neutral opinion, and it is "
         "not a substitute for on-site inspection. Within those bounds, it demonstrates that a "
         "student team with ordinary hardware can build an auditable, reproducible analytics "
         "system around a public review dataset, and that the resulting outputs are concrete "
         "enough to be acted on.")

    heading(doc, "10.2 Recommendations", 2)
    heading(doc, "10.2.1 For Operational Use", 3)
    bullets(doc, [
        "Treat the branch priority table as a triage list, not as a verdict. Verify each "
        "notable issue with a store visit, an order audit, or a short crew interview before "
        "allocating resources.",
        "Address the chain-wide themes first where they are cheapest to fix. Missing items and "
        "wrong orders together appear in more than half of the complaint corpus, and both are "
        "process problems that can be improved through order confirmation, packing checklists, "
        "and shift briefings.",
        "Read volume and lift together. A large branch with a moderate lift affects more "
        "customers than a small branch with an extreme lift, and the two cases call for "
        "different responses.",
        "Re-run the pipeline on a fixed cadence, such as monthly, and compare each branch "
        "against its own previous period rather than only against the chain average.",
        "Do not use the outputs to rank or discipline individual employees. The unit of analysis "
        "is a review, not a person, and the data cannot attribute a complaint to a crew member.",
    ])
    heading(doc, "10.2.2 For Improving the Model", 3)
    bullets(doc, [
        "Improve the labels before improving the algorithm. Commission a stratified human "
        "annotation of several hundred reviews with a written codebook and adjudication of "
        "disagreements, then retrain and re-audit. This is the single change most likely to "
        "raise Neutral performance.",
        "Consider reformulating the task. A binary positive-versus-negative model, or an "
        "ordinal model over stars with a separate uncertainty flag, may fit the data better "
        "than a hard three-class boundary.",
        "Evaluate a multilingual transformer and a Filipino-specific language model against the "
        "current linear baseline. The corpus is small enough that a pretrained model may "
        "generalize better on Taglish, and the comparison would show whether the added "
        "complexity is justified.",
        "Promote character n-grams from the extra experiment to the main grid, and test a "
        "word-plus-character union with Logistic Regression as well as Linear SVC.",
        "Add probability calibration and an abstention rule so that low-confidence reviews are "
        "routed to human review instead of being forced into a class.",
        "Use a temporal split, training on earlier reviews and testing on later ones, to measure "
        "how quickly the vocabulary and the complaint mix drift.",
        "Report bootstrap confidence intervals for branch-level rates so that small-branch "
        "rankings carry an explicit margin of error.",
    ])
    heading(doc, "10.2.3 For the System", 3)
    bullets(doc, [
        "Implement the Streamlit dashboard against the existing artifacts, starting with the "
        "branch comparison and complaint summary because those are the views managers asked "
        "for first.",
        "Schedule the pipeline, version every run, and store the configuration record with the "
        "outputs so that a report can be traced to the model that produced it.",
        "Add automated checks that fail the run when artifact counts or class shares move "
        "outside expected bounds, which catches silent data problems early.",
        "Extend the corpus to additional brands and platforms so that branch comparisons are not "
        "limited to one brand's customer base.",
        "Add unsupervised theme discovery, such as embedding-based clustering of untagged "
        "complaints, to surface issues that the nine predefined regex categories miss.",
    ])


def significance(doc, d):
    heading(doc, "XI. SIGNIFICANCE OF THE PROJECT", 1)
    para(doc,
         "The project has practical value for four groups and academic value for a fifth. Each "
         "benefit below is tied to an output that the pipeline actually produces, rather than to "
         "a general promise about data analytics.")
    heading(doc, "11.1 Branch Managers and Operations Staff", 2)
    para(doc,
         "Branch managers receive a short, ranked list of the issues that are over-represented "
         "in their store's reviews, with the rate and the lift beside each issue. That is more "
         "actionable than a star average, which cannot distinguish a missing item from a cold "
         "fries complaint. The review table behind each number lets a manager read the actual "
         "comments, which makes the summary verifiable rather than opaque. Because the outputs "
         "are produced by a fixed rule, a manager can compare this month with last month without "
         "worrying that the measurement changed.")
    heading(doc, "11.2 Chain Management and Quality Assurance", 2)
    para(doc,
         "At the chain level, the analysis separates systemic problems from local ones. Missing "
         "items and wrong orders appear in more than half of all complaints, which points to "
         "process and training rather than to individual stores. Cold food and small portions, "
         "by contrast, cluster in a small number of branches, which points to store-level "
         "execution. That distinction is useful for allocating training, equipment, and audit "
         "attention. The lift measure also gives quality assurance a defensible way to choose "
         "which stores to visit first when the number of stores exceeds the number of auditors.")
    heading(doc, "11.3 Customers", 2)
    para(doc,
         "Customers benefit indirectly but materially. When complaints are aggregated and "
         "prioritized, recurring issues become visible to management before they escalate, and "
         "corrective action can be taken earlier. The project does not give customers a new "
         "channel; it makes the channel they already use more likely to produce a response.")
    heading(doc, "11.4 Academic Community and Future Researchers", 2)
    para(doc,
         "The study contributes a documented Philippine Taglish review corpus, a reproducible "
         "comparison of 29 classical configurations, and an honest audit of star-based labels. "
         "Future researchers can reuse the pipeline, the tokenizer, and the evaluation protocol, "
         "and they can compare their models against the baselines reported here. The negative "
         "result on the Neutral class is as useful as the positive results, because it identifies "
         "a construct problem that a better algorithm alone will not solve.")
    heading(doc, "11.5 The Institution and the Program", 2)
    para(doc,
         "For the Bachelor of Science in Information Technology program, the project demonstrates "
         "an end-to-end data analytics workflow that goes beyond model fitting: data acquisition, "
         "cleaning, leakage control, evaluation, error analysis, reporting, and ethical "
         "reasoning. It is a reusable case study for courses in data mining, machine learning, "
         "and capstone development.")


def ethics(doc, d):
    heading(doc, "XII. ETHICAL CONSIDERATIONS", 1)
    para(doc,
         "The project uses public data, but public availability does not remove ethical "
         "obligations. The considerations below follow the principles of data privacy, fairness, "
         "transparency, and non-maleficence, and each one is tied to a concrete practice in the "
         "pipeline rather than to a general statement of intent.")
    heading(doc, "12.1 Privacy and Anonymity", 2)
    para(doc,
         "Only publicly posted reviews are used. No names, profile photos, contact details, or "
         "account identifiers are stored in the corpus, and the review identifier is retained "
         "only to support de-duplication and traceability. The analysis is conducted at the "
         "level of reviews and branches, not individuals, and no attempt is made to re-identify "
         "a reviewer from the text, the date, or the branch. Reports present counts, rates, and "
         "aggregated themes; they never quote a review in a way that could identify its author.")
    heading(doc, "12.2 Consent and Terms of Use", 2)
    para(doc,
         "The dataset is distributed publicly on Kaggle for research and educational use, and "
         "the project relies on that distribution rather than on scraping. No attempt is made to "
         "bypass platform protections, and the analysis does not redistribute the raw review "
         "text beyond the anonymized excerpts needed to illustrate a method. Users who post "
         "public reviews reasonably expect them to be read; they do not expect to be personally "
         "identified or targeted, and the design respects that distinction.")
    heading(doc, "12.3 Fairness and Bias", 2)
    para(doc,
         "Three biases are acknowledged. Language bias arises because Bisaya reviews are excluded "
         "from the scope, so the system under-represents Visayas and Mindanao customers even "
         "though it includes branches from those regions. Platform bias arises because the "
         "corpus comes from one delivery platform, whose customers may differ from dine-in "
         "customers. Label bias arises because star ratings are not a neutral measurement "
         "instrument; the audit shows that three-star ratings are read as complaints far more "
         "often than as neutral opinions. The project mitigates these biases by declaring them, "
         "reporting per-class results instead of a single accuracy figure, and refusing to use "
         "the outputs for individual performance evaluation.")
    heading(doc, "12.4 Responsible Interpretation", 2)
    para(doc,
         "The outputs describe customer opinion, not verified quality or food safety. A high "
         "complaint rate is a signal to investigate, not proof of a violation, and the report "
         "says so wherever the rankings appear. Branch rankings carry sample sizes and lift "
         "values so that a reader can see how much evidence supports each position. The Neutral "
         "class is explicitly marked as unreliable for fine-grained reporting, and the label "
         "audit is disclosed rather than buried in an appendix.")
    heading(doc, "12.5 Non-Maleficence", 2)
    para(doc,
         "The most plausible harm from this kind of analysis is reputational: a branch or a crew "
         "could be blamed for a problem that the data cannot actually attribute to them. The "
         "project reduces that risk by grouping at the branch level, by excluding rider-blamed "
         "reviews from the complaint corpus, by requiring at least three matching complaints "
         "before flagging a theme, and by recommending verification before action. It does not "
         "publish a public ranking of stores, and it does not name employees.")
    heading(doc, "12.6 Transparency, Security, and Retention", 2)
    para(doc,
         "The pipeline is scripted, seeded, and documented, and every reported number can be "
         "traced to an artifact. That transparency is an ethical as well as a technical "
         "property: it lets a reader check a claim instead of trusting it. Data are stored "
         "locally in the project workspace, access is limited to the proponents, and the corpus "
         "contains no personal data to protect beyond the review text itself. The anonymized "
         "derived datasets are retained for reproducibility, while raw copies are kept only as "
         "long as the project requires them.")


def references(doc):
    heading(doc, "XIII. REFERENCES", 1)
    refs = [
        ("Bwandowando. (2025). ", "Philippine cities Food Panda resto reviews ", "[Data set]. Kaggle. "
         "https://www.kaggle.com/datasets/bwandowando/food-panda-restaurant-reviews"),
        ("Harris, C. R., Millman, K. J., van der Walt, S. J., Gommers, R., Virtanen, P., "
         "Cournapeau, D., Wieser, E., Taylor, J., Berg, S., Smith, N. J., Kern, R., Picus, M., "
         "Hoyer, S., van Kerkwijk, M. H., Brett, M., Haldane, A., del R\u00edo, J. F., Wiebe, M., "
         "Peterson, P., \u2026 Oliphant, T. E. (2020). ", "Array programming with NumPy. ",
         "Nature, 585(7825), 357\u2013362. https://doi.org/10.1038/s41586-020-2649-2"),
        ("Hunter, J. D. (2007). ", "Matplotlib: A 2D graphics environment. ",
         "Computing in Science & Engineering, 9(3), 90\u201395. "
         "https://doi.org/10.1109/MCSE.2007.55"),
        ("Hutto, C. J., & Gilbert, E. (2014). ", "VADER: A parsimonious rule-based model for "
         "sentiment analysis of social media text. ",
         "Proceedings of the Eighth International AAAI Conference on Weblogs and Social Media, "
         "216\u2013225. https://doi.org/10.1609/icwsm.v8i1.14550"),
        ("Liu, B. (2012). ", "Sentiment analysis and opinion mining. ",
         "Synthesis Lectures on Human Language Technologies, 5(1), 1\u2013167. "
         "https://doi.org/10.2200/S00416ED1V01Y201204HLT016"),
        ("Matlatipov, S., Rahimboeva, H., Rajabov, J., & Kuriyozov, E. (2022). ",
         "Uzbek sentiment analysis based on local restaurant reviews. ",
         "arXiv. https://arxiv.org/abs/2205.15930"),
        ("McKinney, W. (2010). ", "Data structures for statistical computing in Python. ",
         "Proceedings of the 9th Python in Science Conference, 56\u201361. "
         "https://doi.org/10.25080/Majora-92bf1922-00a"),
        ("Nielsen, F. \u00c5. (2011). ", "A new ANEW: Evaluation of a word list for sentiment "
         "analysis in microblogs. ", "arXiv. https://arxiv.org/abs/1103.2903"),
        ("Ojo, O. E., Gelbukh, A., Calvo, H., & Adebanji, O. O. (2021). ",
         "Performance study of n-grams in the analysis of sentiments. ",
         "ResearchGate. https://www.researchgate.net/publication/356618600"),
        ("Pang, B., & Lee, L. (2008). ", "Opinion mining and sentiment analysis. ",
         "Foundations and Trends in Information Retrieval, 2(1\u20132), 1\u2013135. "
         "https://doi.org/10.1561/1500000011"),
        ("Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., "
         "Blondel, M., Prettenhofer, P., Weiss, R., Dubourg, V., Vanderplas, J., Passos, A., "
         "Cournapeau, D., Brucher, M., Perrot, M., & Duchesnay, E. (2011). ",
         "Scikit-learn: Machine learning in Python. ",
         "Journal of Machine Learning Research, 12, 2825\u20132830."),
        ("Purbaya, M. E., Rakhmadani, D. P., Arum, M. P., & Nasifah, L. Z. (2023). ",
         "Implementation of n-gram methodology to analyze sentiment reviews for Indonesian chips "
         "purchases in Shopee e-marketplace. ",
         "ResearchGate. https://www.researchgate.net/publication/371281311"),
        ("Srivastava, R., Bharti, P. K., & Verma, P. (2022). ",
         "Comparative analysis of lexicon and machine learning approach for sentiment analysis. ",
         "International Journal of Advanced Computer Science and Applications, 13(3), "
         "148\u2013155. https://thesai.org/Publications/ViewPaper?Volume=13&Issue=3&Code=IJACSA"
         "&SerialNo=12"),
        ("Streamlit. (2024). ", "Streamlit documentation. ", "https://docs.streamlit.io"),
        ("Wirth, R., & Hipp, J. (2000). ", "CRISP-DM: Towards a standard process model for data "
         "mining. ", "Proceedings of the 4th International Conference on the Practical "
         "Application of Knowledge Discovery and Data Mining, 29\u201339."),
    ]
    for parts in refs:
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.left_indent = Inches(0.5)
        pf.first_line_indent = Inches(-0.5)
        pf.line_spacing = 1.5
        pf.space_after = Pt(0)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        for i, text in enumerate(parts):
            run = p.add_run(text)
            if i == 1:
                run.italic = True


def appendices(doc, d, fig):
    heading(doc, "XIV. APPENDICES", 1)

    heading(doc, "Appendix A. Dataset Schema", 2)
    para(doc,
         "The corpus file is the contract between the preparation stage and every later stage. "
         "Table 17 lists its columns and the meaning of each one after preparation.")
    add_table(
        doc,
        ["Column", "Type", "Description"],
        [
            ["uuid", "string", "Anonymized review identifier retained for de-duplication and traceability."],
            ["StoreId", "string", "Platform store identifier used to join reviews to restaurants."],
            ["Brand", "string", "Brand name; always Jollibee after filtering."],
            ["Branch", "string", "Human-readable branch name."],
            ["CompleteStoreName", "string", "Full store label as published on the platform."],
            ["City", "string", "City and province string used for location context."],
            ["FoodType", "string", "Cuisine or food category reported by the platform."],
            ["review_date", "datetime", "UTC-normalized creation timestamp of the review."],
            ["text_raw", "text", "Original review text."],
            ["text_clean", "text", "Lowercased, URL-stripped, repeat-collapsed text."],
            ["text_key", "string", "Aggressively normalized key used for grouping identical texts."],
            ["word_count", "integer", "Number of tokens after cleaning."],
            ["is_short", "boolean", "True when word_count is below three."],
            ["rating", "integer", "Star rating from one to five."],
            ["sentiment", "category", "Derived proxy label: Negative, Neutral, or Positive."],
            ["rider_rating", "float", "Rider score when present."],
            ["rider_blamed", "boolean", "True when the rider score is two or below."],
            ["branch_attributable", "boolean", "True when the complaint is not blamed on the rider."],
            ["branch_usable", "boolean", "True when the branch has at least 30 reviews."],
        ],
        widths=[1.55, 0.95, 3.5],
        caption="Columns of the Prepared Review Corpus",
        font_size=8.2,
    )

    heading(doc, "Appendix B. Preprocessing Code", 2)
    para(doc,
         "The following excerpt is the core of the shared text-preparation module. The complete "
         "module also defines the Tagalog and Bisaya stopword lists and the emoji ranges.")
    code_block(doc,
               "NEGATIONS = frozenset({\n"
               "    \"not\", \"no\", \"never\", \"nothing\", \"without\",\n"
               "    \"hindi\", \"di\", \"wala\", \"walang\", \"huwag\", \"wag\",\n"
               "    \"dili\", \"way\", \"wa\", \"walay\", \"hnd\", \"wla\",\n"
               "})\n"
               "STOPWORDS = frozenset(\n"
               "    (set(ENGLISH_STOP_WORDS) | TAGALOG_STOPWORDS | BISAYA_STOPWORDS)\n"
               "    - NEGATIONS\n"
               ")\n\n"
               "def normalize(text):\n"
               "    text = str(text).lower()\n"
               "    text = _URL_RE.sub(\" \", text)\n"
               "    text = _REPEAT_RE.sub(r\"\\1\\1\", text)   # soooo -> soo\n"
               "    return text\n\n"
               "def tokenize(text):\n"
               "    text = _APOS_RE.sub(\"\", text)          # didn't -> didnt\n"
               "    text = _EMOJI_MODIFIERS_RE.sub(\"\", text)\n"
               "    return [t for t in _TOKEN_RE.findall(text)\n"
               "            if t not in STOPWORDS]",
               size=8.0)
    para(doc,
         "The vectorizer is constructed with this tokenizer, so the same function is applied "
         "during training, during cross-validation, and during inference. The negation set is "
         "subtracted from the stopword union rather than added to it, which is the detail that "
         "preserves phrases such as \u201cnot good\u201d and \u201cwalang gravy\u201d.")

    heading(doc, "Appendix C. Selected Model Configuration", 2)
    para(doc,
         "The configuration record written by the training stage contains the identity of the "
         "selected model and enough information to reconstruct it. The values below correspond "
         "to the reported run.")
    code_block(doc,
               "{\n"
               "  \"config\": \"TfidfVectorizer (1, 3) + LogisticRegression\",\n"
               "  \"vectorizer\": \"TfidfVectorizer\",\n"
               "  \"ngram_range\": \"(1, 3)\",\n"
               "  \"model\": \"LogisticRegression\",\n"
               "  \"class_weight\": \"balanced\",\n"
               "  \"C\": 1.0,\n"
               "  \"max_iter\": 2000,\n"
               "  \"cv_macro_f1_mean\": 0.6185,\n"
               "  \"cv_macro_f1_std\": 0.0139,\n"
               "  \"cv_accuracy_mean\": 0.7532,\n"
               "  \"test_accuracy\": 0.7536,\n"
               "  \"test_macro_f1\": 0.6130\n"
               "}",
               size=8.6)
    para(doc,
         "The model artifact is the fitted pipeline itself. Loading it requires the "
         "text-preparation module to be importable, because the vectorizer stores the tokenizer "
         "by reference; this is why the module is kept separate instead of being defined inside "
         "a script.")

    heading(doc, "Appendix D. Artifact Inventory", 2)
    para(doc,
         "Table 18 lists the files produced by a complete run. The row counts are the values "
         "observed in the reported run and serve as a quick integrity check.")
    add_table(
        doc,
        ["Artifact", "Contents", "Size"],
        [
            ["jollibee_all.csv", "Prepared review corpus", "6,287 rows"],
            ["jollibee_complaints.csv", "Negative, branch-attributable complaint corpus", "2,648 rows"],
            ["jollibee_branch_summary.csv", "Branch counts, negative share, mean rating, usability", "35 rows"],
            ["label_check_sample_labeled.csv", "Balanced audit sample with manual labels", "99 rows"],
            ["jollibee_train.csv / jollibee_test.csv", "Grouped stratified split", "5,029 / 1,258 rows"],
            ["cv_results.csv", "Cross-validation results for 29 configurations", "29 rows"],
            ["best_model.joblib", "Fitted vectorizer and classifier", "binary artifact"],
            ["best_config.json", "Selected configuration and CV scores", "JSON object"],
            ["predictions_test.csv", "Test predictions with true labels", "1,258 rows"],
            ["test_metrics.json", "Accuracy, macro-F1, report, confusion matrix, diagnostics", "JSON object"],
            ["complaint_terms_chain.csv", "Top 50 chain-level complaint terms", "50 rows"],
            ["complaint_terms_branch.csv", "Top terms per branch", "variable"],
            ["complaint_themes_branch.csv", "Branch-by-theme rates, chain rate, and lift", "288 rows"],
            ["branch_priorities.csv", "Top two issues per branch by lift", "32 rows"],
        ],
        widths=[2.15, 2.85, 0.95],
        caption="Artifacts Produced by a Complete Pipeline Run",
        font_size=8.3,
    )

    heading(doc, "Appendix E. Sample Audit Records", 2)
    para(doc,
         "Table 19 shows six records from the 99-review audit sample, with the review text "
         "truncated for display. The full file retains the complete text. The pattern that "
         "dominates the audit is visible here: three-star reviews frequently describe concrete "
         "complaints and were labelled Negative by the human reader.")
    sample = d["labeled"].head(6)
    rows = []
    for _, r in sample.iterrows():
        text = str(r["text_clean"])
        if len(text) > 95:
            cut = text[:95]
            space = cut.rfind(" ")
            text = (cut[:space] if space > 40 else cut) + "\u2026"
        rows.append([str(r["uuid"])[:8], str(r["Branch"]), text, str(int(r["rating"])),
                     str(r["manual_label"])])
    add_table(
        doc,
        ["ID", "Branch", "Review text (truncated)", "Stars", "Manual"],
        rows,
        widths=[0.55, 1.4, 2.75, 0.45, 0.75],
        caption="Sample Records from the Proxy-Label Audit",
        font_size=7.8,
        center_cols=[3, 4],
        note="IDs are truncated to eight characters. The manual label was assigned from the text "
             "only, without seeing the star rating.",
    )

    heading(doc, "Appendix F. Full Branch Priority Table", 2)
    para(doc,
         "Table 20 reproduces the complete branch priority output for the 32 usable branches. "
         "Rows are ordered by the lift of the first priority issue. A dash indicates that the "
         "branch had no second theme meeting the minimum hit requirement.")
    rows = []
    for _, r in d["priorities"].iterrows():
        second = (f"{r['top_issue_2']} ({r['top_issue_2_rate']:.0%}, "
                  f"\u00d7{r['top_issue_2_lift']:.2f})"
                  if r["top_issue_2_lift"] == r["top_issue_2_lift"] else "\u2014")
        rows.append([
            str(r["Branch"]),
            str(r["City"]),
            str(int(r["n_complaints"])),
            f"{r['top_issue_1']} ({r['top_issue_1_rate']:.0%}, \u00d7{r['top_issue_1_lift']:.2f})",
            second,
        ])
    add_table(
        doc,
        ["Branch", "City", "n", "Priority issue 1 (rate, lift)", "Priority issue 2 (rate, lift)"],
        rows,
        widths=[1.45, 1.25, 0.4, 1.55, 1.35],
        caption="Complete Branch Priority Table for the 32 Usable Branches",
        font_size=7.4,
        center_cols=[2],
        note="n = number of branch-attributable negative reviews. Lift is the branch theme rate "
             "divided by the chain theme rate; a value above 1.0 means the theme is more "
             "concentrated at that branch than across the chain.",
    )

    heading(doc, "Appendix G. Verification Run Output", 2)
    para(doc,
         "The excerpts below are taken from the console output of the verification run that "
         "produced every artifact used in this document. Prompts, blank lines, and repeated "
         "progress lines have been removed and some columns have been reflowed to fit the page; "
         "no value has been changed. The full log is retained with the project files.")
    code_block(doc,
               "STEP 1  Inspect the raw tables\n"
               "ph_reviews_2025.csv    rows 212,005   cols 13\n"
               "ph_restos_2025.csv     rows  12,409   cols  6\n"
               "restos.csv             rows     819   cols  8\n"
               "\n"
               "STEP 2  Build the dataset\n"
               "Jollibee reviews matched (join on StoreId)          6,491\n"
               "dropped: empty review text                              1\n"
               "dropped: Bisaya language scope (2.6%)                 168\n"
               "dropped: repeated long texts treated as spam           35\n"
               "final modelling corpus                              6,287\n"
               "branches matched 35 | usable (>= 30 reviews) 32\n"
               "Negative 3,060 (48.7%) | Neutral 616 (9.8%) | Positive 2,611 (41.5%)\n"
               "\n"
               "STEP 3  Split\n"
               "Pool 6,287 -> train 5,029 | test 1,258\n"
               "stratified by sentiment, grouped by identical text, seed 42\n"
               "Texts shared between train and test: 0",
               size=7.6)
    code_block(doc,
               "STEP 4  Cross-validation (5 folds, grouped)\n"
               "TfidfVectorizer (1, 3) + LogisticRegression\n"
               "    macro-F1 0.619 +/- 0.014   (rank 1 of 29)\n"
               "Word+Char TF-IDF + LinearSVC                  macro-F1 0.618 +/- 0.020\n"
               "TfidfVectorizer (1, 1) + LinearSVC            macro-F1 0.614 +/- 0.023\n"
               "TfidfVectorizer (3, 3) + MultinomialNB        macro-F1 0.263 +/- 0.007\n"
               "Majority class (baseline)                     macro-F1 0.218 +/- 0.000\n"
               "AFINN lexicon (baseline)                      macro-F1 0.435 +/- 0.013\n"
               "\n"
               "STEP 5  Held-out test (1,258 reviews, scored once)\n"
               "Model: TfidfVectorizer (1, 3) + LogisticRegression\n"
               "Test accuracy 75.4%   Test macro-F1 0.613   Majority baseline 48.6%\n"
               "\n"
               "              precision   recall  f1-score   support\n"
               "Negative          0.766    0.814     0.789       612\n"
               "Neutral           0.167    0.202     0.182       124\n"
               "Positive          0.928    0.814     0.867       522\n"
               "\n"
               "Confusion matrix (rows = actual, columns = predicted)\n"
               "                pred Neg   pred Neu   pred Pos\n"
               "actual Neg            498         94         20\n"
               "actual Neu             86         25         13\n"
               "actual Pos             66         31        425\n"
               "\n"
               "Short reviews (<3 words): 87.5% accuracy on 232\n"
               "Longer reviews:           72.6% accuracy on 1,026\n"
               "Test texts also in train: 0",
               size=7.6)
    code_block(doc,
               "STEP 6  Complaint extraction (2,648 reviews, 32 branches)\n"
               "rank  term        reviews\n"
               "   1  chicken         482\n"
               "   2  gravy           266\n"
               "   3  fries           259\n"
               "   4  kulang          179\n"
               "   5  burger          151\n"
               "\n"
               "theme            share of complaints   reviews\n"
               "Missing item                    36.9%       977\n"
               "Wrong order                     21.8%       578\n"
               "Late delivery                   14.1%       373\n"
               "Small portion                    8.2%       218\n"
               "Food quality                     7.6%       202\n"
               "Staff and service                5.1%       136\n"
               "Packaging                        4.3%       114\n"
               "Cold food                        3.2%        86\n"
               "Hygiene                          0.3%         9\n"
               "\n"
               "Branches with a notable issue (lift > 1.3, >= 3 complaints): 26 of 32",
               size=7.6)
