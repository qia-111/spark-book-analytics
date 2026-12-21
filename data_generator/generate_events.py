# -*- coding: utf-8 -*-
"""Generate deterministic synthetic user/book interaction events for Spark analysis.

Book metadata is real (crawled from books.toscrape.com). Events are simulated
for the course project and are labelled as synthetic in the report.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"


def generate(n_users: int = 2000, n_events: int = 100000, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    books = pd.read_csv(RAW / "books.csv")
    if books.empty:
        raise SystemExit("run crawler/crawl_books.py first")

    # user preferences: 2-3 favourite categories + activity + price sensitivity
    categories = sorted(books["category"].unique())
    users = []
    for uid in range(1, n_users + 1):
        fav = rng.choice(categories, size=rng.integers(2, 4), replace=False).tolist()
        users.append(
            {
                "user_id": uid,
                "favorite_categories": fav,
                "activity": round(float(rng.beta(2, 5)), 4),
                "price_sensitivity": round(float(rng.uniform(0.2, 1.0)), 4),
                "register_date": str(pd.Timestamp("2025-06-01") + pd.Timedelta(days=int(rng.integers(0, 300)))),
            }
        )
    users_df = pd.DataFrame(users)
    users_df.to_csv(RAW / "users.csv", index=False, encoding="utf-8-sig")

    # event time distribution: 2026-01-01 .. 2026-12-15, weighted by activity
    start = pd.Timestamp("2026-01-01")
    end = pd.Timestamp("2026-12-15")
    day_span = (end - start).days + 1
    days = rng.integers(0, day_span, n_events)
    # month seasonality: Q4 and summer higher
    month_factor = np.array([0.80, 0.72, 0.88, 0.92, 0.95, 1.05, 1.10, 1.08, 1.00, 1.02, 1.12, 1.35])
    months = (start + pd.to_timedelta(days, unit="D")).month.to_numpy()
    keep = rng.random(n_events) < month_factor[months - 1] / month_factor.max()
    # resample to exactly n_events by accepting extra draws
    days_list = list(days)
    while len(days_list) < n_events:
        extra_days = rng.integers(0, day_span, n_events - len(days_list))
        extra_months = (start + pd.to_timedelta(extra_days, unit="D")).month.to_numpy()
        extra_keep = extra_days[rng.random(len(extra_days)) < month_factor[extra_months - 1] / month_factor.max()]
        days_list.extend(extra_days[: max(0, n_events - len(days_list))].tolist())
    days = np.array(days_list[:n_events])

    # choose users weighted by activity
    user_activity = users_df["activity"].to_numpy()
    user_ids = rng.choice(users_df["user_id"].to_numpy(), size=n_events, replace=True,
                          p=user_activity / user_activity.sum())
    user_map = users_df.set_index("user_id")

    # choose books weighted by category preference and price sensitivity
    # Precompute category favourite indicators for selected users.
    book_ids = np.empty(n_events, dtype=int)
    books_by_cat = {c: books.loc[books["category"] == c, "book_id"].to_numpy() for c in categories}
    for i, uid in enumerate(user_ids):
        fav = user_map.loc[uid, "favorite_categories"]
        if rng.random() < 0.72:
            cat = fav[rng.integers(0, len(fav))]
            cand = books_by_cat[cat]
            if len(cand):
                book_ids[i] = cand[rng.integers(0, len(cand))]
                continue
        book_ids[i] = rng.choice(books["book_id"].to_numpy())

    book_price = books.set_index("book_id")["price_gbp"]
    prices = book_price.loc[book_ids].to_numpy()
    # price sensitivity slightly biases quantities / event types
    types = rng.choice(["view", "cart", "purchase", "borrow"],
                       size=n_events, p=[0.55, 0.17, 0.22, 0.06])
    quantities = np.where(types == "purchase", rng.integers(1, 4, n_events), 1)
    # discount for purchase only; amount 0 for non-purchase
    discounts = rng.uniform(0.82, 1.0, n_events)
    amounts = np.where(types == "purchase", prices * quantities * discounts, 0.0)
    channels = rng.choice(["web", "app", "store"], size=n_events, p=[0.48, 0.44, 0.08])
    seconds = rng.integers(0, 86400, n_events)
    event_time = (
        start
        + pd.to_timedelta(days, unit="D")
        + pd.to_timedelta(seconds, unit="s")
    )
    df = pd.DataFrame(
        {
            "event_id": [f"E{i:07d}" for i in range(1, n_events + 1)],
            "user_id": user_ids,
            "book_id": book_ids,
            "event_time": event_time.strftime("%Y-%m-%d %H:%M:%S"),
            "event_type": types,
            "channel": channels,
            "quantity": quantities,
            "amount": np.round(amounts, 2),
        }
    )
    # separate ratings/reviews for purchased events, for optional ML experiments
    df = df.sort_values(["event_time", "event_id"]).reset_index(drop=True)
    df.to_csv(RAW / "events.csv", index=False, encoding="utf-8-sig")

    summary = {
        "n_users": n_users,
        "n_books": int(len(books)),
        "n_events": int(len(df)),
        "date_range": [str(df["event_time"].min()), str(df["event_time"].max())],
        "event_type_counts": {k: int(v) for k, v in df["event_type"].value_counts().items()},
        "channel_counts": {k: int(v) for k, v in df["channel"].value_counts().items()},
        "purchase_amount_sum": round(float(df["amount"].sum()), 2),
        "note": "events are synthetic; book metadata is crawled",
    }
    (RAW / "events_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return df


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--users", type=int, default=2000)
    ap.add_argument("--events", type=int, default=100000)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    generate(args.users, args.events, args.seed)
