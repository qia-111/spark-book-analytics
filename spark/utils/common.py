# -*- coding: utf-8 -*-
"""Shared paths and Spark session for the book analytics project."""
from __future__ import annotations

import os
from pathlib import Path

from pyspark.sql import SparkSession

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
WAREHOUSE = ROOT / "data" / "warehouse"
ADS = WAREHOUSE / "ads"
WEB_DATA = ROOT / "web" / "public" / "data"


def spark_session(app_name: str) -> SparkSession:
    master = os.getenv("SPARK_MASTER", "local[2]")
    builder = (
        SparkSession.builder
        .master(master)
        .appName(app_name)
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.ui.enabled", "true" if os.getenv("SPARK_UI") == "1" else "false")
        .config("spark.ui.port", os.getenv("SPARK_UI_PORT", "4040"))
        .config("spark.sql.warehouse.dir", str(WAREHOUSE / "spark-warehouse"))
    )
    if master.startswith("spark://"):
        builder = builder.config("spark.driver.host", "127.0.0.1").config("spark.executor.memory", "700m")
    spark = builder.getOrCreate()
    spark.sparkContext.setLogLevel("WARN")
    return spark
