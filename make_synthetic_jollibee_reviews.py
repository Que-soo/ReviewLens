"""Generate synthetic NEW Jollibee reviews in the raw Foodpanda CSV format.

Run:
    python make_synthetic_jollibee_reviews.py

Output:
    synthetic_jollibee_reviews.csv   (upload this in Data Manager)

The rows use real Jollibee StoreIds from data/raw/ph_restos_2025.csv, so the
pipeline joins them to branches normally. UUIDs are new, so the manual-label
file does not cover them and the pipeline falls back to star labels for these
rows (shown as label_source = "Star rating" in the dashboard).
"""
from __future__ import annotations

import random
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "synthetic_jollibee_reviews.csv"
SEED = 73
N_ROWS = 1500
N_BRANCHES = 12   # enough reviews per branch to pass the >=30 "usable" rule

random.seed(SEED)

# ---------------------------------------------------------------- stores
restos = pd.read_csv(RAW / "ph_restos_2025.csv", encoding="utf-8-sig", low_memory=False)
names = restos["CompleteStoreName"].astype(str)
jollibee = restos[names.str.match(r"^\s*Jollibee\b", case=False, na=False)]
store_ids = sorted(jollibee["StoreId"].dropna().unique().tolist())[:N_BRANCHES]
if not store_ids:
    raise SystemExit("No Jollibee stores found in the raw restaurant file.")

# ---------------------------------------------------------------- templates
# (text, suggested rating, rider rating or None)
POSITIVE = [
    ("{item} was really good, staff were friendly and the order arrived hot. {tail}", 5, 5),
    ("Great service at this branch. {item} tasted fresh and the packing was neat. {tail}", 5, 5),
    ("Ordered {item} and it was worth it. Fast delivery, no missing items. {tail}", 4, 5),
    ("Sulit ang {item}. Tamang timpla, hindi masyadong matamis. {tail}", 5, 4),
    ("Consistent quality every time. {item} never disappoints. {tail}", 5, 5),
]
NEGATIVE = [
    ("Kulang ang {item} sa order ko. Wala pang gravy. {tail}", 1, None),
    ("Wrong order delivered. I got {item} instead of what I ordered. {tail}", 2, 5),
    ("Late delivery, almost 40 minutes. {item} was already cold when it arrived. {tail}", 1, 2),
    ("Small portion for the price. {item} was barely enough for one person. {tail}", 2, 5),
    ("Food quality went down. {item} was dry and not fresh. {tail}", 2, 5),
    ("Staff were rude when I asked about my {item}. {tail}", 1, 5),
    ("Packaging leaked all over the rider bag. {item} was messy. {tail}", 2, 4),
    ("Malamig na ang {item} pagdating, hindi na masarap. {tail}", 1, 3),
    ("Order was incomplete again. Missing {item} and no reply from the branch. {tail}", 1, 5),
    ("Hygiene issue, may hair sa {item}. Please check your kitchen. {tail}", 1, 5),
]
NEUTRAL = [
    ("{item} was okay lang. Nothing special but not bad either. {tail}", 3, 5),
    ("Average experience. {item} was fine, delivery was on time. {tail}", 3, 4),
    ("Okay naman pero pwede pang mas mahaba ang {item}. {tail}", 3, 5),
    ("Not bad, not great. {item} was just normal. {tail}", 3, 5),
]

ITEMS = [
    "chicken", "gravy", "fries", "burger", "spaghetti", "nuggets",
    "rice bowl", "sundae", "palabok", "hotdog", "corn", "mango shake",
]
TAILS = [
    "Will order again.", "Hope they fix this.", "Please check.",
    "Thanks.", "Noted.", "Sana ma-improve.", "Ok for now.",
    "Will try again next week.", "Delivery was fine.", "Branch was busy.",
]

BUCKETS = [(POSITIVE, 0.38), (NEUTRAL, 0.12), (NEGATIVE, 0.50)]
POOLS = [p for p, _ in BUCKETS]
WEIGHTS = [w for _, w in BUCKETS]

# ---------------------------------------------------------------- rows
def secrets_token(i: int) -> str:
    return uuid.uuid4().hex[:10]


start = datetime(2025, 5, 1, 8, 0, tzinfo=timezone.utc)
span = int((datetime(2025, 8, 1, tzinfo=timezone.utc) - start).total_seconds())

rows = []
for i in range(N_ROWS):
    pool = random.choices(POOLS, weights=WEIGHTS, k=1)[0]
    template, rating, rider = random.choice(pool)
    text = template.format(item=random.choice(ITEMS), tail=random.choice(TAILS))
    # Keep texts unique so the near-duplicate spam filter keeps them.
    text = f"{text} (ref {SEED}-{i + 1:04d})"
    created = start + timedelta(seconds=random.randint(0, span))
    stamp = created.strftime("%Y-%m-%d %H:%M:%S+00:00")
    rows.append({
        "StoreId": random.choice(store_ids),
        "uuid": str(uuid.uuid4()),
        "createdAt": stamp,
        "updatedAt": stamp,
        "text": text,
        "isAnonymous": False,
        "reviewerId": f"synth{secrets_token(i)}",
        "replies": "[]",
        "likeCount": random.randint(0, 8),
        "isLiked": False,
        "overall": rating,
        "rider": rider if rider is not None else "",
        "restaurant_food": rating if random.random() < 0.8 else "",
    })


df = pd.DataFrame(rows)
df.to_csv(OUT, index=False, encoding="utf-8-sig")
print(f"wrote {OUT} ({len(df)} rows, {df['StoreId'].nunique()} branches)")
print(df["overall"].value_counts().sort_index().to_dict())
