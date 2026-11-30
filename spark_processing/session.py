"""Spark session management for the Fitness and Wellness Data Analytics platform."""

import os
from functools import lru_cache
from pyspark.sql import SparkSession


def get_spark_session(app_name: str = "FitnessWellnessDataWarehouse") -> SparkSession:
    """Create or return the singleton SparkSession configured for local analytics."""
    os.environ.setdefault("PYSPARK_PYTHON", os.sys.executable)
    os.environ.setdefault("PYSPARK_DRIVER_PYTHON", os.sys.executable)

    spark = (
        SparkSession.builder.appName(app_name)
        .master("local[*]")
        .config("spark.sql.adaptive.enabled", "true")
        .config("spark.sql.shuffle.partitions", "8")
        .config("spark.driver.memory", "4g")
        .config("spark.ui.showConsoleProgress", "false")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")
    return spark
