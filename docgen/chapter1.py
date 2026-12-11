"""Sections I to IV: Introduction, Objectives, Scope, Related Works."""
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt

from .setup import add_figure, add_table, bullets, heading, lead_para, numbered, para, \
    rich_para

FIG = None  # set by the caller through the module attribute


def introduction(doc, d):
    heading(doc, "I. INTRODUCTION", 1)

    heading(doc, "1.1 Background of the Project", 2)
    para(doc,
         "The Philippine quick-service restaurant (QSR) industry runs on repetition, speed, "
         "and scale. A single flagship brand such as Jollibee operates hundreds of stores "
         "nationwide, and each store serves customers through the counter, the drive-thru, and "
         "third-party delivery platforms such as Foodpanda and GrabFood. Every one of these "
         "channels now ends with a rating prompt. The result is a continuous, public, and "
         "unusually candid record of what customers think: a star rating, a short free-text "
         "comment, the branch where the order was placed, and the date it was posted.")
    para(doc,
         "The volume of that record is the first problem. In the dataset used for this study, "
         "one Jollibee branch alone accumulated 503 reviews in roughly fourteen months, and the "
         "35 branches that could be matched to the review table produced 6,491 reviews. No "
         "branch manager, area supervisor, or quality-assurance team can read thousands of "
         "comments line by line, and the star rating, while easy to average, says nothing about "
         "why a customer was dissatisfied. A one-star review may complain about cold fries, a "
         "missing gravy, a late rider, an incorrect order, or a rude crew member, and the "
         "corrective action is different in each case. The explanatory detail sits in the free "
         "text, which is unstructured, inconsistent in spelling, and frequently code-switched "
         "between English, Tagalog, and Taglish.")
    para(doc,
         "Data analytics offers a practical way to close that gap. Supervised text "
         "classification can assign a consistent sentiment label to every review at a fraction "
         "of the cost of manual reading, and frequency-based text mining can surface the terms "
         "and phrases that recur inside negative reviews. When those outputs are grouped by "
         "branch, the result is not another average rating but a ranked, branch-level list of "
         "issues: which stores are disproportionately affected by missing items, which ones "
         "suffer from cold food, and which ones are dominated by delivery delays. That is the "
         "kind of output an operations team can act on within a reporting period.")
    para(doc,
         "This project, ReviewLens, implements that idea end to end for Jollibee Philippines. "
         "It uses the publicly available Kaggle dataset Philippine Cities Food Panda Resto "
         "Reviews, which contains 212,005 reviews covering 12,409 store records, and joins it to "
         "the companion restaurant table to isolate Jollibee branches. After filtering, "
         "language scoping, de-duplication, and flagging, the working corpus contains "
         f"{d['n_all']:,} reviews from {d['n_branches']} branches across {d['n_cities']} cities, "
         f"posted between {d['date_min']} and {d['date_max']}. Star ratings are converted into "
         "three proxy sentiment classes using a documented rule, and the free text is cleaned "
         "with a tokenizer that preserves negation and emoji and that removes English, Tagalog, "
         "and Bisaya function words.")
    para(doc,
         "The project contributes three things. First, it reports a leakage-controlled "
         "comparison of 29 vectorizer, n-gram, and classifier configurations, including two "
         "baselines and an additional word-plus-character TF-IDF experiment, evaluated with "
         "five-fold grouped cross-validation and a single held-out test. Second, it audits the "
         "quality of the star-based proxy labels against 99 manually labelled reviews, because "
         "the credibility of every downstream number depends on how well those labels reflect "
         "what customers actually wrote. Third, it converts the classifier's output into "
         "branch-level complaint themes and priority issues using theme rates and lift against "
         "the chain average. The analytics layer, the model artifacts, the reporting tables, and "
         "a six-tab Streamlit dashboard are implemented and verified. The dashboard reads from a "
         "local MySQL database and presents the results to non-technical managers through branch, "
         "city, date, sentiment, and rating filters.")

    heading(doc, "1.2 Statement of the Problem", 2)
    para(doc,
         "Multi-branch food chains generate large volumes of qualitative customer feedback but "
         "have no systematic, repeatable way to convert that feedback into operational "
         "priorities. Star ratings summarize satisfaction without explaining it, manual reading "
         "does not scale, and ad hoc reading is inconsistent across managers and reporting "
         "periods. As a result, recurring service and food-quality problems remain visible in "
         "the review text long after they have started to affect repeat purchases and brand "
         "reputation.")
    para(doc,
         "ReviewLens addresses this gap by classifying review sentiment and extracting the most "
         "frequent complaints per branch. The practical question the system is designed to "
         "answer is: which branches, and which service or food-quality aspects, need priority "
         "action this period, based on what customers actually wrote?")
    para(doc, "Specifically, the study seeks to answer the following questions:", indent=True)
    numbered(doc, [
        "How can raw, publicly available customer reviews be collected, filtered, and "
        "preprocessed so that they are suitable for supervised text analysis?",
        "How can each review be classified into a Positive, Neutral, or Negative sentiment "
        "class with a level of accuracy that is useful for operational reporting?",
        "Which combination of vectorization technique, n-gram range, and classification model "
        "performs best on Philippine restaurant review text, and how large is the improvement "
        "over trivial and lexicon-based baselines?",
        "How can recurring complaint terms and themes be extracted, ranked, and presented per "
        "branch so that managers can see where each store deviates from the chain average?",
        "How reliable are star ratings as proxy sentiment labels, and how does label noise "
        "affect the interpretation of the classification results?",
    ])

    heading(doc, "1.3 Relevance of Data Analytics", 2)
    para(doc,
         "The project is an exercise in applied data analytics rather than in model building "
         "for its own sake. Each stage of the analytics value chain is present and auditable. "
         "Descriptive analytics establishes the shape of the data: how many reviews exist per "
         "branch, how ratings are distributed, how many reviews are too short to classify "
         "reliably, and how many are written in a language outside the scope of the study. "
         "Diagnostic analytics asks why a branch performs poorly by locating the complaint "
         "terms and themes that are over-represented in its negative reviews. Predictive "
         "analytics assigns a sentiment label to a review that the model has never seen. "
         "Prescriptive analytics converts all three into a ranked list of branches and issues "
         "that management can act on.")
    para(doc,
         "Scale and consistency are the main analytical arguments. A rules-based or manual "
         "process may work for a hundred reviews, but the corpus here is more than six thousand "
         "reviews and grows every month. A trained classifier applies exactly the same decision "
         "rule to every review, which makes month-to-month and branch-to-branch comparisons "
         "defensible in a way that individual reading is not. The study also treats class "
         "imbalance as a first-class analytical problem: because only about one review in ten "
         "is Neutral, overall accuracy can look respectable while the Neutral class is "
         "effectively ignored. The project therefore selects models on macro-averaged F1, which "
         "weights each class equally, and reports per-class precision and recall alongside "
         "accuracy.")
    para(doc,
         "The branch-level view is where analytics adds value that a chain-wide average "
         "destroys. A complaint theme that affects 8% of the chain's negative reviews may affect "
         "24% of the negative reviews of one small branch, a lift of almost three times the "
         "chain rate. Raw counts would hide that branch behind larger stores that simply "
         "generate more reviews. Expressing each theme as a rate and comparing it with the "
         "chain rate turns the analysis into a prioritization tool rather than a frequency "
         "report.")
    para(doc,
         "Finally, the project demonstrates a reproducible analytical workflow. Every number in "
         "this document is produced by a numbered script that reads a fixed input file, writes "
         "a named artifact, and records its configuration. The split is grouped so that "
         "identical review texts never appear on both sides of the train-test boundary, the "
         "vectorizers are fitted inside each cross-validation fold, and the test set is scored "
         "exactly once with the model selected before that scoring. These choices are standard "
         "in applied machine learning, but they are frequently omitted in student projects, and "
         "omitting them inflates results.")

    heading(doc, "1.4 Key Issues Addressed by the Study", 2)
    para(doc,
         "The analysis had to deal with seven issues that shape both the method and the "
         "interpretation of the results.", indent=True)
    bullets(doc, [
        ("Class imbalance. ",
         f"Negative and Positive reviews dominate the corpus ({d['pct_neg']:.1%} and "
         f"{d['pct_pos']:.1%}), while Neutral reviews account for only {d['pct_neu']:.1%}. "
         "Accuracy alone would reward a model that never predicts Neutral, so macro-F1 is the "
         "selection criterion and per-class scores are reported."),
        ("Code-switching. ",
         "Reviews mix English, Tagalog, and Taglish, and a small share are written in Bisaya. "
         "English-only stopword lists and lexicons do not transfer cleanly, so the tokenizer "
         "uses a combined stopword list and preserves negations, and the language scope is "
         "declared explicitly."),
        ("Proxy label noise. ",
         "Star ratings are used as labels because they are the only scalable supervision "
         "available, but a rating does not always match the tone of the comment. A manual audit "
         f"of 99 reviews found {d['agree_pct']:.1%} agreement, with most disagreements coming "
         "from three-star reviews that read as complaints."),
        ("Short and templated reviews. ",
         f"{d['n_short']:,} reviews ({d['pct_short']:.1%}) contain fewer than three words. They "
         "are kept because they are genuine opinions, but they carry little context, so "
         "accuracy is reported separately for short and longer reviews."),
        ("Duplicated and copy-paste reviews. ",
         "Long identical texts were treated as spam and removed; short repeated texts such as "
         "\u201cgood\u201d or \u201cno gravy\u201d were kept as separate opinions and grouped "
         "on one side of the split."),
        ("Attribution between rider and branch. ",
         "Delivery reviews may blame the rider rather than the store. Reviews with a low rider "
         "score are flagged so that the complaint corpus reflects issues the branch can control."),
        ("Actionability. ",
         "A sentiment label alone does not tell a manager what to fix. Complaint terms, regex "
         "themes, and a lift measure against the chain average convert predictions into a "
         "ranked list of branch-specific issues."),
    ])


def objectives(doc, d):
    heading(doc, "II. OBJECTIVES OF THE STUDY", 1)
    heading(doc, "2.1 General Objective", 2)
    para(doc,
         "The general objective of the study is to develop and evaluate a text mining and "
         "sentiment analysis system that classifies customer reviews of a multi-branch food "
         "chain and surfaces the most frequent complaints per branch, so that management can "
         "prioritize corrective action using evidence from what customers actually wrote.")
    heading(doc, "2.2 Specific Objectives", 2)
    para(doc, "Specifically, the study aims to:", indent=True)
    numbered(doc, [
        f"Collect, filter, and prepare a dataset of at least 5,000 reviews for one food chain, "
        f"retaining branch, rating, and date information; the realized corpus contains "
        f"{d['n_all']:,} reviews from {d['n_branches']} branches.",
        "Preprocess Philippine restaurant review text by normalizing noise, preserving negation "
        "and emoji, and removing English, Tagalog, and Bisaya stopwords, then represent the text "
        "with Count and TF-IDF features over unigram, bigram, trigram, and combined n-gram ranges.",
        "Train and compare Naive Bayes, Logistic Regression, and Linear Support Vector Machine "
        "classifiers, together with majority-class and AFINN lexicon baselines, under a single "
        "leakage-controlled cross-validation protocol.",
        "Select the best configuration on macro-averaged F1 and report its accuracy, per-class "
        "precision, recall, and F1, and its confusion matrix on a held-out test set that is "
        "scored only once.",
        "Audit the star-based proxy labels against a manually labelled sample and quantify the "
        "agreement between the two.",
        "Extract and rank complaint terms, phrases, and themes from negative reviews, and rank "
        "each branch's issues by lift against the chain average.",
        "Build a six-tab dashboard that presents sentiment composition, branch comparisons, "
        "ranked complaint themes, and the underlying reviews to non-technical managers.",
    ])


def scope(doc, d):
    heading(doc, "III. SCOPE AND DELIMITATIONS", 1)
    heading(doc, "3.1 Scope", 2)
    para(doc,
         "The study covers one brand and one observation window. The unit of analysis is a "
         "single publicly posted review. The scope includes the following:", indent=True)
    bullets(doc, [
        "One food chain, Jollibee, drawn from the Kaggle Philippine Cities Food Panda Resto "
        f"Reviews dataset; {d['n_all']:,} reviews from {d['n_branches']} branches across "
        f"{d['n_cities']} cities, posted from {d['date_min']} to {d['date_max']}.",
        "Three-class sentiment classification (Negative, Neutral, Positive) using star ratings "
        "as proxy labels, with ratings of 1\u20132 mapped to Negative, 3 to Neutral, and "
        "4\u20135 to Positive.",
        "English, Tagalog, and Taglish review text. Bisaya reviews are outside the language "
        "scope and are removed before modelling.",
        "Count and TF-IDF vectorization over unigram (1,1), bigram (2,2), trigram (3,3), and "
        "combined (1,3) ranges, three classifiers (Multinomial Naive Bayes, Logistic "
        "Regression, Linear SVM), two baselines, and one additional word-plus-character TF-IDF "
        "experiment.",
        "A stratified 80/20 train-test split grouped by identical review text, five-fold "
        "grouped cross-validation on the training portion, and a single evaluation of the "
        "selected model on the test portion.",
        "Frequency-based complaint extraction (unigrams to trigrams), regex-based theme "
        "tagging across nine operational themes, and branch-level rates and lift against the "
        "chain average.",
        "An analytics pipeline that writes datasets, model artifacts, metrics, figures, and "
        "ranked tables, and a six-tab dashboard that presents them from a local database.",
    ])
    heading(doc, "3.2 Delimitations", 2)
    para(doc,
         "Several boundaries were set deliberately and affect how the results should be read. "
         "The study does not perform live scraping or platform API integration; the dataset is a "
         "single static extract, so the reported figures describe that window and not the "
         "current state of any branch. It does not implement deep learning or transformer "
         "models. The comparison is limited to classical bag-of-words representations and "
         "linear classifiers because the corpus is small, the hardware is ordinary, and the "
         "purpose is to establish an interpretable baseline that a student team can run "
         "reproducibly.")
    para(doc,
         "The study does not perform full aspect-based sentiment analysis. It classifies the "
         "overall tone of a review and then mines complaint terms and themes from reviews "
         "predicted as Negative; it does not assign a separate sentiment score to every "
         "attribute mentioned inside a single review. Sarcasm, heavy mixed-tone reviews, and "
         "reviews that switch language mid-sentence may be misclassified, and no dedicated "
         "sarcasm detector is used.")
    para(doc,
         "The star rating is a proxy label, not verified ground truth. A customer may leave "
         "five stars with a complaint in the text, or three stars with praise, and the model "
         "inherits that inconsistency. The manual audit reported in Results and Discussion "
         "quantifies part of this noise but does not eliminate it. The complaint themes are produced by "
         "regular expressions over nine predefined operational categories; complaints outside those "
         "categories remain untagged, and the theme engine does not discover new categories on "
         "its own.")
    para(doc,
         "The outputs describe customer opinion, not verified quality or food safety. They are "
         "not a measure of individual employee performance, and they do not replace on-site "
         "inspection, sanitation audits, or formal quality assurance. The dashboard is a local, "
         "single-user presentation layer over a local MySQL database; it is not a multi-tenant "
         "web service. No mobile application, user-account system, or real-time alerting is "
         "included.")
    heading(doc, "3.3 Assumptions", 2)
    bullets(doc, [
        "The star rating is a reasonable, if imperfect, summary of the customer's overall "
        "sentiment toward the order and the branch.",
        "The review text is an authentic account written by the customer and is not manipulated "
        "by the store or the platform.",
        "The branch tag attached to a review correctly identifies the store that fulfilled the "
        "order.",
        "Reviews with a rider score of two or below are attributable to the rider rather than "
        "to the branch, and removing them from the complaint corpus improves attribution.",
        "A branch with at least 30 reviews has enough feedback for its theme rates to be "
        "informative; branches below that threshold are reported but not prioritized.",
        "The Bisaya marker list identifies Bisaya reviews with sufficient accuracy for language "
        "scoping.",
    ])


def related(doc, d):
    heading(doc, "IV. RELATED WORKS", 1)
    para(doc,
         "The project sits at the intersection of three bodies of work: sentiment analysis of "
         "restaurant and product reviews, the comparison between lexicon-based and "
         "machine-learning approaches, and the use of n-gram features for phrase-level opinion "
         "mining. A fourth, smaller body of work concerns the analysis of code-switched and "
         "low-resource language text, which is directly relevant to Philippine review data. "
         "This section reviews each area and ends with the gap that the study addresses.")

    heading(doc, "4.1 Sentiment Analysis of Restaurant and Product Reviews", 2)
    para(doc,
         "Sentiment analysis, or opinion mining, is the task of determining the attitude "
         "expressed in a piece of text toward a target. Pang and Lee (2008) formalized the "
         "problem as a classification task over subjective text and established the now "
         "standard distinction between document-level, sentence-level, and aspect-level "
         "analysis. Liu (2012) extended the treatment to feature-based opinion mining, in which "
         "the goal is not only the overall polarity of a review but the entities and attributes "
         "that the polarity is attached to. That distinction matters for this project: a "
         "three-class label answers \u201chow did this customer feel?\u201d, while complaint "
         "extraction answers \u201cwhat was the feeling about?\u201d.")
    para(doc,
         "Restaurant reviews have been a common testbed because they are abundant, public, and "
         "operationally meaningful. Matlatipov, Rahimboeva, Rajabov, and Kuriyozov (2022) built "
         "a sentiment classifier for Uzbek restaurant reviews and reported that local-language "
         "review data require language-aware preprocessing and that star-derived labels "
         "introduce noise. Their finding transfers directly to the Philippine setting, where "
         "reviews mix English and Tagalog and where rating behavior is culturally variable. "
         "Purbaya, Rakhmadani, Arum, and Nasifah (2023) studied Indonesian e-commerce reviews "
         "and showed that n-gram features help capture short complaint phrases that unigrams "
         "alone would split apart. Both studies support the decision to treat language handling "
         "and phrase-level features as first-class design choices rather than implementation "
         "details.")

    heading(doc, "4.2 Lexicon-Based versus Machine-Learning Approaches", 2)
    para(doc,
         "Lexicon-based methods score text using a predefined dictionary of words with "
         "polarity values. AFINN, introduced by Nielsen (2011), assigns each word an integer "
         "score between \u22125 and +5, and a review's score is the sum of its word scores. The "
         "method requires no training data, is completely transparent, and is easy to explain "
         "to non-technical users, which is why it is a common baseline. Its weakness is equally "
         "clear: it cannot learn domain vocabulary, it is sensitive to negation unless special "
         "rules are added, and it is monolingual. In a Taglish corpus, a large share of "
         "sentiment-bearing words are simply unknown to an English lexicon.")
    para(doc,
         "Srivastava, Bharti, and Verma (2022) compared lexicon and machine-learning approaches "
         "across multiple review datasets and found that supervised learners generally "
         "outperform lexicon methods when labelled data are available, while lexicon methods "
         "remain useful as interpretable baselines. That is the design adopted here: AFINN is "
         "retained as a baseline and reported alongside the trained models, but it is not "
         "expected to win. Reporting it serves two purposes. It shows how much the trained "
         "models actually add, and it guards against the possibility that a simple rule would "
         "have been sufficient.")

    heading(doc, "4.3 N-gram Features and Model Comparison", 2)
    para(doc,
         "An n-gram is a contiguous sequence of n tokens. Unigrams represent individual words, "
         "bigrams capture two-word expressions such as \u201ccold food\u201d or \u201cno "
         "gravy\u201d, and trigrams capture short phrases such as \u201cwrong order "
         "received\u201d. Ojo, Gelbukh, Calvo, and Adebanji (2021) compared n-gram settings "
         "across sentiment datasets and reported that higher-order n-grams do not "
         "monotonically improve performance: they capture local context but multiply the "
         "feature space and produce many rare features that a small corpus cannot support. "
         "Purbaya et al. (2023) reached a compatible conclusion in an e-commerce setting, where "
         "n-grams helped most when combined with a sufficiently large vocabulary and a "
         "frequency filter.")
    para(doc,
         "The practical implication is that the n-gram range should be treated as a "
         "hyperparameter to be tested rather than assumed. This study therefore evaluates four "
         "ranges, including the pure trigram range, and reports the full grid instead of only "
         "the winner. The expectation from the literature is that a combined unigram-to-trigram "
         "range will outperform pure trigrams, because it keeps the high-signal unigrams while "
         "adding phrase context. The results reported in Results and Discussion are consistent with "
         "that expectation and quantify the size of the effect on Philippine review text.")

    heading(doc, "4.4 Code-Switched and Low-Resource Language Text", 2)
    para(doc,
         "Philippine review text is characteristically code-switched. A single sentence may "
         "begin in English, continue in Tagalog, and end with a Taglish spelling such as "
         "\u201ckulang\u201d, \u201cmasarap\u201d, or \u201cwalang gravy\u201d. Standard "
         "English preprocessing removes words that carry sentiment in Tagalog, and standard "
         "English lexicons do not recognize them at all. Studies of low-resource sentiment "
         "analysis consistently recommend three mitigations: language-specific stopword lists, "
         "preservation of negation, and subword or character-level features that can generalize "
         "across spelling variants (Matlatipov et al., 2022; Srivastava et al., 2022).")
    para(doc,
         "This study adopts the first two directly and tests the third as an additional "
         "experiment. The tokenizer keeps negations such as \u201chindi\u201d, \u201cwalang\u201d, "
         "and \u201cnot\u201d even when they appear in a stopword list, because negation flips "
         "polarity. It removes a curated list of Tagalog and Bisaya function words, and it "
         "keeps emoji as standalone tokens because short reviews often express their entire "
         "sentiment through a single emoji. Character n-grams are evaluated in a word-plus-"
         "character TF-IDF configuration that falls outside the main grid, which makes it "
         "possible to see whether subword features help without allowing them to change the "
         "pre-registered model selection rule.")

    heading(doc, "4.5 From Classification to Operational Insight", 2)
    para(doc,
         "Most sentiment studies stop at classification accuracy. For an operations audience, "
         "accuracy is necessary but not sufficient: a manager needs to know which branch to "
         "visit and what to inspect. The CRISP-DM process model (Wirth & Hipp, 2000) is useful "
         "here because it treats deployment and business understanding as explicit phases "
         "rather than afterthoughts, and it encourages iterating between data preparation and "
         "evaluation. The project follows the same logic in six numbered stages, from data "
         "inspection to complaint extraction, and it treats the ranked branch tables as the "
         "business-facing output of the analytics rather than as a by-product.")
    para(doc,
         "The lift measure used in this study is a simple but effective operational device. "
         "For each branch and theme, lift is the branch's theme rate divided by the chain's "
         "theme rate. A lift above 1.0 means the branch experiences the theme more often than "
         "the chain average; a lift of 2.0 means twice as often. Because the measure is "
         "relative, it is not dominated by large branches. A small store with 25 complaints can "
         "outrank a flagship store with 220 complaints if its issue is more concentrated, which "
         "is exactly the behavior a prioritization tool should have.")

    heading(doc, "4.6 Existing Systems and Tools", 2)
    para(doc,
         "Commercial social-listening platforms such as Brandwatch, Talkwalker, and Sprout Social "
         "already provide sentiment tagging, keyword tracking, and dashboards, and "
         "business-intelligence tools such as Power BI and Tableau can display any aggregate "
         "that is loaded into them. Those products solve the presentation and monitoring "
         "problem well, but they are built for brand-level or campaign-level listening, they "
         "are priced for enterprise subscriptions, and their sentiment models are tuned for "
         "English social media rather than for Taglish delivery reviews. None of them ships "
         "with a branch-level complaint taxonomy for Philippine quick-service restaurants, and "
         "none of them audits the quality of star-derived labels.")
    para(doc,
         "Academic and open-source prototypes are closer in spirit. Student and research "
         "projects routinely pair a public review dataset with a scikit-learn classifier and a "
         "Streamlit or Dash front end, and lexicon tools such as AFINN and VADER are common "
         "off-the-shelf baselines (Hutto & Gilbert, 2014; Nielsen, 2011). Their limitation is "
         "usually scope rather than ambition: the deliverable ends at a confusion matrix or a "
         "chain-wide word cloud, the train-test split is rarely grouped by identical text, and "
         "the proxy-label audit is rarely reported. As a result, their dashboards often show "
         "numbers whose reliability has not been examined.")
    para(doc,
         "The gap is therefore not the absence of tools but the absence of an integrated, "
         "reproducible workflow that connects them for this setting. ReviewLens does not try to "
         "replace a commercial listening platform. It supplies the missing middle layer: "
         "Philippine-specific preprocessing, a leakage-controlled comparison of classical "
         "models, a documented label audit, and branch-level theme rates and lift, all built "
         "from open-source components that run on ordinary hardware.")

    heading(doc, "4.7 Synthesis and Research Gap", 2)
    para(doc,
         "The reviewed literature establishes that supervised learning generally outperforms "
         "lexicon methods when labels exist, that n-gram range must be tuned rather than "
         "assumed, and that local-language and code-switched text require language-aware "
         "preprocessing. Three gaps remain. First, few studies apply these lessons to "
         "Philippine QSR review data, where Taglish and Bisaya are common and where English "
         "lexicons are especially weak. Second, few studies audit the star-based proxy labels "
         "that make large-scale supervision possible, even though label noise limits every "
         "conclusion drawn from them. Third, few connect a classifier's output to a "
         "branch-level prioritization that a manager can act on; most stop at a confusion "
         "matrix.")
    para(doc,
         "ReviewLens addresses all three gaps in one reproducible workflow. It builds a "
         "Philippine-specific corpus and tokenizer, compares 29 configurations under grouped "
         "cross-validation, audits proxy-label quality on a manually labelled sample, and "
         "converts predictions into branch-level theme rates and lift rankings. Table 1 "
         "summarizes the studies that most directly inform those choices.")

    add_table(
        doc,
        ["Study", "Setting and data", "Method", "Main finding used in this project"],
        [
            ["Pang and Lee (2008)",
             "General opinion mining",
             "Survey of sentiment classification",
             "Establishes document-level polarity classification and the subjectivity "
             "distinction used to frame the three-class task."],
            ["Nielsen (2011)",
             "General English text",
             "AFINN word list, scores from \u22125 to +5",
             "Provides a transparent, training-free baseline; motivates reporting a lexicon "
             "comparison."],
            ["Matlatipov et al. (2022)",
             "Uzbek restaurant reviews",
             "Supervised classifiers on local-language text",
             "Local-language preprocessing and language-aware labels are necessary; star "
             "labels are noisy."],
            ["Ojo et al. (2021)",
             "Multiple sentiment datasets",
             "Comparison of n-gram ranges",
             "Higher-order n-grams do not always help; sparsity grows faster than signal."],
            ["Purbaya et al. (2023)",
             "Indonesian e-commerce reviews",
             "N-gram features with machine learning",
             "N-grams capture short complaint phrases that unigrams fragment."],
            ["Srivastava et al. (2022)",
             "Multiple review datasets",
             "Lexicon versus machine learning",
             "Supervised models usually beat lexicons when labelled data are available."],
            ["Wirth and Hipp (2000)",
             "Industry data-mining projects",
             "CRISP-DM process model",
             "Justifies an explicit, staged workflow from business understanding to "
             "deployment."],
        ],
        widths=[1.15, 1.35, 1.55, 1.95],
        caption="Summary of Related Studies and Their Bearing on the Project",
        font_size=8.6,
    )
