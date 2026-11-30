"""Star Schema Data Warehouse builder in PySpark."""

from typing import Dict
from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F


def build_star_schema(spark: SparkSession, clean_df: DataFrame) -> Dict[str, DataFrame]:
    """
    Transform the cleaned fitness DataFrame into a Star Schema:
      - Dim_Date
      - Dim_Activity
      - Dim_User
      - Fact_Fitness_Activity
    Registers each table as a cached Spark SQL temporary view.
    """
    # 1. Dim_Date
    dim_date = (
        clean_df.select("date")
        .distinct()
        .withColumn("date_key", F.date_format(F.col("date"), "yyyyMMdd").cast("int"))
        .withColumn("year", F.year(F.col("date")))
        .withColumn("quarter", F.quarter(F.col("date")))
        .withColumn("month", F.month(F.col("date")))
        .withColumn("month_name", F.date_format(F.col("date"), "MMM"))
        .withColumn("year_month", F.date_format(F.col("date"), "yyyy-MM"))
        .withColumn("week_of_year", F.weekofyear(F.col("date")))
        .withColumn("day_of_month", F.dayofmonth(F.col("date")))
        .withColumn("day_of_week", F.dayofweek(F.col("date")))
        .withColumn("day_name", F.date_format(F.col("date"), "EEE"))
        .withColumn("is_weekend", F.dayofweek(F.col("date")).isin([1, 7]))
        .orderBy("date_key")
    )

    # 2. Dim_Activity
    activity_window = Window.orderBy("workout_type")
    dim_activity = (
        clean_df.select("workout_type")
        .distinct()
        .withColumn("activity_key", F.row_number().over(activity_window))
        .withColumn("is_rest_day", F.col("workout_type") == F.lit("Rest / Unspecified"))
        .withColumn(
            "activity_category",
            F.when(F.col("workout_type").isin(["Running", "Cycling", "Swimming"]), "Cardio")
            .when(F.col("workout_type") == "Gym Workout", "Strength & Conditioning")
            .when(F.col("workout_type").isin(["Walking", "Yoga"]), "Low Impact & Mobility")
            .otherwise("Rest / Unspecified"),
        )
        .select("activity_key", "workout_type", "activity_category", "is_rest_day")
    )

    # 3. Dim_User (aggregated behavioral profile per user_id)
    user_workout_counts = (
        clean_df.groupBy("user_id", "workout_type")
        .count()
        .withColumn(
            "rn",
            F.row_number().over(
                Window.partitionBy("user_id").orderBy(F.desc("count"), F.asc("workout_type"))
            ),
        )
        .filter(F.col("rn") == 1)
        .select("user_id", F.col("workout_type").alias("primary_workout_type"))
    )

    dim_user = (
        clean_df.groupBy("user_id")
        .agg(
            F.count("*").alias("total_records"),
            F.round(F.avg("steps"), 1).alias("avg_daily_steps"),
            F.round(F.avg("calories_burned"), 1).alias("avg_calories_burned"),
            F.round(F.avg("distance_km"), 2).alias("avg_distance_km"),
            F.round(F.avg("active_minutes"), 1).alias("avg_active_minutes"),
            F.round(F.avg("sleep_hours"), 2).alias("avg_sleep_hours"),
            F.round(F.avg("heart_rate_avg"), 1).alias("avg_heart_rate"),
        )
        .join(user_workout_counts, on="user_id", how="left")
        .withColumn(
            "user_activity_tier",
            F.when(F.col("avg_daily_steps") >= 15500, "High Performer")
            .when(F.col("avg_daily_steps") >= 14500, "Consistent Mover")
            .otherwise("Moderate Mover"),
        )
        .orderBy("user_id")
    )

    # 4. Fact_Fitness_Activity
    fact_df = (
        clean_df.join(dim_activity.select("activity_key", "workout_type"), on="workout_type", how="left")
        .withColumn("date_key", F.date_format(F.col("date"), "yyyyMMdd").cast("int"))
        .withColumn("fact_id", F.monotonically_increasing_id())
        .select(
            "fact_id",
            "user_id",
            "date_key",
            "activity_key",
            "weather_conditions",
            "location",
            "mood",
            "steps",
            "calories_burned",
            "distance_km",
            "active_minutes",
            "sleep_hours",
            "heart_rate_avg",
            "calories_per_minute",
            "activity_level",
            "sleep_category",
            "heart_rate_zone",
        )
    )

    tables = {
        "Dim_Date": dim_date,
        "Dim_Activity": dim_activity,
        "Dim_User": dim_user,
        "Fact_Fitness_Activity": fact_df,
    }

    for name, table_df in tables.items():
        table_df.cache()
        table_df.createOrReplaceTempView(name)

    return tables
