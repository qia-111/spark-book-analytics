import sys, os
from pyspark.sql import SparkSession
spark = SparkSession.builder.master("local[2]").appName("book-test").getOrCreate()
print("spark", spark.version, "python", sys.version)
spark.range(3).show()
spark.stop()
