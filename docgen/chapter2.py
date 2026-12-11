"""Sections V to VII: Conceptual Framework, Methodology, System Design."""
from docx.enum.text import WD_ALIGN_PARAGRAPH

from .setup import (add_figure, add_table, bullets, code_block, heading, lead_para,
                     numbered, para, rich_para)


def conceptual(doc, d, fig):
    heading(doc, "V. CONCEPTUAL FRAMEWORK", 1)
    para(doc,
         "The study uses the Input\u2013Process\u2013Output (IPO) model as its conceptual "
         "framework. The IPO model is appropriate for a data analytics project because it "
         "separates the raw material, the transformation logic, and the decision-facing "
         "results, which makes it possible to audit each stage independently. It also maps "
         "cleanly onto the Data\u2013Information\u2013Knowledge\u2013Action hierarchy: raw "
         "reviews are data, classified reviews and ranked complaints are information, branch "
         "priorities are knowledge, and the corrective actions taken by management are the "
         "action component. Figure 1 presents the framework.")
    add_figure(doc, fig["ipo"], 5.9,
               "Input\u2013Process\u2013Output Framework of ReviewLens")

    lead_para(doc, "Input. ",
              "The input is the publicly available Kaggle food-delivery review dataset for the "
              "Philippines, joined to the companion restaurant table and filtered to Jollibee. "
              "Each record contributes the review text (English, Tagalog, or Taglish), the star "
              "rating, the branch and city tags, the date posted, and the rider score. The raw "
              "tables contain 212,005 reviews and 12,409 store records; after filtering and "
              "cleaning, the working input is 6,287 reviews from 35 branches.")
    lead_para(doc, "Process. ",
              "The process stage has four parts. Preparation filters the brand, scopes the "
              "language, removes long duplicate texts, flags short and rider-blamed reviews, "
              "and converts star ratings into three proxy classes. Representation normalizes "
              "and tokenizes the text and converts it into Count or TF-IDF features over four "
              "n-gram ranges. Learning trains and cross-validates 29 configurations, selects "
              "the best one inside a pre-specified grid, and scores it once on the held-out "
              "test set. Extraction applies n-gram frequency counting and regex theme tagging "
              "to the negative reviews and computes branch-level rates and lift.")
    lead_para(doc, "Output. ",
              "The output is a set of decision-facing artifacts: a sentiment label for every "
              "review, the sentiment composition of each branch, a ranked list of complaint "
              "terms and phrases, nine complaint themes with branch-level lift, the top two "
              "priority issues per branch, the full vectorizer-by-model comparison, and the "
              "confusion matrix of the selected model. These artifacts are designed to be read "
              "by a branch manager or an operations analyst rather than by a data scientist.")
    lead_para(doc, "Feedback. ",
              "The framework is not a one-way pipeline. Insights from the branch priorities "
              "inform corrective action, and the effect of that action appears in the next "
              "batch of reviews, which re-enters the system as fresh input. This feedback loop "
              "is what turns a one-off analysis into a monitoring capability, and it is the "
              "reason the pipeline is built from repeatable scripts rather than from a single "
              "exploratory notebook.")


def methodology(doc, d):
    heading(doc, "VI. METHODOLOGY", 1)
    para(doc,
         "The study is quantitative and experimental in design. It follows the CRISP-DM "
         "sequence of business understanding, data understanding, data preparation, modelling, "
         "evaluation, and deployment (Wirth & Hipp, 2000), implemented as six numbered scripts "
         "plus shared configuration and text-preparation modules. Every table and figure in "
         "this document is produced from the artifacts those scripts write, so the reported "
         "numbers can be regenerated from the raw data.")

    heading(doc, "6.1 Research Design", 2)
    para(doc,
         "The design has three strands. The first is descriptive: it characterizes the corpus, "
         "the class distribution, the branch coverage, and the language mix. The second is "
         "comparative and experimental: it holds the data and the evaluation protocol constant "
         "while varying the vectorizer, the n-gram range, and the classifier, and it ranks the "
         "resulting configurations by cross-validated macro-F1. The third is evaluative and "
         "applied: it audits the quality of the proxy labels, examines where the selected model "
         "fails, and converts its predictions into branch-level complaint priorities.")
    para(doc,
         "The experiment is deliberately factorial within a bounded grid. Two vectorizers, four "
         "n-gram ranges, and three classifiers produce 24 combinations. Three additional "
         "word-plus-character TF-IDF combinations test whether subword features help, and two "
         "baselines (majority class and AFINN) anchor the scale. All 29 configurations are "
         "evaluated on exactly the same folds, which makes their scores directly comparable.")

    heading(doc, "6.2 Data Source and Collection", 2)
    para(doc,
         "The data come from the publicly available Kaggle dataset Philippine Cities Food Panda "
         "Resto Reviews. The release contains three tables: 212,005 review records with 13 "
         "columns, 12,409 restaurant records with six columns, and an 819-row reference table of "
         "restaurants. Reviews are joined to restaurants on the store identifier, and the brand "
         "column is used to isolate Jollibee. The join yields 6,491 Jollibee reviews, one of "
         "which has an empty text field and is dropped, leaving 6,490 candidate records.")
    para(doc,
         "The review table supplies the free text, the star rating, the rider score, the store "
         "identifier, and the creation timestamp. The restaurant table supplies the branch name "
         "and the city. No additional scraping is performed, no customer identity is retained, "
         "and no attempt is made to contact reviewers. Table 2 summarizes the fields that matter "
         "for the analysis and the role each one plays.")

    add_table(
        doc,
        ["Field", "Type", "Role in the analysis"],
        [
            ["Review text", "Unstructured text",
             "Source of all features; normalized and tokenized before vectorization."],
            ["Star rating (1\u20135)", "Ordinal, integer",
             "Converted into the three proxy labels; never used as a model feature."],
            ["Branch name", "Categorical",
             "Grouping key for branch summaries, theme rates, and priority rankings."],
            ["City", "Categorical",
             "Context for language scoping and for reporting branch locations."],
            ["Date posted", "Datetime",
             "Defines the observation window and supports time-based filtering."],
            ["Rider score", "Ordinal, integer",
             "Used to flag rider-blamed reviews so that complaints remain branch-attributable."],
            ["Normalized text", "Derived text",
             "Lowercased, URL-stripped, repeat-collapsed text used by the tokenizer."],
            ["Word count and short flag", "Derived numeric and boolean",
             "Identifies reviews with fewer than three words for separate accuracy reporting."],
            ["Sentiment label", "Derived categorical",
             "Negative, Neutral, or Positive; the target variable of the classifier."],
            ["Usable-branch flag", "Derived boolean",
             "Marks branches with at least 30 reviews as eligible for complaint prioritization."],
        ],
        widths=[1.45, 1.55, 3.0],
        caption="Data Fields Used in the Analysis and Their Role",
        font_size=8.8,
    )

    heading(doc, "6.3 Data Preparation", 2)
    para(doc,
         "Preparation is where most of the analytical judgment is applied, because the choices "
         "made here determine what the models can learn. The sequence is fixed and documented "
         "so that the corpus can be rebuilt exactly.")
    heading(doc, "6.3.1 Brand Filtering and Language Scope", 3)
    para(doc,
         "The brand filter keeps only stores whose brand is Jollibee, which yields 6,491 "
         "reviews across 35 stores. A language scope is then applied: the study covers English, "
         "Tagalog, and Taglish, and reviews containing a Bisaya marker from a curated list are "
         "removed. The list was deliberately restricted to words that are unambiguously Bisaya; "
         "ambiguous forms such as \u201cakong\u201d, \u201cnako\u201d, and \u201cmaayo\u201d were "
         "removed because they also occur in Tagalog. "
         "The filter removes 168 reviews, or 2.6% of the 6,490 non-empty records, concentrated "
         "in Cebu City (57), Lapu-lapu City (48), Davao City (35), Ormoc (16), Valencia (9), and "
         "Koronadal (3). The exclusion is declared rather than hidden because a model trained on "
         "Bisaya markers would produce vocabulary that the declared scope does not cover.")
    heading(doc, "6.3.2 Proxy Sentiment Labels", 3)
    para(doc,
         "Because the dataset contains no human sentiment annotation, star ratings are converted "
         "into three classes: one and two stars become Negative, three stars become Neutral, and "
         "four and five stars become Positive. The rule is simple, reproducible, and consistent "
         "with common practice in review mining, but it is a proxy. A customer may award three "
         "stars while writing a complaint, or five stars while mentioning a missing item. "
         "The Proxy-Label Audit subsection describes the manual audit that quantifies this "
         "noise, and Results and Discussion reports its results.")
    heading(doc, "6.3.3 Duplicates, Spam, and Short Reviews", 3)
    para(doc,
         "Identical texts are handled in two different ways depending on length. When a "
         "normalized text of four or more words appears more than once, the later copies are "
         "treated as copy-paste spam and removed; this eliminates 35 records. Short texts such "
         "as \u201cgood\u201d, \u201cmasarap\u201d, or \u201cno gravy\u201d are kept, because "
         "different customers can independently write the same two-word opinion, and deleting "
         "them would bias the corpus toward long reviews. Instead, all reviews sharing the same "
         "normalized text are assigned to the same side of the train-test split, so no review "
         "is ever seen word-for-word during training and then tested again.")
    para(doc,
         "Reviews with fewer than three words are flagged rather than removed. They account for "
         "1,129 reviews, or 18.0% of the final corpus, and they are the main reason overall "
         "accuracy should be read alongside the length-based breakdown in Results and "
         "Discussion. Short reviews are also where emoji carry most of the sentiment, which is "
         "why the tokenizer keeps emoji as tokens instead of stripping them.")
    heading(doc, "6.3.4 Rider Attribution and Branch Viability", 3)
    para(doc,
         "Delivery reviews sometimes reflect the rider's behavior rather than the store's. The "
         "rider score is binary in practice (one or five), so reviews with a rider score of two "
         "or below are flagged as rider-blamed; 458 reviews meet this condition. Those reviews "
         "remain in the sentiment classification corpus, because the customer's tone is still "
         "real, but they are excluded from the complaint corpus so that branch priorities are "
         "not distorted by delivery failures the branch cannot control.")
    para(doc,
         "Branch viability is defined by volume. Branches with at least 30 reviews are marked "
         "usable and are eligible for complaint prioritization; smaller branches are reported in "
         "the summary table but not ranked. Of the 35 branches, 32 are usable. The three "
         "excluded branches have 14, 5, and 3 reviews respectively, which is too few for a "
         "stable theme rate. Applying the same threshold to the complaint corpus produces 2,648 "
         "negative, branch-attributable reviews from usable branches.")
    para(doc,
         "The preparation funnel therefore runs from 6,491 matched reviews to 6,490 non-empty "
         "records, 6,322 after language scoping, and 6,287 after spam removal. Figure 3 shows "
         "the same sequence visually, and Figure 4 shows the resulting class composition.")

    heading(doc, "6.4 Text Preprocessing", 2)
    para(doc,
         "Preprocessing is implemented in a shared module so that the exact same function is "
         "used during training, during cross-validation, and when the saved model is loaded for "
         "inference. This matters because scikit-learn pipelines store a reference to the "
         "tokenizer; a function defined inside a script would not be importable when the model "
         "artifact is loaded elsewhere.")
    para(doc,
         "Normalization lowercases the text, removes URLs, and collapses runs of three or more "
         "identical characters to two, so that \u201csoooo good\u201d becomes \u201csoo "
         "good\u201d without destroying genuine double letters. Apostrophes are removed so that "
         "\u201cdidn't\u201d becomes the single token \u201cdidnt\u201d, which survives as a "
         "negation instead of being split into \u201cdidn\u201d and \u201ct\u201d. Emoji "
         "modifiers, variation selectors, and zero-width joiners are stripped so that the same "
         "emoji with different skin tones maps to one token.")
    para(doc,
         "Tokenization uses a regular expression that matches lowercase alphanumeric words "
         "(including \u00f1) and emoji, so emoji become standalone tokens. Stopwords are the "
         "union of scikit-learn's English list, a curated Tagalog list, and a curated Bisaya "
         "list, minus a negation set that includes \u201cnot\u201d, \u201cno\u201d, "
         "\u201cnever\u201d, \u201chindi\u201d, \u201cdi\u201d, \u201cwalang\u201d, "
         "\u201cwala\u201d, \u201cwag\u201d, \u201cdili\u201d, and common misspellings such as "
         "\u201chnd\u201d and \u201cwla\u201d. No stemming is applied: Porter-style rules are "
         "designed for English and would mangle Tagalog affixes such as na-, ma-, and pag-, "
         "merging unrelated words. The trade-off is a larger vocabulary, which is acceptable "
         "because the classifiers are linear and the corpus is small.")

    heading(doc, "6.5 Feature Representation", 2)
    para(doc,
         "Two bag-of-words representations are compared. Count vectorization represents a review "
         "by raw term frequencies. TF-IDF starts from those counts and multiplies each term by "
         "its inverse document frequency, so that distinctive terms such as \u201cundercooked\u201d "
         "or \u201ckulang\u201d carry more weight than terms that appear in almost every review. "
         "Both vectorizers use the custom preprocessor and tokenizer described above, with "
         "lowercasing disabled because normalization already handles it, and with default "
         "document-frequency settings inside the main grid.")
    para(doc,
         "Four n-gram ranges are tested: unigrams (1,1), bigrams (2,2), trigrams (3,3), and the "
         "combined range (1,3). The pure bigram and trigram ranges are included even though the "
         "literature suggests they will underperform, because reporting only the winner would "
         "hide the size of the penalty and would make the grid look like a search for a "
         "predetermined answer.")
    para(doc,
         "The additional experiment uses a feature union of word-level TF-IDF over (1,2) with a "
         "minimum document frequency of 2 and character-level TF-IDF over (3,5) with "
         "\u201cchar_wb\u201d boundaries and a minimum document frequency of 3. Both components "
         "use sublinear term frequency. Character n-grams can capture spelling variants such as "
         "\u201ckulang\u201d versus \u201ckulng\u201d, which word-level features treat as "
         "unrelated. This configuration is reported but is not eligible to become the selected "
         "model, because the pre-specified grid in the project proposal did not include it.")

    heading(doc, "6.6 Model Training and Selection", 2)
    para(doc,
         "Three classifiers are trained on every representation: Multinomial Naive Bayes, "
         "Logistic Regression, and Linear Support Vector Classification, all implemented in "
         "scikit-learn (Pedregosa et al., 2011). Naive Bayes is the "
         "standard fast baseline for text; Logistic Regression provides calibrated decision "
         "scores and interpretable coefficients; Linear SVM finds a maximum-margin boundary and "
         "is known to work well with high-dimensional sparse features. The two linear models use "
         "balanced class weights so that the small Neutral class is not ignored during "
         "optimization. Table 3 lists the exact settings.")
    add_table(
        doc,
        ["Component", "Settings", "Purpose"],
        [
            ["Count and TF-IDF vectorizers",
             "Custom normalizer and tokenizer; lowercase off; token pattern off; n-gram ranges "
             "(1,1), (2,2), (3,3), and (1,3); default minimum document frequency",
             "Compares raw frequency against inverse-document-frequency weighting across four "
             "context windows."],
            ["Multinomial Naive Bayes", "\u03b1 = 1.0 (Laplace smoothing)",
             "Fast probabilistic baseline for sparse term counts."],
            ["Logistic Regression",
             "C = 1.0; max_iter = 2000; class_weight = balanced; random_state = 42",
             "Linear model with interpretable weights and balanced class priors."],
            ["Linear SVC",
             "C = 1.0; class_weight = balanced; random_state = 42",
             "Maximum-margin linear classifier suited to high-dimensional text."],
            ["Word plus character TF-IDF",
             "Word (1,2), min_df = 2; char_wb (3,5), min_df = 3; sublinear term frequency",
             "Extra experiment that tests subword robustness to spelling variants."],
            ["Cross-validation",
             "StratifiedGroupKFold, 5 folds, shuffled, random_state = 42, groups = normalized "
             "text",
             "Estimates generalization while keeping identical texts on one side of each fold."],
            ["Model selection",
             "Highest mean macro-F1 inside the 24-configuration grid",
             "Pre-specified rule that prevents choosing a model after seeing test results."],
        ],
        widths=[1.4, 2.75, 1.85],
        caption="Configuration Grid, Hyperparameters, and Selection Rule",
        font_size=8.6,
    )
    para(doc,
         "Cross-validation uses five stratified folds grouped by the normalized review text. "
         "Grouping ensures that a review text appearing many times in the corpus is never split "
         "across folds, which would otherwise let the model memorize a phrase and inflate the "
         "score. Vectorization is part of the pipeline, so it is fitted inside each training "
         "fold and never sees the validation fold during fitting. The reported score for each "
         "configuration is the mean and standard deviation of macro-F1 across the five folds, "
         "with macro precision, macro recall, accuracy, and per-class F1 recorded alongside it.")
    para(doc,
         "After cross-validation, the highest mean macro-F1 inside the pre-specified grid is "
         "refitted on the full training set and saved. The held-out test set is not used for "
         "selection and is scored exactly once. This separation is the reason the reported test "
         "score can be treated as an honest estimate rather than an optimistic one.")

    heading(doc, "6.7 Baselines", 2)
    para(doc,
         "Two baselines bound the interpretation. The majority-class baseline always predicts "
         "Negative, the largest class; on the test set it reaches 48.6% accuracy but a macro-F1 "
         "of only 0.218, because it never identifies Neutral or Positive reviews. The AFINN "
         "baseline sums the AFINN scores of the words in each review and predicts Positive for a "
         "positive sum, Negative for a negative sum, and Neutral for a sum of zero. AFINN is an "
         "English lexicon, so Tagalog and Taglish sentiment words are invisible to it; 2,521 of "
         "the 5,029 training reviews score exactly zero, and 2,460 contain no AFINN word at all. "
         "The baseline is included precisely to make that limitation visible.")

    heading(doc, "6.8 Complaint Extraction", 2)
    para(doc,
         "Complaint extraction operates on the complaint corpus of 2,648 negative, "
         "branch-attributable reviews from usable branches. It has two levels. The term level "
         "counts unigrams, bigrams, and trigrams with a Count vectorizer using the (1,3) range "
         "and a minimum document frequency of 3, ranks terms by the number of reviews that "
         "contain them, and keeps the top 50 chain-wide and the top 15 per branch. The theme "
         "level applies nine regular-expression categories to every complaint: missing item, "
         "wrong order, late delivery, cold food, food quality, small portion, staff and service, "
         "packaging, and hygiene. Each category contains the English and Tagalog patterns that "
         "customers actually use, including item names for the missing-item patterns and "
         "texture or doneness words for the food-quality patterns.")
    para(doc,
         "A review may match several themes, so theme tagging is multi-label. For each branch "
         "and theme, the rate is the number of matching complaints divided by the branch's "
         "complaint count, and lift is that rate divided by the chain rate for the same theme. A "
         "theme is flagged as notable when its lift exceeds 1.3 and it has at least three "
         "matching complaints at the branch, which prevents a single review from creating a "
         "dramatic-looking ratio. Each branch's top two themes by lift become its priority "
         "issues. Because lift is relative, small branches with concentrated problems can rank "
         "alongside large ones.")

    heading(doc, "6.9 Proxy-Label Audit", 2)
    para(doc,
         "The star-based labels are audited with a manual check. A sample of 99 reviews is drawn "
         "with an equal share from each star-based class, so that the small Neutral class is "
         "represented as strongly as the others. The labeler reads only the review text, without "
         "seeing the star rating, and assigns Negative, Neutral, or Positive. Agreement and "
         "Cohen's kappa are then computed between the manual label and the star label, and a "
         "confusion table shows which classes are confused. The sample is deliberately balanced "
         "rather than random, so the agreement rate describes the audit sample and not the "
         "corpus prevalence.")

    heading(doc, "6.10 Development Approach and Tools", 2)
    para(doc,
         "The implementation is organized as a reproducible scripted pipeline rather than a "
         "notebook. Shared constants live in a configuration module, shared text functions live "
         "in a text-preparation module, and each analytical stage is a numbered script that "
         "reads a named input and writes a named artifact. A single-file pipeline reproduces the "
         "same stages end to end for demonstration purposes. All randomness is seeded with 42, "
         "and the environment is a local Python 3.14 virtual environment with pinned "
         "scikit-learn, pandas (McKinney, 2010), NumPy (Harris et al., 2020), matplotlib "
         "(Hunter, 2007), joblib, and afinn. Table 5 in System Design and Implementation lists the "
         "stack, and Appendix B contains representative code.")
    para(doc,
         "The development approach is iterative in the CRISP-DM sense but fixed at evaluation "
         "time. Data preparation and error analysis were revisited several times, while the "
         "selection rule, the metric, and the test set were fixed before the final run. That "
         "combination, iteration where it is legitimate and pre-commitment where it is not, is "
         "what keeps the reported comparison credible.")

    heading(doc, "6.11 Evaluation Protocol", 2)
    para(doc,
         "Model evaluation uses five measures. Accuracy is the proportion of reviews classified "
         "correctly. Macro precision, macro recall, and macro F1 average the per-class values "
         "without weighting by class size, so each class contributes equally; macro-F1 is the "
         "primary criterion. Per-class F1 exposes whether a configuration is sacrificing the "
         "Neutral class to improve the others. The confusion matrix shows the direction of "
         "errors, and the comparison against the majority and AFINN baselines shows how much "
         "the trained models add.")
    para(doc,
         "Two diagnostic breakdowns support the main metrics. Accuracy is reported separately "
         "for short reviews (fewer than three words) and longer reviews, because short texts "
         "carry less context and are likely to behave differently. A seen-in-train check "
         "confirms that no test review appears word-for-word in the training set; for this run "
         "the count is zero, which validates the grouped split. Finally, the proxy-label audit "
         "described in the Proxy-Label Audit subsection supplies an upper bound on how well any model can agree with "
         "the intended construct, since even a perfect model can only reproduce the labels it "
         "was given.")


def design(doc, d, fig):
    heading(doc, "VII. SYSTEM DESIGN AND IMPLEMENTATION", 1)
    para(doc,
         "ReviewLens is designed as a batch analytics system with a thin presentation layer. "
         "The analytical work runs offline, writes inspectable artifacts, and produces the "
         "ranked tables that the dashboard displays. This separation is deliberate: it keeps "
         "the expensive computation out of the user interface, makes every result reproducible "
         "from a fixed input, and allows the presentation layer to be replaced without "
         "retraining the model. The dashboard reads a local MySQL database that is populated "
         "from those artifacts, so the interface never recomputes a metric.")

    heading(doc, "7.1 System Architecture and Data Flow", 2)
    para(doc,
         "Figure 2 shows the architecture. The flow begins with three raw CSV tables, passes "
         "through inspection, dataset construction, and splitting, continues into training and "
         "cross-validation, then into held-out evaluation and complaint extraction, and ends in "
         "the reporting artifacts, which are published to a MySQL database and read by the "
         "dashboard. Two shared modules cut across the stages: the configuration module holds "
         "every path, threshold, and hyperparameter, and the text-preparation module holds the "
         "normalizer and tokenizer that the saved model depends on.")
    add_figure(doc, fig["architecture"], 6.0,
               "ReviewLens System Architecture and Data Flow")
    para(doc,
         "Each stage communicates through files rather than through in-memory objects. Stage 02 "
         "writes the labelled corpus, the complaint corpus, and the branch summary. Stage 03 "
         "writes the training and test partitions. Stage 04 writes the cross-validation table, "
         "the serialized best model, and a small configuration record. Stage 05 writes "
         "predictions and a metrics file. Stage 06 writes the chain terms, branch terms, theme "
         "rates, and branch priorities. The contract between stages is the column schema of "
         "those files, which is documented in Appendix A. The practical benefit is that any "
         "stage can be re-run in isolation, and a failure is localized to the stage that "
         "produced the bad artifact.")

    heading(doc, "7.2 Module Decomposition", 2)
    para(doc,
         "Table 4 lists the modules, their responsibilities, and their principal outputs. The "
         "numbering reflects execution order and is also the order in which the artifacts should "
         "be inspected when validating a run.")
    add_table(
        doc,
        ["Module", "Responsibility", "Principal output"],
        [
            ["config.py", "Single source of truth for paths, thresholds, labels, n-gram ranges, "
             "hyperparameters, and the random seed.",
             "Imported constants used by every stage."],
            ["text_prep.py", "Normalization, emoji-aware tokenization, negation-preserving "
             "stopword removal.",
             "normalize() and tokenize() used by vectorizers and inference."],
            ["01_inspect_data.py", "Profiles the raw tables: shape, missing values, duplicates, "
             "rating distribution, language mix.",
             "Console profile of the raw data (no artifact)."],
            ["02_build_dataset.py", "Filters to Jollibee, labels from stars, drops Bisaya and "
             "long duplicates, sets flags, builds the complaint corpus.",
             "jollibee_all.csv, jollibee_complaints.csv, jollibee_branch_summary.csv."],
            ["02b_label_check.py", "Draws the balanced 99-review audit sample and, after "
             "labelling, reports agreement and kappa.",
             "label_check_sample_labeled.csv."],
            ["03_split.py", "Stratified 80/20 split grouped by normalized text.",
             "jollibee_train.csv, jollibee_test.csv."],
            ["04_train_experiments.py", "Runs the 29 configurations with grouped five-fold CV "
             "and refits the best grid model.",
             "cv_results.csv, best_model.joblib, best_config.json."],
            ["05_evaluate.py", "Scores the held-out test set once and records diagnostics.",
             "predictions_test.csv, test_metrics.json."],
            ["06_extract_complaints.py", "Counts n-grams, tags nine themes, computes branch "
             "rates and lift, and ranks priorities.",
             "complaint_terms_chain.csv, complaint_terms_branch.csv, "
             "complaint_themes_branch.csv, branch_priorities.csv."],
            ["sentiment_pipeline.py", "Runs stages 01 to 06 end to end for demonstration and "
             "verification.",
             "All of the above artifacts."],
        ],
        widths=[1.55, 2.55, 1.9],
        caption="Modules, Responsibilities, and Outputs",
        font_size=8.5,
    )

    heading(doc, "7.3 Artifact Schema and Reproducibility", 2)
    para(doc,
         "The corpus file is the central artifact. It contains an anonymized review identifier, "
         "the store identifier, the brand, the branch and city, the review date, the raw and "
         "normalized text, the normalized text key used for grouping, the word count, the short "
         "flag, the star rating, the derived sentiment label, the rider score, and the three "
         "boolean flags for rider blame, branch attribution, and branch viability. The "
         "complaint corpus is a filtered view of the same schema, and the branch summary "
         "aggregates it by branch.")
    para(doc,
         "The model artifact is a scikit-learn pipeline that bundles the selected vectorizer and "
         "classifier. The configuration record stores the selected configuration name, its "
         "vectorizer, n-gram range, and model, and the cross-validation score, so that a "
         "prediction file can always be traced back to the settings that produced it. "
         "Reproducibility rests on four controls: a single seed, a fixed split, vectorizers "
         "fitted inside folds, and a test set scored only once. Re-running the pipeline on the "
         "same input reproduces the same corpus counts and the same cross-validation table; "
         "minor floating-point differences may appear across library versions, which is why the "
         "environment is documented.")

    heading(doc, "7.4 Model Implementation", 2)
    para(doc,
         "The selected model is a pipeline of a TF-IDF vectorizer over unigram-to-trigram ranges "
         "and a Logistic Regression classifier with balanced class weights. Because the "
         "vectorizer stores the custom tokenizer by reference, any script that loads the model "
         "must import the text-preparation module first. Inference is a single call that passes "
         "normalized text through the pipeline and returns one of the three labels; the same "
         "function is used for the test predictions and for any new batch of reviews.")
    code_block(doc,
               "pipeline = Pipeline([\n"
               "    (\"vec\", TfidfVectorizer(preprocessor=normalize, tokenizer=tokenize,\n"
               "                             token_pattern=None, lowercase=False,\n"
               "                             ngram_range=(1, 3))),\n"
               "    (\"clf\", LogisticRegression(class_weight=\"balanced\", C=1.0,\n"
               "                                max_iter=2000, random_state=42)),\n"
               "])")
    para(doc,
         "The model is refitted on the full training partition after selection, not on a single "
         "cross-validation fold. That is the standard compromise: cross-validation is used to "
         "choose, and the chosen configuration is then trained on all available training data "
         "before the one-time test evaluation.")

    heading(doc, "7.5 Technology Stack", 2)
    para(doc,
         "The stack is intentionally small and open source. Every component is either part of "
         "the Python scientific ecosystem or a lightweight library that can be installed from a "
         "requirements file. Table 5 summarizes the layers.")
    add_table(
        doc,
        ["Layer", "Tool and version", "Role"],
        [
            ["Language", "Python 3.14", "Runs every stage of the pipeline and the analytics."],
            ["Data handling", "pandas 3.1, numpy 2.5",
             "Loading, joining, filtering, grouping, and table construction."],
            ["Machine learning", "scikit-learn 1.9",
             "Vectorizers, classifiers, grouped cross-validation, and metrics."],
            ["Lexicon baseline", "afinn", "Word-level sentiment scoring for the AFINN baseline."],
            ["Model persistence", "joblib", "Serializes the fitted pipeline and configuration."],
            ["Visualization", "matplotlib 3.11",
             "Data-preparation, model-comparison, and complaint figures."],
            ["Presentation layer", "Streamlit 1.68, Plotly",
             "Six-tab interactive dashboard with global filters."],
            ["Data store", "MySQL / MariaDB (XAMPP)",
             "Published dataset that the dashboard reads and the upload workflow replaces."],
            ["Environment", "Windows, local virtual environment",
             "Isolates dependencies and fixes the versions used for the reported run."],
        ],
        widths=[1.25, 2.15, 2.6],
        caption="Technology Stack",
        font_size=8.8,
    )

    heading(doc, "7.6 Presentation Layer", 2)
    para(doc,
         "The dashboard is specified as a Streamlit single-page application (Streamlit, 2024) "
         "with five views. The "
         "sentiment overview shows the Positive, Neutral, and Negative composition of the "
         "selected branch or of the whole chain, together with the review count and mean rating. "
         "The branch comparison ranks stores by negative share so that outliers are immediately "
         "visible. The complaint summary lists the most frequent terms and phrases inside "
         "negative reviews, with a toggle between chain level and branch level. The theme view "
         "shows the nine theme rates and highlights the themes whose lift exceeds the notable "
         "threshold. The review table provides a searchable list of individual reviews with "
         "their predicted label, so that a manager can read representative examples behind any "
         "number.")
    para(doc,
         "Two filters cut across the views: branch and date range. Both operate on columns that "
         "already exist in the corpus, which keeps the dashboard a read-only layer over the "
         "artifacts. The current implementation status is important to state plainly. The "
         "analytics layer, the model, the metrics, and the ranked tables described in this "
         "document are implemented and verified. The interactive dashboard itself is specified "
         "here and is the next implementation step; it is not claimed as a completed component "
         "of this run.")

    heading(doc, "7.7 Design Decisions and Trade-offs", 2)
    para(doc,
         "Several decisions trade a small amount of predictive performance for interpretability, "
         "reproducibility, or operational usefulness. Classical linear models were chosen over "
         "transformer models because the corpus is small, the hardware is ordinary, and a linear "
         "model's coefficients can be inspected to see which terms push a review toward a class. "
         "Word and character TF-IDF features were chosen over embeddings for the same reason: "
         "they are transparent, fast to refit, and require no external model download.")
    para(doc,
         "Star ratings were retained as labels despite their noise because they are the only "
         "supervision available at scale, and the audit quantifies the cost instead of hiding "
         "it. Regex themes were chosen over unsupervised topic modelling because the operational "
         "categories are already known and a named theme is more actionable than an unlabeled "
         "cluster. The grouped split and the fold-internal vectorization reduce the reported "
         "scores relative to a naive split, but they make the numbers defensible.")
    para(doc,
         "The main architectural trade-off is batch versus real time. A batch pipeline is "
         "simpler, cheaper, and easier to audit, but its outputs are only as current as the last "
         "run. A production deployment would schedule the pipeline on a fixed cadence, version "
         "each run, and alert when a branch's theme rate crosses a threshold. Those extensions "
         "are discussed in Conclusion and Recommendations.")
