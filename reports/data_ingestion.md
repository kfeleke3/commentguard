# Day 1 — Data ingestion + dataset profiling (CommentGuard)

## Deliverables completed
- Repo scaffold created: `src/`, `notebooks/`, `data/`, `reports/`
- Deterministic data download + extraction script added:
  - `src/commentguard/data/download_youtube_spam.py`
- Standardized dataset artifacts produced:
  - `data/processed/youtube_spam.parquet`
  - `data/processed/youtube_spam.csv`
- EDA notebook created and run:
  - `notebooks/01_data_exploration.ipynb`
- Data profile captured (in-notebook):
  - `n_rows=1956`, `n_sources=5`, `exact_duplicate_text_rows=215`

---

## Dataset provenance + licensing
- Source: **UCI Machine Learning Repository — “YouTube Spam Collection”** 
- License: **CC BY 4.0** (attribution required; OK for public GitHub case study) 
- Citation/DOI (include in README):
  - Alberto, T. & Lochter, J. (2015). *YouTube Spam Collection* [Dataset]. UCI Machine Learning Repository. DOI: **10.24432/C58885** 

---

## Problem framing (v1)
- Unit of prediction: **comment-level** classification
- Label meaning: **spam vs ham** (used here as a proxy for automation-driven abuse signals; not identity-proof of “bot-ness”)
- Intended product output: a calibrated **risk score** used for:
  - auto-block at very high confidence
  - queue-for-review under capacity constraints
  - allow otherwise

---

## Local standardized schema (post-ingestion)
**Stored in:** `data/processed/youtube_spam.parquet`

- `comment_id` (string)
- `author` (string)
- `date` (string; kept raw in v1)
- `content` (string)
- `source_video` (string; derived from CSV filename; enables group holdout)
- `label` (int; 1=spam, 0=ham)

**Local dataset size**
- Rows: **1,956**
- Sources: **5** (`Youtube01-Psy`, `Youtube02-KatyPerry`, `Youtube03-LMFAO`, `Youtube04-Eminem`, `Youtube05-Shakira`)
- Label counts:
  - spam (1): **1,005**
  - ham (0): **951**

**Per-source row counts**
- Youtube04-Eminem: 448
- Youtube03-LMFAO: 438
- Youtube05-Shakira: 370
- Youtube01-Psy: 350
- Youtube02-KatyPerry: 350

---

## Data quality checks (Day 1)
**Text length stats**
- Char length:
  - mean=94.7, median=48, p75=97, max=1200
- Word length:
  - mean=15.6, median=8, p75=16, max=213

**Exact duplicates (leakage risk)**
- Exact duplicate rows by normalized comment text: **215**
- Implication:
  - A non-trivial fraction of the dataset repeats identical text; naive random splitting would likely leak duplicate comments across train/test and inflate offline metrics.

---

## Leakage + evaluation risks (identified early)
- **Duplicate text leakage** (observed: 215 exact duplicates)
  - Risk: optimistic metrics if duplicates cross splits
  - Mitigation plan (Day 2):
    - Dedupe (exact, and optionally near-duplicate later) **before** splitting
    - Report metrics with and without dedupe to show sensitivity
- **Source/video leakage**
  - Risk: comments from the same video/community share style and spam patterns
  - Mitigation plan (Day 2):
    - Use **group holdout by `source_video`** to approximate “new surface” generalization
- **Author leakage** (possible, not yet measured)
  - Risk: same author appears in train and test, inflating performance
  - Mitigation plan (later iteration):
    - Add author-overlap checks; optionally group split by author where feasible
- **Policy ambiguity**
  - Spam vs ham can be context-dependent (legit promos vs abuse)
  - Mitigation plan:
    - Conservative `T_block`, route uncertain cases to review, track error themes

---

## Reproducibility + ops hygiene (Day 1)
- Dataset ingestion is scripted (not manual download), enabling rebuild from scratch.
- Processed artifacts live under `data/processed/` (gitignored).
- A stable schema is enforced to reduce training-serving mismatch later.

---

## What’s next (Day 2)
- Train baseline model with leakage-aware evaluation:
  - TF-IDF (word + char n-grams) + Logistic Regression
  - **Group holdout by `source_video`**
  - Compare **dedupe vs no-dedupe**
- Produce first “ops-relevant” metrics:
  - PR-AUC, Precision@K (review-capacity proxy), confusion matrix at candidate thresholds
  - Slices: URL/no-URL (derived), length buckets, per-source holdout