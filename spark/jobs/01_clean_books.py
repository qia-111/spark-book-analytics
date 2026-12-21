# -*- coding: utf-8 -*-
"""ODS -> DWD: clean and enrich book metadata."""
from __future__ import annotations

from pathlib import Path
import sys

from pyspark.sql import functions as F

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from utils.common import RAW, WAREHOUSE, spark_session  # noqa: E402


def main():
    spark = spark_session("book-dwd-books")
    books = (
        spark.read.csv(str(RAW / "books.csv"), header=True, inferSchema=True)
        .dropDuplicates(["upc"])
        .dropna(subset=["title", "category", "price_gbp"])
        .withColumn(
            "category",
            F.when(F.col("category") == "Default", "综合")
            .when(F.col("category") == "Add a comment", "互动")
            .otherwise(F.col("category")),
        )
        .withColumn("price_gbp", F.round(F.col("price_gbp").cast("double"), 2))
        .withColumn("rating", F.col("rating").cast("int"))
        .withColumn("reviews", F.coalesce(F.col("reviews").cast("int"), F.lit(0)))
        .withColumn("stock", F.coalesce(F.col("stock").cast("int"), F.lit(0)))
        .withColumn(
            "price_band",
            F.when(F.col("price_gbp") < 20, "低于£20")
            .when(F.col("price_gbp") < 40, "£20-40")
            .otherwise("£40以上"),
        )
        .withColumn(
            "rating_label",
            F.when(F.col("rating") >= 4, "高评分")
            .when(F.col("rating") == 3, "中评分")
            .otherwise("低评分"),
        )
        .withColumn("stock_status", F.when(F.col("stock") > 0, "有库存").otherwise("缺货"))
    )
    out = WAREHOUSE / "dwd" / "books"
    books.write.mode("overwrite").parquet(str(out))
    print("dwd_books:", books.count(), "path:", out)
    books.groupBy("category").count().orderBy(F.desc("count")).show(5, truncate=False)
    spark.stop()


if __name__ == "__main__":
    main()
