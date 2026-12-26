# -*- coding: utf-8 -*-
"""Shared paths and Spark session for the book analytics project."""
from __future__ import annotations

from pathlib import Path

from pyspark.sql import SparkSession

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
WAREHOUSE = ROOT / "data" / "warehouse"
ADS = WAREHOUSE / "ads"
WEB_DATA = ROOT / "web" / "public" / "data"


def spark_session(app_name: str) -> SparkSession:
    spark = (
        SparkSession.builder
        .master("local[2]")
        .appName(app_name)
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.ui.enabled", "false")
        .config("spark.sql.warehouse.dir", str(WAREHOUSE / "spark-warehouse"))
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")
    return spark
