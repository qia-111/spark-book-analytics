# -*- coding: utf-8 -*-
"""Crawl all 1,000 books from books.toscrape.com and store a clean CSV.

The site is a public sandbox intended for scraping practice.
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin

import pandas as pd
import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE = "https://books.toscrape.com/"
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "raw"
RATING_MAP = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0 Safari/537.36 course-project/1.0"
    ),
    "Accept-Language": "en-US,en;q=0.8",
}
_local = threading.local()


def session() -> requests.Session:
    s = getattr(_local, "session", None)
    if s is None:
        s = requests.Session()
        retry = Retry(total=3, backoff_factor=0.4, status_forcelist=(429, 500, 502, 503, 504))
        s.mount("https://", HTTPAdapter(max_retries=retry, pool_connections=16, pool_maxsize=16))
        s.headers.update(HEADERS)
        _local.session = s
    return s


def get(url: str) -> str:
    r = session().get(url, timeout=30)
    r.raise_for_status()
    r.encoding = "utf-8"
    return r.text


def clean_price(text: str) -> float:
    value = re.sub(r"[^\d.]", "", text.replace(",", ""))
    return round(float(value), 2)


def clean_int(text: str, default: int = 0) -> int:
    match = re.search(r"\d+", text or "")
    return int(match.group()) if match else default


def rating(classes: list[str]) -> int:
    for name, value in RATING_MAP.items():
        if name in classes:
            return value
    return 0


def category_links(html: str) -> list[tuple[str, str]]:
    soup = BeautifulSoup(html, "html.parser")
    result = []
    for a in soup.select("div.side_categories ul li ul li a"):
        result.append((a.get_text(" ", strip=True), urljoin(BASE, a.get("href", ""))))
    return result


def parse_list(html: str, page_url: str, category: str) -> tuple[list[dict], str | None]:
    soup = BeautifulSoup(html, "html.parser")
    books = []
    for card in soup.select("article.product_pod"):
        link = card.select_one("h3 a")
        if not link:
            continue
        books.append(
            {
                "title": (link.get("title") or link.get_text(" ", strip=True)).strip(),
                "category": category,
                "price_gbp": clean_price(card.select_one(".price_color").get_text(strip=True)),
                "rating": rating(card.select_one("p.star-rating").get("class", [])),
                "availability": card.select_one(".availability").get_text(" ", strip=True),
                "stock": clean_int(card.select_one(".availability").get_text(" ", strip=True)),
                "url": urljoin(page_url, link.get("href", "")),
            }
        )
    nxt = soup.select_one("li.next a")
    return books, urljoin(page_url, nxt.get("href")) if nxt else None


def parse_detail(item: dict) -> dict:
    soup = BeautifulSoup(get(item["url"]), "html.parser")
    info = {}
    for row in soup.select("table.table-striped tr"):
        th, td = row.select_one("th"), row.select_one("td")
        if th and td:
            info[th.get_text(" ", strip=True)] = td.get_text(" ", strip=True)
    item = dict(item)
    item["reviews"] = clean_int(info.get("Number of reviews", "0"))
    item["upc"] = info.get("UPC", "")
    if info.get("Availability"):
        item["availability"] = info["Availability"]
        item["stock"] = clean_int(info["Availability"])
    return item


def crawl() -> pd.DataFrame:
    DATA.mkdir(parents=True, exist_ok=True)
    home = get(BASE)
    cats = category_links(home)
    print(f"categories: {len(cats)}", flush=True)
    listed: list[dict] = []
    for i, (name, url) in enumerate(cats, 1):
        page_url = url
        count = 0
        while page_url:
            html = get(page_url)
            books, nxt = parse_list(html, page_url, name)
            listed.extend(books)
            count += len(books)
            page_url = nxt
        print(f"[{i:02d}/{len(cats)}] {name}: {count} books", flush=True)
    # dedupe by URL
    unique = {b["url"]: b for b in listed}
    items = list(unique.values())
    print(f"listed: {len(items)}", flush=True)

    results: list[dict] = []
    with ThreadPoolExecutor(max_workers=12) as pool:
        futures = {pool.submit(parse_detail, item): item for item in items}
        for i, fut in enumerate(as_completed(futures), 1):
            try:
                results.append(fut.result())
            except Exception as exc:
                print(f"detail failed: {futures[fut]['url']} {exc}", flush=True)
            if i % 100 == 0:
                print(f"details: {i}/{len(items)}", flush=True)

    df = pd.DataFrame(results)
    df = df.drop_duplicates(subset=["url"])
    df.insert(0, "book_id", range(1, len(df) + 1))
    df["price_gbp"] = pd.to_numeric(df["price_gbp"], errors="coerce")
    df["rating"] = pd.to_numeric(df["rating"], errors="coerce").fillna(0).astype(int)
    df["reviews"] = pd.to_numeric(df["reviews"], errors="coerce").fillna(0).astype(int)
    df["stock"] = pd.to_numeric(df["stock"], errors="coerce").fillna(0).astype(int)
    df["scraped_at"] = datetime.now().astimezone().isoformat(timespec="seconds")
    df = df.sort_values(["category", "book_id"]).reset_index(drop=True)
    df["rank"] = range(1, len(df) + 1)
    df = df[["book_id", "rank", "title", "category", "price_gbp", "rating", "reviews",
             "stock", "availability", "upc", "url", "scraped_at"]]
    df.to_csv(DATA / "books.csv", index=False, encoding="utf-8-sig")
    with sqlite3.connect(DATA / "books.db") as conn:
        df.to_sql("books", conn, if_exists="replace", index=False)
    summary = {
        "total_books": int(len(df)),
        "categories": int(df["category"].nunique()),
        "price_gbp": {
            "min": float(df["price_gbp"].min()),
            "max": float(df["price_gbp"].max()),
            "mean": round(float(df["price_gbp"].mean()), 2),
        },
        "rating_counts": {str(k): int(v) for k, v in df["rating"].value_counts().sort_index().items()},
        "reviews_total": int(df["reviews"].sum()),
        "missing_values": {c: int(df[c].isna().sum()) for c in df.columns},
        "scraped_at": df["scraped_at"].iloc[0],
    }
    (DATA / "books_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return df


if __name__ == "__main__":
    crawl()
