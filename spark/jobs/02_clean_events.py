# -*- coding: utf-8 -*-
"""ODS -> DWD: clean events and join book/user dimensions."""
from __future__ import annotations

from pathlib import Path
import sys

from pyspark.sql import functions as F

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from utils.common import RAW, WAREHOUSE, spark_session  # noqa: E402


def main():
    spark = spark_session("book-dwd-events")
    books = spark.read.parquet(str(WAREHOUSE / "dwd" / "books")).select(
        "book_id", "title", "category", "price_gbp", "rating", "price_band"
    )
    users = spark.read.csv(str(RAW / "users.csv"), header=True, inferSchema=True)
    events = (
        spark.read.csv(str(RAW / "events.csv"), header=True, inferSchema=True)
        .withColumn("event_time", F.to_timestamp("event_time", "yyyy-MM-dd HH:mm:ss"))
        .withColumn("amount", F.col("amount").cast("double"))
        .withColumn("quantity", F.col("quantity").cast("int"))
        .dropna(subset=["event_time", "user_id", "book_id"])
        .withColumn("event_date", F.to_date("event_time"))
        .withColumn("month", F.date_format("event_time", "yyyy-MM"))
        .withColumn("weekday", F.date_format("event_time", "E"))
        .withColumn("hour", F.hour("event_time"))
        .withColumn("is_purchase", F.when(F.col("event_type") == "purchase", 1).otherwise(0))
    )
    dim_users = users.select("user_id", "activity", "price_sensitivity")
    dwd = (
        events.join(books, "book_id", "left")
        .join(dim_users, "user_id", "left")
        .select(
            "event_id", "user_id", "book_id", "title", "category", "event_time",
            "event_date", "month", "weekday", "hour", "event_type", "channel",
            "quantity", "amount", "is_purchase", "price_gbp", "rating",
            "price_band", "activity", "price_sensitivity",
        )
    )
    out = WAREHOUSE / "dwd" / "events"
    dwd.write.mode("overwrite").partitionBy("month").parquet(str(out))
    print("dwd_events:", dwd.count(), "path:", out)
    dwd.groupBy("event_type").count().orderBy(F.desc("count")).show()
    spark.stop()


if __name__ == "__main__":
    main()
