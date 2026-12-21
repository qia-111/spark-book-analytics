# -*- coding: utf-8 -*-
"""DWD -> RFM features -> Spark MLlib KMeans user segmentation."""
from __future__ import annotations

import json
from pathlib import Path
import sys

import setuptools  # Python 3.12 compatibility shim for PySpark MLlib's distutils import

from pyspark.ml import Pipeline
from pyspark.ml.clustering import KMeans
from pyspark.ml.evaluation import ClusteringEvaluator
from pyspark.ml.feature import StandardScaler, VectorAssembler
from pyspark.sql import functions as F
from pyspark.sql.types import DoubleType

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from utils.common import ADS, WAREHOUSE, spark_session  # noqa: E402


def main():
    spark = spark_session("book-rfm-kmeans")
    events = spark.read.parquet(str(WAREHOUSE / "dwd" / "events"))
    purchases = events.filter(F.col("event_type") == "purchase")
    ref = purchases.agg(F.max("event_time")).first()[0]
    rfm = (
        purchases.groupBy("user_id")
        .agg(
            F.max("event_time").alias("last_purchase"),
            F.count("*").alias("frequency"),
            F.round(F.sum("amount"), 2).alias("monetary"),
        )
        .withColumn("recency_days", F.datediff(F.lit(ref.date()), F.col("last_purchase").cast("date")))
        .select("user_id", "recency_days", "frequency", "monetary")
        .filter(F.col("frequency") > 0)
    )
    rfm.write.mode("overwrite").parquet(str(WAREHOUSE / "dws" / "user_rfm"))

    assembler = VectorAssembler(
        inputCols=["recency_days", "frequency", "monetary"], outputCol="features"
    )
    scaler = StandardScaler(
        inputCol="features", outputCol="scaled", withMean=True, withStd=True
    )
    kmeans = KMeans(k=4, seed=42, featuresCol="scaled", predictionCol="cluster")
    pipeline = Pipeline(stages=[assembler, scaler, kmeans])
    model = pipeline.fit(rfm)
    pred = model.transform(rfm)
    evaluator = ClusteringEvaluator(
        featuresCol="scaled", predictionCol="cluster", metricName="silhouette"
    )
    silhouette = float(evaluator.evaluate(pred))

    summary = (
        pred.groupBy("cluster")
        .agg(
            F.count("*").alias("users"),
            F.round(F.avg("recency_days"), 1).alias("avg_recency_days"),
            F.round(F.avg("frequency"), 2).alias("avg_frequency"),
            F.round(F.avg("monetary"), 2).alias("avg_monetary"),
            F.round(F.sum("monetary"), 2).alias("total_monetary"),
        )
        .collect()
    )
    clusters = [r.asDict() for r in summary]
    remaining = {c["cluster"]: c for c in clusters}
    high = max(remaining, key=lambda c: remaining[c]["avg_monetary"])
    remaining.pop(high, None)
    risk = max(remaining, key=lambda c: remaining[c]["avg_recency_days"])
    remaining.pop(risk, None)
    low = min(remaining, key=lambda c: remaining[c]["avg_monetary"])
    remaining.pop(low, None)
    active = next(iter(remaining)) if remaining else low
    names = {high: "高价值用户", risk: "流失风险用户", low: "低价值用户", active: "活跃用户"}
    for c in clusters:
        c["name"] = names.get(c["cluster"], "普通用户")

    # Save cluster labels per user for reproducibility.
    labeled = pred.select("user_id", "recency_days", "frequency", "monetary", "cluster")
    labeled.write.mode("overwrite").parquet(str(WAREHOUSE / "dws" / "user_clusters"))

    ADS.mkdir(parents=True, exist_ok=True)
    (ADS / "rfm_clusters.json").write_text(
        json.dumps(
            {
                "k": 4,
                "silhouette": round(silhouette, 4),
                "reference_date": str(ref.date()),
                "clusters": sorted(clusters, key=lambda x: -x["users"]),
            },
            ensure_ascii=False,
            indent=2,
            default=str,
        ),
        encoding="utf-8",
    )
    (ADS / "rfm_users.json").write_text(
        json.dumps([r.asDict() for r in labeled.collect()], ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )
    print("silhouette:", silhouette)
    print(json.dumps(clusters, ensure_ascii=False, indent=2, default=str))
    spark.stop()


if __name__ == "__main__":
    main()
