"""PySpark data ingestion, validation, cleaning, and feature enrichment."""

from dataclasses import dataclass
from typing import Dict, Any
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import (
    DateType,
    DoubleType,
    IntegerType,
    StringType,
    StructField,
    StructType,
)


RAW_FITNESS_SCHEMA = StructType(
    [
        StructField("user_id", IntegerType(), True),
        StructField("date", StringType(), True),
        StructField("steps", IntegerType(), True),
        StructField("calories_burned", DoubleType(), True),
        StructField("distance_km", DoubleType(), True),
        StructField("active_minutes", IntegerType(), True),
        StructField("sleep_hours", DoubleType(), True),
        StructField("heart_rate_avg", IntegerType(), True),
        StructField("workout_type", StringType(), True),
        StructField("weather_conditions", StringType(), True),
        StructField("location", StringType(), True),
        StructField("mood", StringType(), True),
    ]
)


@dataclass
class DataQualityReport:
    """Summary of raw ingestion and PySpark cleaning transformations."""

    raw_row_count: int
    cleaned_row_count: int
    duplicates_removed: int
    invalid_rows_removed: int
    missing_values_before: Dict[str, int]
    missing_values_after: Dict[str, int]
    workout_nulls_imputed: int
    date_min: str
    date_max: str
    distinct_users: int


def load_and_clean_fitness_data(
    spark: SparkSession, csv_path: str
) -> tuple[DataFrame, DataQualityReport]:
    """Read the raw Kaggle CSV with an explicit schema, clean, and enrich it in PySpark."""
    raw_df = spark.read.csv(
        csv_path,
        header=True,
        schema=RAW_FITNESS_SCHEMA,
        mode="DROPMALFORMED",
    )
    raw_df.cache()
    raw_count = raw_df.count()

    # Compute missing value counts in a single Spark pass (including literal 'None'/'NULL'/'NaN' strings)
    null_exprs = [
        F.sum(
            F.when(
                F.col(c).isNull()
                | F.lower(F.trim(F.col(c).cast("string"))).isin(["", "none", "null", "nan"]),
                1,
            ).otherwise(0)
        ).alias(c)
        for c in raw_df.columns
    ]
    missing_before_row = raw_df.agg(*null_exprs).collect()[0].asDict()
    missing_before = {k: int(v or 0) for k, v in missing_before_row.items()}

    # Parse date, trim strings, and standardize missing/'None' workout_type as 'Rest / Unspecified'
    df = (
        raw_df.withColumn("date", F.to_date(F.trim(F.col("date")), "yyyy-MM-dd"))
        .withColumn("workout_type_raw", F.trim(F.col("workout_type")))
        .withColumn(
            "workout_type",
            F.when(
                F.col("workout_type_raw").isNull()
                | F.lower(F.col("workout_type_raw")).isin(["", "none", "null", "nan"]),
                F.lit("Rest / Unspecified"),
            ).otherwise(F.col("workout_type_raw")),
        )
        .drop("workout_type_raw")
        .withColumn("weather_conditions", F.trim(F.col("weather_conditions")))
        .withColumn("location", F.trim(F.col("location")))
        .withColumn("mood", F.trim(F.col("mood")))
    )

    # Remove exact duplicate records
    before_dedup = df.count()
    df = df.dropDuplicates()
    after_dedup = df.count()
    duplicates_removed = before_dedup - after_dedup

    # Filter out structurally invalid rows (null keys/dates or physically impossible negatives)
    df = df.filter(
        F.col("user_id").isNotNull()
        & F.col("date").isNotNull()
        & (F.col("steps") >= 0)
        & (F.col("calories_burned") >= 0)
        & (F.col("distance_km") >= 0)
        & (F.col("active_minutes") >= 0)
        & (F.col("sleep_hours") >= 0)
        & (F.col("heart_rate_avg") > 0)
    )

    # Derived analytical columns grounded strictly in existing measurements
    df = (
        df.withColumn(
            "calories_per_minute",
            F.when(
                F.col("active_minutes") > 0,
                F.round(F.col("calories_burned") / F.col("active_minutes"), 2),
            ).otherwise(F.lit(0.0)),
        )
        .withColumn(
            "activity_level",
            F.when(F.col("steps") < 5000, "Sedentary (<5k)")
            .when(F.col("steps") < 10000, "Lightly Active (5k-10k)")
            .when(F.col("steps") < 15000, "Active (10k-15k)")
            .otherwise("Highly Active (15k+)"),
        )
        .withColumn(
            "sleep_category",
            F.when(F.col("sleep_hours") < 6.0, "Insufficient (<6h)")
            .when(F.col("sleep_hours") <= 8.0, "Optimal (6-8h)")
            .otherwise("Extended (>8h)"),
        )
        .withColumn(
            "heart_rate_zone",
            F.when(F.col("heart_rate_avg") < 100, "Light (<100 bpm)")
            .when(F.col("heart_rate_avg") < 140, "Moderate (100-139 bpm)")
            .otherwise("Vigorous (140+ bpm)"),
        )
    )

    df.cache()
    cleaned_count = df.count()
    invalid_removed = after_dedup - cleaned_count

    null_exprs_after = [
        F.sum(F.when(F.col(c).isNull(), 1).otherwise(0)).alias(c)
        for c in raw_df.columns
    ]
    missing_after_row = df.agg(*null_exprs_after).collect()[0].asDict()
    missing_after = {k: int(v or 0) for k, v in missing_after_row.items()}

    bounds = df.agg(
        F.min("date").alias("min_d"),
        F.max("date").alias("max_d"),
        F.countDistinct("user_id").alias("users"),
    ).collect()[0]

    raw_df.unpersist()

    report = DataQualityReport(
        raw_row_count=raw_count,
        cleaned_row_count=cleaned_count,
        duplicates_removed=duplicates_removed,
        invalid_rows_removed=invalid_removed,
        missing_values_before=missing_before,
        missing_values_after=missing_after,
        workout_nulls_imputed=missing_before.get("workout_type", 0),
        date_min=str(bounds["min_d"]),
        date_max=str(bounds["max_d"]),
        distinct_users=int(bounds["users"]),
    )
    return df, report
