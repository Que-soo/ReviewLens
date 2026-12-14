-- ReviewLens CENTRAL database schema (XAMPP / MariaDB 10.4+).
-- One database, many datasets. Every analytics row carries dataset_id, and the
-- dashboard picks a dataset (brand + upload) from the sidebar.

CREATE TABLE IF NOT EXISTS datasets (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    brand        VARCHAR(80)  NOT NULL,
    source_name  VARCHAR(255) NULL,
    published_at DATETIME     NULL,
    status       VARCHAR(20)  DEFAULT 'ready',
    n_reviews    INT          NULL,
    n_test       INT          NULL,
    notes        TEXT         NULL,
    KEY idx_datasets_brand (brand)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS reviews (
    dataset_id           INT          NOT NULL,
    uuid                 VARCHAR(64)  NOT NULL,
    store_id             VARCHAR(32)  NULL,
    brand                VARCHAR(64)  NULL,
    branch               VARCHAR(255) NOT NULL,
    complete_store_name  VARCHAR(255) NULL,
    city                 VARCHAR(255) NULL,
    food_type            VARCHAR(128) NULL,
    review_date          DATETIME     NOT NULL,
    text_raw             TEXT         NULL,
    text_clean           TEXT         NULL,
    text_key             TEXT         NULL,
    word_count           INT          NULL,
    is_short             TINYINT(1)   NULL,
    rating               TINYINT      NULL,
    sentiment            VARCHAR(16)  NULL,
    rider_rating         DOUBLE       NULL,
    rider_blamed         TINYINT(1)   NULL,
    branch_attributable  TINYINT(1)   NULL,
    branch_usable        TINYINT(1)   NULL,
    label_source         VARCHAR(40)  NULL,
    PRIMARY KEY (dataset_id, uuid),
    KEY idx_reviews_branch_date (dataset_id, branch, review_date),
    KEY idx_reviews_sentiment (dataset_id, sentiment)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS predictions (
    dataset_id    INT          NOT NULL,
    uuid          VARCHAR(64)  NOT NULL,
    branch        VARCHAR(255) NULL,
    city          VARCHAR(255) NULL,
    review_date   DATETIME     NULL,
    rating        TINYINT      NULL,
    sentiment     VARCHAR(16)  NULL,
    text_raw      TEXT         NULL,
    text_clean    TEXT         NULL,
    word_count    INT          NULL,
    is_short      TINYINT(1)   NULL,
    rider_blamed  TINYINT(1)   NULL,
    branch_usable TINYINT(1)   NULL,
    predicted     VARCHAR(16)  NULL,
    correct       TINYINT(1)   NULL,
    confidence    DOUBLE       NULL,
    prob_negative DOUBLE       NULL,
    prob_neutral  DOUBLE       NULL,
    prob_positive DOUBLE       NULL,
    label_source  VARCHAR(40)  NULL,
    PRIMARY KEY (dataset_id, uuid)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS cv_results (
    dataset_id           INT          NOT NULL,
    rank                 INT          NOT NULL,
    config               VARCHAR(200) NULL,
    vectorizer           VARCHAR(64)  NULL,
    ngram_range          VARCHAR(20)  NULL,
    model                VARCHAR(64)  NULL,
    note                 TEXT         NULL,
    macro_f1_mean        DOUBLE       NULL,
    macro_f1_std         DOUBLE       NULL,
    macro_precision_mean DOUBLE       NULL,
    macro_precision_std  DOUBLE       NULL,
    macro_recall_mean    DOUBLE       NULL,
    macro_recall_std     DOUBLE       NULL,
    accuracy_mean        DOUBLE       NULL,
    accuracy_std         DOUBLE       NULL,
    f1_negative_mean     DOUBLE       NULL,
    f1_negative_std      DOUBLE       NULL,
    f1_neutral_mean      DOUBLE       NULL,
    f1_neutral_std       DOUBLE       NULL,
    f1_positive_mean     DOUBLE       NULL,
    f1_positive_std      DOUBLE       NULL,
    fit_seconds          DOUBLE       NULL,
    in_proposed_grid     TINYINT(1)   NULL,
    is_best              TINYINT(1)   NULL,
    PRIMARY KEY (dataset_id, rank)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS complaint_terms_chain (
    dataset_id  INT          NOT NULL,
    rank        INT          NOT NULL,
    term        VARCHAR(255) NULL,
    n_words     INT          NULL,
    n_reviews   INT          NULL,
    count       INT          NULL,
    pct_reviews DOUBLE       NULL,
    PRIMARY KEY (dataset_id, rank)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS complaint_terms_branch (
    dataset_id  INT          NOT NULL,
    branch      VARCHAR(255) NOT NULL,
    term        VARCHAR(255) NULL,
    n_words     INT          NULL,
    n_reviews   INT          NULL,
    count       INT          NULL,
    pct_reviews DOUBLE       NULL,
    KEY idx_ctb (dataset_id, branch)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS complaint_themes_branch (
    dataset_id   INT          NOT NULL,
    branch       VARCHAR(255) NOT NULL,
    city         VARCHAR(255) NULL,
    n_complaints INT          NULL,
    theme        VARCHAR(64)  NOT NULL,
    theme_label  VARCHAR(64)  NULL,
    n_hits       INT          NULL,
    rate         DOUBLE       NULL,
    chain_rate   DOUBLE       NULL,
    lift         DOUBLE       NULL,
    notable      TINYINT(1)   NULL,
    KEY idx_ctheme (dataset_id, branch)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS branch_priorities (
    dataset_id                INT          NOT NULL,
    branch                    VARCHAR(255) NOT NULL,
    city                      VARCHAR(255) NULL,
    n_complaints              INT          NULL,
    share_of_chain_complaints DOUBLE       NULL,
    top_issue_1               VARCHAR(64)  NULL,
    top_issue_1_rate          DOUBLE       NULL,
    top_issue_1_lift          DOUBLE       NULL,
    top_issue_1_notable       TINYINT(1)   NULL,
    top_issue_2               VARCHAR(64)  NULL,
    top_issue_2_rate          DOUBLE       NULL,
    top_issue_2_lift          DOUBLE       NULL,
    top_issue_2_notable       TINYINT(1)   NULL,
    PRIMARY KEY (dataset_id, branch)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS branch_summary (
    dataset_id   INT          NOT NULL,
    branch       VARCHAR(255) NOT NULL,
    n_reviews    INT          NULL,
    n_negative   INT          NULL,
    n_neutral    INT          NULL,
    n_positive   INT          NULL,
    mean_rating  DOUBLE       NULL,
    pct_negative DOUBLE       NULL,
    usable       TINYINT(1)   NULL,
    PRIMARY KEY (dataset_id, branch)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS complaint_themes_month (
    dataset_id   INT          NOT NULL,
    month        DATE         NOT NULL,
    theme        VARCHAR(64)  NOT NULL,
    theme_label  VARCHAR(64)  NULL,
    n_hits       INT          NULL,
    n_complaints INT          NULL,
    rate         DOUBLE       NULL,
    PRIMARY KEY (dataset_id, month, theme)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS dataset_metrics (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    dataset_id     INT          NOT NULL,
    source_name    VARCHAR(255) NULL,
    published_at   DATETIME     NULL,
    n_reviews      INT          NULL,
    negative_share DOUBLE       NULL,
    avg_rating     DOUBLE       NULL,
    complaint_rate DOUBLE       NULL,
    test_accuracy  DOUBLE       NULL,
    test_macro_f1  DOUBLE       NULL,
    neutral_f1     DOUBLE       NULL,
    KEY idx_metrics_dataset (dataset_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS review_flags (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    dataset_id INT          NOT NULL,
    uuid       VARCHAR(64)  NOT NULL,
    branch     VARCHAR(255) NULL,
    reason     VARCHAR(80)  NULL,
    notes      TEXT         NULL,
    flagged_at DATETIME     NULL,
    status     VARCHAR(20)  DEFAULT 'open',
    KEY idx_flags (dataset_id, status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS ingestion_log (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    dataset_id  INT          NULL,
    source_name VARCHAR(255) NULL,
    finished_at DATETIME     NULL,
    status      VARCHAR(20)  NULL,
    n_reviews   INT          NULL,
    message     TEXT         NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Bootstrap row for the legacy single-dataset helper (unused by the central app).
CREATE TABLE IF NOT EXISTS dataset_meta (
    id          TINYINT      NOT NULL PRIMARY KEY,
    source_name VARCHAR(255) NULL,
    uploaded_at DATETIME     NULL,
    n_reviews   INT          NULL,
    n_test      INT          NULL,
    status      VARCHAR(20)  NULL,
    notes       TEXT         NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
