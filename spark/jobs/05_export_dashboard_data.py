# -*- coding: utf-8 -*-
"""Collect ADS JSON files into a single dashboard payload."""
from __future__ import annotations

import json
from pathlib import Path
import sys

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from utils.common import ADS, RAW, WEB_DATA  # noqa: E402


def load(name, default):
    p = ADS / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def main():
    WEB_DATA.mkdir(parents=True, exist_ok=True)
    payload = {
        "overview": load("overview.json", [{}])[0],
        "category": load("category.json", []),
        "price": load("price.json", []),
        "rating": load("rating.json", []),
        "trend": load("trend.json", []),
        "top_books": load("top_books.json", []),
        "channel": load("channel.json", []),
        "event_types": load("event_types.json", []),
        "rfm": load("rfm_clusters.json", {"clusters": []}),
    }
    books = pd.read_csv(RAW / "books.csv")
    books["category"] = books["category"].replace({"Default": "综合", "Add a comment": "互动"})
    book_cols = ["book_id", "title", "category", "price_gbp", "rating", "stock"]
    payload["books"] = json.loads(books[book_cols].to_json(orient="records", force_ascii=False))
    (WEB_DATA / "dashboard.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("wrote", WEB_DATA / "dashboard.json", "bytes:", (WEB_DATA / "dashboard.json").stat().st_size)
    print("sections:", {k: len(v) if isinstance(v, list) else "object" for k, v in payload.items()})


if __name__ == "__main__":
    main()
