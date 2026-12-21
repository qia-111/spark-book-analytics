# -*- coding: utf-8 -*-
"""DWD -> DWS/ADS: Spark SQL business analysis for the dashboard."""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
import sys

from pyspark.sql import functions as F

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from utils.common import ADS, WAREHOUSE, spark_session  # noqa: E402


def write_json(name, rows):
    ADS.mkdir(parents=True, exist_ok=True)
    Path(ADS / name).write_text(
        json.dumps(rows, ensure_ascii=False, indent=2, default=str), encoding="utf-8"
    )
    print(name, len(rows))


def main():
    spark = spark_session("book-sales-analysis")
    books = spark.read.parquet(str(WAREHOUSE / "dwd" / "books"))
    events = spark.read.parquet(str(WAREHOUSE / "dwd" / "events"))
    purchases = events.filter(F.col("event_type") == "purchase")

    books.createOrReplaceTempView("books")
    events.createOrReplaceTempView("events")
    purchases.createOrReplaceTempView("purchases")

    overview = spark.sql("""
        SELECT
          (SELECT COUNT(*) FROM books) AS total_books,
          (SELECT COUNT(DISTINCT category) FROM books) AS total_categories,
          (SELECT COUNT(DISTINCT user_id) FROM events) AS total_users,
          (SELECT COUNT(*) FROM events) AS total_events,
          (SELECT COUNT(*) FROM purchases) AS total_orders,
          (SELECT ROUND(SUM(quantity), 0) FROM purchases) AS total_units,
          (SELECT ROUND(SUM(amount), 2) FROM purchases) AS total_revenue,
          (SELECT ROUND(AVG(price_gbp), 2) FROM books) AS avg_price,
          (SELECT ROUND(AVG(rating), 2) FROM books) AS avg_rating
    """).collect()[0].asDict()
    write_json("overview.json", [overview])

    # category: book attributes + sales
    cat_books = spark.sql("""
        SELECT category, COUNT(*) AS book_count,
               ROUND(AVG(price_gbp), 2) AS avg_price,
               ROUND(AVG(rating), 2) AS avg_rating
        FROM books GROUP BY category
    """)
    cat_sales = spark.sql("""
        SELECT category,
               COUNT(*) AS orders,
               SUM(quantity) AS units,
               ROUND(SUM(amount), 2) AS revenue,
               COUNT(DISTINCT user_id) AS buyers
        FROM purchases GROUP BY category
    """)
    category = cat_books.join(cat_sales, "category", "left").fillna(0)
    category = category.orderBy(F.desc("revenue"))
    category.write.mode("overwrite").parquet(str(WAREHOUSE / "dws" / "category_sales"))
    write_json("category.json", [r.asDict() for r in category.collect()])

    price = spark.sql("""
        SELECT b.price_band,
               COUNT(DISTINCT b.book_id) AS book_count,
               COUNT(p.event_id) AS orders,
               COALESCE(SUM(p.quantity), 0) AS units,
               ROUND(COALESCE(SUM(p.amount), 0), 2) AS revenue
        FROM books b LEFT JOIN purchases p ON b.book_id = p.book_id
        GROUP BY b.price_band
    """).orderBy("price_band")
    price.write.mode("overwrite").parquet(str(WAREHOUSE / "dws" / "price_distribution"))
    write_json("price.json", [r.asDict() for r in price.collect()])

    rating = spark.sql("""
        SELECT b.rating,
               COUNT(DISTINCT b.book_id) AS book_count,
               COUNT(p.event_id) AS orders,
               ROUND(COALESCE(SUM(p.amount), 0), 2) AS revenue
        FROM books b LEFT JOIN purchases p ON b.book_id = p.book_id
        GROUP BY b.rating ORDER BY b.rating
    """)
    rating.write.mode("overwrite").parquet(str(WAREHOUSE / "dws" / "rating_distribution"))
    write_json("rating.json", [r.asDict() for r in rating.collect()])

    trend = spark.sql("""
        SELECT month,
               COUNT(*) AS orders,
               SUM(quantity) AS units,
               ROUND(SUM(amount), 2) AS revenue,
               COUNT(DISTINCT user_id) AS buyers
        FROM purchases GROUP BY month ORDER BY month
    """)
    trend.write.mode("overwrite").parquet(str(WAREHOUSE / "dws" / "monthly_sales"))
    write_json("trend.json", [r.asDict() for r in trend.collect()])

    top_books = spark.sql("""
        SELECT b.book_id, b.title, b.category, b.price_gbp, b.rating,
               COUNT(p.event_id) AS orders,
               SUM(p.quantity) AS units,
               ROUND(SUM(p.amount), 2) AS revenue
        FROM purchases p JOIN books b ON p.book_id = b.book_id
        GROUP BY b.book_id, b.title, b.category, b.price_gbp, b.rating
        ORDER BY revenue DESC
        LIMIT 20
    """)
    top_books.write.mode("overwrite").parquet(str(WAREHOUSE / "dws" / "top_books"))
    write_json("top_books.json", [r.asDict() for r in top_books.collect()])

    channel = spark.sql("""
        SELECT channel,
               COUNT(*) AS orders,
               SUM(quantity) AS units,
               ROUND(SUM(amount), 2) AS revenue,
               ROUND(100.0 * SUM(amount) / (SELECT SUM(amount) FROM purchases), 2) AS revenue_share
        FROM purchases GROUP BY channel ORDER BY revenue DESC
    """)
    write_json("channel.json", [r.asDict() for r in channel.collect()])

    event_types = spark.sql("""
        SELECT event_type, COUNT(*) AS events, ROUND(SUM(amount), 2) AS amount
        FROM events GROUP BY event_type ORDER BY events DESC
    """)
    write_json("event_types.json", [r.asDict() for r in event_types.collect()])

    print("overview:", overview)
    hold = int(os.getenv("SPARK_HOLD_SECONDS", "0"))
    if hold > 0:
        print(f"holding Spark application UI for {hold}s ...", flush=True)
        time.sleep(hold)
    spark.stop()


if __name__ == "__main__":
    main()
