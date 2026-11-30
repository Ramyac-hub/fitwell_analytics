"""Spark SQL query layer operating on the Star Schema temporary views."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import pandas as pd
from pyspark.sql import SparkSession


@dataclass
class FilterSpec:
    """Global sidebar filter selection applied across Spark SQL queries."""

    start_date: Optional[str] = None
    end_date: Optional[str] = None
    user_ids: List[int] = field(default_factory=list)
    workout_types: List[str] = field(default_factory=list)
    weather_conditions: List[str] = field(default_factory=list)
    locations: List[str] = field(default_factory=list)
    moods: List[str] = field(default_factory=list)


def _sql_escape(value: str) -> str:
    return value.replace("'", "''")


def build_where_clause(filters: Optional[FilterSpec]) -> str:
    """Build a safe SQL WHERE clause against aliases f (Fact), d (Dim_Date), a (Dim_Activity)."""
    if filters is None:
        return "1=1"
    clauses = ["1=1"]
    if filters.start_date:
        clauses.append(f"d.date >= DATE '{_sql_escape(filters.start_date)}'")
    if filters.end_date:
        clauses.append(f"d.date <= DATE '{_sql_escape(filters.end_date)}'")
    if filters.user_ids:
        ids_str = ", ".join(str(int(uid)) for uid in filters.user_ids)
        clauses.append(f"f.user_id IN ({ids_str})")
    if filters.workout_types:
        vals = ", ".join(f"'{_sql_escape(v)}'" for v in filters.workout_types)
        clauses.append(f"a.workout_type IN ({vals})")
    if filters.weather_conditions:
        vals = ", ".join(f"'{_sql_escape(v)}'" for v in filters.weather_conditions)
        clauses.append(f"f.weather_conditions IN ({vals})")
    if filters.locations:
        vals = ", ".join(f"'{_sql_escape(v)}'" for v in filters.locations)
        clauses.append(f"f.location IN ({vals})")
    if filters.moods:
        vals = ", ".join(f"'{_sql_escape(v)}'" for v in filters.moods)
        clauses.append(f"f.mood IN ({vals})")
    return " AND ".join(clauses)


def _base_join() -> str:
    return """
    FROM Fact_Fitness_Activity f
    INNER JOIN Dim_Date d ON f.date_key = d.date_key
    INNER JOIN Dim_Activity a ON f.activity_key = a.activity_key
    INNER JOIN Dim_User u ON f.user_id = u.user_id
    """


def get_filter_options(spark: SparkSession) -> Dict[str, object]:
    """Fetch distinct dimension values for sidebar filter controls."""
    bounds = spark.sql("SELECT MIN(date) AS min_d, MAX(date) AS max_d FROM Dim_Date").collect()[0]
    workouts = [r[0] for r in spark.sql("SELECT workout_type FROM Dim_Activity ORDER BY workout_type").collect()]
    weather = [r[0] for r in spark.sql("SELECT DISTINCT weather_conditions FROM Fact_Fitness_Activity ORDER BY 1").collect()]
    locations = [r[0] for r in spark.sql("SELECT DISTINCT location FROM Fact_Fitness_Activity ORDER BY 1").collect()]
    moods = [r[0] for r in spark.sql("SELECT DISTINCT mood FROM Fact_Fitness_Activity ORDER BY 1").collect()]
    users = [int(r[0]) for r in spark.sql("SELECT user_id FROM Dim_User ORDER BY user_id").collect()]
    return {
        "min_date": str(bounds["min_d"]),
        "max_date": str(bounds["max_d"]),
        "workout_types": workouts,
        "weather_conditions": weather,
        "locations": locations,
        "moods": moods,
        "user_ids": users,
    }


def get_executive_kpis(spark: SparkSession, filters: Optional[FilterSpec] = None) -> Dict[str, float]:
    """Compute core KPI metrics via Spark SQL."""
    where = build_where_clause(filters)
    sql = f"""
    SELECT
        COUNT(*) AS total_records,
        COUNT(DISTINCT f.user_id) AS total_users,
        ROUND(AVG(f.steps), 1) AS avg_steps,
        ROUND(AVG(f.calories_burned), 1) AS avg_calories,
        ROUND(AVG(f.distance_km), 2) AS avg_distance_km,
        ROUND(AVG(f.active_minutes), 1) AS avg_active_minutes,
        ROUND(AVG(f.sleep_hours), 2) AS avg_sleep_hours,
        ROUND(AVG(f.heart_rate_avg), 1) AS avg_heart_rate,
        SUM(f.steps) AS total_steps,
        ROUND(SUM(f.calories_burned), 0) AS total_calories
    {_base_join()}
    WHERE {where}
    """
    row = spark.sql(sql).collect()[0].asDict()
    return {k: (0 if v is None else v) for k, v in row.items()}


def get_activity_summary(spark: SparkSession, filters: Optional[FilterSpec] = None) -> pd.DataFrame:
    """Aggregate fitness metrics by workout_type and activity_category."""
    where = build_where_clause(filters)
    sql = f"""
    SELECT
        a.workout_type,
        a.activity_category,
        COUNT(*) AS record_count,
        ROUND(AVG(f.steps), 1) AS avg_steps,
        ROUND(AVG(f.calories_burned), 1) AS avg_calories,
        ROUND(AVG(f.distance_km), 2) AS avg_distance_km,
        ROUND(AVG(f.active_minutes), 1) AS avg_active_minutes,
        ROUND(AVG(f.heart_rate_avg), 1) AS avg_heart_rate,
        ROUND(AVG(f.sleep_hours), 2) AS avg_sleep_hours,
        ROUND(AVG(f.calories_per_minute), 2) AS avg_cal_per_min
    {_base_join()}
    WHERE {where}
    GROUP BY a.workout_type, a.activity_category
    ORDER BY record_count DESC
    """
    return spark.sql(sql).toPandas()


def get_activity_level_distribution(spark: SparkSession, filters: Optional[FilterSpec] = None) -> pd.DataFrame:
    """Distribution of records across daily step-based activity levels."""
    where = build_where_clause(filters)
    sql = f"""
    SELECT
        f.activity_level,
        COUNT(*) AS record_count,
        ROUND(AVG(f.calories_burned), 1) AS avg_calories,
        ROUND(AVG(f.heart_rate_avg), 1) AS avg_heart_rate
    {_base_join()}
    WHERE {where}
    GROUP BY f.activity_level
    ORDER BY record_count DESC
    """
    return spark.sql(sql).toPandas()


def get_calories_boxplot_stats(spark: SparkSession, filters: Optional[FilterSpec] = None) -> pd.DataFrame:
    """Compute exact min, Q1, median, Q3, max, mean, stddev of calories_burned per workout_type via Spark SQL."""
    where = build_where_clause(filters)
    sql = f"""
    SELECT
        a.workout_type,
        COUNT(*) AS record_count,
        ROUND(MIN(f.calories_burned), 2) AS min_val,
        ROUND(PERCENTILE_APPROX(f.calories_burned, 0.25, 10000), 2) AS q1,
        ROUND(PERCENTILE_APPROX(f.calories_burned, 0.50, 10000), 2) AS median_val,
        ROUND(PERCENTILE_APPROX(f.calories_burned, 0.75, 10000), 2) AS q3,
        ROUND(MAX(f.calories_burned), 2) AS max_val,
        ROUND(AVG(f.calories_burned), 2) AS mean_val,
        ROUND(STDDEV(f.calories_burned), 2) AS std_val
    {_base_join()}
    WHERE {where}
    GROUP BY a.workout_type
    ORDER BY median_val DESC
    """
    return spark.sql(sql).toPandas()


def get_steps_by_sleep_boxplot_stats(spark: SparkSession, filters: Optional[FilterSpec] = None) -> pd.DataFrame:
    """Compute exact steps distribution stats per sleep_category via Spark SQL."""
    where = build_where_clause(filters)
    sql = f"""
    SELECT
        f.sleep_category,
        COUNT(*) AS record_count,
        ROUND(MIN(f.steps), 1) AS min_val,
        ROUND(PERCENTILE_APPROX(f.steps, 0.25, 10000), 1) AS q1,
        ROUND(PERCENTILE_APPROX(f.steps, 0.50, 10000), 1) AS median_val,
        ROUND(PERCENTILE_APPROX(f.steps, 0.75, 10000), 1) AS q3,
        ROUND(MAX(f.steps), 1) AS max_val,
        ROUND(AVG(f.steps), 1) AS mean_val
    {_base_join()}
    WHERE {where}
    GROUP BY f.sleep_category
    ORDER BY mean_val DESC
    """
    return spark.sql(sql).toPandas()


def get_mood_sleep_heatmap(spark: SparkSession, filters: Optional[FilterSpec] = None) -> pd.DataFrame:
    """Cross-tabulate mood vs. sleep_category with average steps and record counts via Spark SQL."""
    where = build_where_clause(filters)
    sql = f"""
    SELECT
        f.mood,
        f.sleep_category,
        COUNT(*) AS record_count,
        ROUND(AVG(f.steps), 1) AS avg_steps,
        ROUND(AVG(f.calories_burned), 1) AS avg_calories
    {_base_join()}
    WHERE {where}
    GROUP BY f.mood, f.sleep_category
    ORDER BY f.mood, f.sleep_category
    """
    return spark.sql(sql).toPandas()


def get_monthly_trends(spark: SparkSession, filters: Optional[FilterSpec] = None) -> pd.DataFrame:
    """Monthly time-series aggregation via Spark SQL."""
    where = build_where_clause(filters)
    sql = f"""
    SELECT
        d.year_month,
        d.year,
        d.month,
        COUNT(*) AS record_count,
        ROUND(AVG(f.steps), 1) AS avg_steps,
        ROUND(AVG(f.calories_burned), 1) AS avg_calories,
        ROUND(AVG(f.distance_km), 2) AS avg_distance_km,
        ROUND(AVG(f.active_minutes), 1) AS avg_active_minutes,
        ROUND(AVG(f.sleep_hours), 2) AS avg_sleep_hours,
        ROUND(AVG(f.heart_rate_avg), 1) AS avg_heart_rate
    {_base_join()}
    WHERE {where}
    GROUP BY d.year_month, d.year, d.month
    ORDER BY d.year, d.month
    """
    return spark.sql(sql).toPandas()


def get_histogram_bins(
    spark: SparkSession,
    filters: Optional[FilterSpec],
    column: str,
    num_bins: int = 20,
) -> pd.DataFrame:
    """Compute binned histogram counts directly inside Spark SQL (no 1M-row Pandas export)."""
    allowed = {"steps", "calories_burned", "distance_km", "active_minutes", "sleep_hours", "heart_rate_avg"}
    if column not in allowed:
        raise ValueError(f"Unsupported histogram column: {column}")
    where = build_where_clause(filters)
    sql = f"""
    WITH stats AS (
        SELECT MIN(f.{column}) AS min_val, MAX(f.{column}) AS max_val
        {_base_join()}
        WHERE {where}
    ),
    binned AS (
        SELECT
            CASE
                WHEN s.max_val = s.min_val THEN 0
                ELSE LEAST(
                    {num_bins - 1},
                    CAST(FLOOR((f.{column} - s.min_val) / (s.max_val - s.min_val) * {num_bins}) AS INT)
                )
            END AS bin_idx,
            s.min_val,
            s.max_val
        {_base_join()}
        CROSS JOIN stats s
        WHERE {where}
    )
    SELECT
        bin_idx,
        ROUND(min_val + bin_idx * (max_val - min_val) / {num_bins}, 2) AS bin_start,
        ROUND(min_val + (bin_idx + 1) * (max_val - min_val) / {num_bins}, 2) AS bin_end,
        COUNT(*) AS record_count
    FROM binned
    GROUP BY bin_idx, min_val, max_val
    ORDER BY bin_idx
    """
    df = spark.sql(sql).toPandas()
    if not df.empty:
        df["bin_label"] = df.apply(lambda r: f"{r['bin_start']:g} – {r['bin_end']:g}", axis=1)
    return df


def get_fixed_width_steps_histogram(
    spark: SparkSession,
    filters: Optional[FilterSpec] = None,
    bin_width: int = 2500,
) -> pd.DataFrame:
    """Compute fixed-width histogram bins for steps directly in Spark SQL with actual frequency counts."""
    where = build_where_clause(filters)
    sql = f"""
    WITH binned AS (
        SELECT
            CAST(FLOOR(f.steps / {int(bin_width)}) AS INT) AS bin_idx
        {_base_join()}
        WHERE {where}
    )
    SELECT
        bin_idx,
        bin_idx * {int(bin_width)} AS bin_start,
        (bin_idx + 1) * {int(bin_width)} - 1 AS bin_end,
        COUNT(*) AS record_count
    FROM binned
    GROUP BY bin_idx
    ORDER BY bin_idx
    """
    df = spark.sql(sql).toPandas()
    if not df.empty:
        df["bin_label"] = df.apply(lambda r: f"{int(r['bin_start']):,} – {int(r['bin_end']):,}", axis=1)
    return df


def get_activity_steps_trend(
    spark: SparkSession,
    filters: Optional[FilterSpec] = None,
    granularity: str = "weekly",
) -> pd.DataFrame:
    """Daily or weekly average steps trend via Spark SQL joined with Dim_Date."""
    where = build_where_clause(filters)
    if granularity == "daily":
        sql = f"""
        SELECT
            CAST(d.date AS STRING) AS period_label,
            d.date AS sort_key,
            COUNT(*) AS record_count,
            ROUND(AVG(f.steps), 1) AS avg_steps
        {_base_join()}
        WHERE {where}
        GROUP BY d.date
        ORDER BY d.date
        """
    else:
        sql = f"""
        SELECT
            CONCAT(CAST(d.year AS STRING), '-W', LPAD(CAST(d.week_of_year AS STRING), 2, '0')) AS period_label,
            MIN(d.date) AS sort_key,
            COUNT(*) AS record_count,
            ROUND(AVG(f.steps), 1) AS avg_steps
        {_base_join()}
        WHERE {where}
        GROUP BY d.year, d.week_of_year
        ORDER BY sort_key
        """
    return spark.sql(sql).toPandas()


def get_calories_vs_active_minutes_sample(
    spark: SparkSession,
    filters: Optional[FilterSpec] = None,
    sample_limit: int = 2000,
) -> tuple[pd.DataFrame, float]:
    """Return a Spark SQL sample of individual records and exact Pearson r(active_minutes, calories_burned)."""
    where = build_where_clause(filters)
    corr_sql = f"""
    SELECT ROUND(CORR(f.active_minutes, f.calories_burned), 4) AS r_val
    {_base_join()}
    WHERE {where}
    """
    r_raw = spark.sql(corr_sql).collect()[0]["r_val"]
    r_val = 0.0 if r_raw is None else float(r_raw)

    sample_sql = f"""
    SELECT
        f.user_id,
        d.date,
        a.workout_type,
        f.active_minutes,
        f.calories_burned,
        f.steps
    {_base_join()}
    WHERE {where}
    ORDER BY RAND(42)
    LIMIT {int(sample_limit)}
    """
    return spark.sql(sample_sql).toPandas(), r_val


def get_health_wellness_summary(spark: SparkSession, filters: Optional[FilterSpec] = None) -> Dict[str, pd.DataFrame]:
    """Compute heart rate zone, sleep category, and mood breakdowns via Spark SQL."""
    where = build_where_clause(filters)
    hr_sql = f"""
    SELECT
        f.heart_rate_zone,
        COUNT(*) AS record_count,
        ROUND(AVG(f.heart_rate_avg), 1) AS avg_hr,
        ROUND(AVG(f.calories_burned), 1) AS avg_calories,
        ROUND(AVG(f.active_minutes), 1) AS avg_active_minutes
    {_base_join()}
    WHERE {where}
    GROUP BY f.heart_rate_zone
    ORDER BY avg_hr
    """
    sleep_sql = f"""
    SELECT
        f.sleep_category,
        COUNT(*) AS record_count,
        ROUND(AVG(f.sleep_hours), 2) AS avg_sleep_hours,
        ROUND(AVG(f.steps), 1) AS avg_steps,
        ROUND(AVG(f.calories_burned), 1) AS avg_calories,
        ROUND(AVG(f.heart_rate_avg), 1) AS avg_hr
    {_base_join()}
    WHERE {where}
    GROUP BY f.sleep_category
    ORDER BY avg_sleep_hours
    """
    mood_sql = f"""
    SELECT
        f.mood,
        COUNT(*) AS record_count,
        ROUND(AVG(f.sleep_hours), 2) AS avg_sleep_hours,
        ROUND(AVG(f.steps), 1) AS avg_steps,
        ROUND(AVG(f.calories_burned), 1) AS avg_calories,
        ROUND(AVG(f.heart_rate_avg), 1) AS avg_hr,
        ROUND(AVG(f.active_minutes), 1) AS avg_active_minutes
    {_base_join()}
    WHERE {where}
    GROUP BY f.mood
    ORDER BY record_count DESC
    """
    return {
        "heart_rate_zones": spark.sql(hr_sql).toPandas(),
        "sleep_categories": spark.sql(sleep_sql).toPandas(),
        "mood_summary": spark.sql(mood_sql).toPandas(),
    }


def get_filtered_exploration_data(
    spark: SparkSession,
    filters: Optional[FilterSpec],
    selected_columns: List[str],
    search_text: str = "",
    limit: int = 500,
) -> Tuple[int, pd.DataFrame]:
    """Return total filtered count and up to `limit` rows for the Data Exploration page."""
    where = build_where_clause(filters)
    col_map = {
        "user_id": "f.user_id",
        "date": "d.date",
        "workout_type": "a.workout_type",
        "activity_category": "a.activity_category",
        "steps": "f.steps",
        "calories_burned": "f.calories_burned",
        "distance_km": "f.distance_km",
        "active_minutes": "f.active_minutes",
        "sleep_hours": "f.sleep_hours",
        "heart_rate_avg": "f.heart_rate_avg",
        "calories_per_minute": "f.calories_per_minute",
        "activity_level": "f.activity_level",
        "sleep_category": "f.sleep_category",
        "heart_rate_zone": "f.heart_rate_zone",
        "weather_conditions": "f.weather_conditions",
        "location": "f.location",
        "mood": "f.mood",
    }
    valid_cols = [c for c in selected_columns if c in col_map]
    if not valid_cols:
        valid_cols = ["user_id", "date", "workout_type", "steps", "calories_burned", "sleep_hours", "heart_rate_avg"]

    search_clause = ""
    if search_text.strip():
        q = _sql_escape(search_text.strip().lower())
        search_clause = (
            f" AND (CAST(f.user_id AS STRING) LIKE '%{q}%'"
            f" OR LOWER(a.workout_type) LIKE '%{q}%'"
            f" OR LOWER(f.location) LIKE '%{q}%'"
            f" OR LOWER(f.mood) LIKE '%{q}%'"
            f" OR LOWER(f.weather_conditions) LIKE '%{q}%'"
            f" OR CAST(d.date AS STRING) LIKE '%{q}%')"
        )

    count_sql = f"SELECT COUNT(*) AS cnt {_base_join()} WHERE {where}{search_clause}"
    total_cnt = int(spark.sql(count_sql).collect()[0]["cnt"])

    select_expr = ", ".join(f"{col_map[c]} AS {c}" for c in valid_cols)
    data_sql = f"""
    SELECT {select_expr}
    {_base_join()}
    WHERE {where}{search_clause}
    ORDER BY d.date DESC, f.user_id ASC
    LIMIT {int(limit)}
    """
    return total_cnt, spark.sql(data_sql).toPandas()


def get_warehouse_table_stats(spark: SparkSession) -> pd.DataFrame:
    """Return row counts and column counts for all Star Schema tables."""
    rows = []
    descriptions = {
        "Fact_Fitness_Activity": ("Fact", "One fitness & wellness log per user per date"),
        "Dim_User": ("Dimension", "999 unique users with aggregated behavioral profiles"),
        "Dim_Date": ("Dimension", "Calendar attributes from 2023-01-01 to 2025-09-26"),
        "Dim_Activity": ("Dimension", "Workout types and activity categories"),
    }
    for name, (ttype, desc) in descriptions.items():
        df = spark.table(name)
        rows.append(
            {
                "Table Name": name,
                "Type": ttype,
                "Row Count": f"{df.count():,}",
                "Columns": len(df.columns),
                "Grain / Description": desc,
            }
        )
    return pd.DataFrame(rows)


SHOWCASE_SQL_QUERIES: List[Dict[str, str]] = [
    {
        "title": "1. Activity Performance & Caloric Efficiency by Workout Type",
        "description": "Joins Fact_Fitness_Activity with Dim_Activity to rank workout types by average steps, calories, and caloric efficiency.",
        "sql": """SELECT
    a.workout_type,
    a.activity_category,
    COUNT(*) AS total_sessions,
    ROUND(AVG(f.steps), 1) AS avg_steps,
    ROUND(AVG(f.calories_burned), 1) AS avg_calories,
    ROUND(AVG(f.active_minutes), 1) AS avg_active_min,
    ROUND(AVG(f.calories_per_minute), 2) AS avg_cal_per_min
FROM Fact_Fitness_Activity f
INNER JOIN Dim_Activity a ON f.activity_key = a.activity_key
GROUP BY a.workout_type, a.activity_category
ORDER BY avg_calories DESC""",
    },
    {
        "title": "2. Weekday vs. Weekend Fitness & Sleep Comparison",
        "description": "Joins Fact_Fitness_Activity with Dim_Date to compare behavioral metrics between weekdays and weekends.",
        "sql": """SELECT
    CASE WHEN d.is_weekend THEN 'Weekend' ELSE 'Weekday' END AS day_type,
    COUNT(*) AS records,
    ROUND(AVG(f.steps), 1) AS avg_steps,
    ROUND(AVG(f.calories_burned), 1) AS avg_calories,
    ROUND(AVG(f.sleep_hours), 2) AS avg_sleep_hours,
    ROUND(AVG(f.heart_rate_avg), 1) AS avg_heart_rate
FROM Fact_Fitness_Activity f
INNER JOIN Dim_Date d ON f.date_key = d.date_key
GROUP BY d.is_weekend
ORDER BY day_type""",
    },
    {
        "title": "3. Quarterly Trend Analysis Across Years",
        "description": "Aggregates 1M records by year and quarter using Dim_Date calendar hierarchy.",
        "sql": """SELECT
    d.year,
    d.quarter,
    COUNT(*) AS total_logs,
    ROUND(AVG(f.steps), 1) AS avg_steps,
    ROUND(AVG(f.calories_burned), 1) AS avg_calories,
    ROUND(AVG(f.distance_km), 2) AS avg_distance_km
FROM Fact_Fitness_Activity f
INNER JOIN Dim_Date d ON f.date_key = d.date_key
GROUP BY d.year, d.quarter
ORDER BY d.year, d.quarter""",
    },
    {
        "title": "4. Top 10 Most Active Users (Dim_User Profile)",
        "description": "Queries Dim_User to identify the highest-performing users by average daily steps.",
        "sql": """SELECT
    user_id,
    total_records,
    avg_daily_steps,
    avg_calories_burned,
    avg_sleep_hours,
    primary_workout_type,
    user_activity_tier
FROM Dim_User
ORDER BY avg_daily_steps DESC
LIMIT 10""",
    },
    {
        "title": "5. Mood & Sleep Category Wellness Cross-Tab",
        "description": "Analyzes how mood states relate to sleep duration, steps, and average heart rate.",
        "sql": """SELECT
    f.mood,
    f.sleep_category,
    COUNT(*) AS logs,
    ROUND(AVG(f.steps), 1) AS avg_steps,
    ROUND(AVG(f.heart_rate_avg), 1) AS avg_heart_rate
FROM Fact_Fitness_Activity f
GROUP BY f.mood, f.sleep_category
ORDER BY f.mood, logs DESC""",
    },
    {
        "title": "6. Weather & Location Environmental Impact",
        "description": "Evaluates average steps and calories burned across weather conditions and workout locations.",
        "sql": """SELECT
    f.weather_conditions,
    f.location,
    COUNT(*) AS sessions,
    ROUND(AVG(f.steps), 1) AS avg_steps,
    ROUND(AVG(f.calories_burned), 1) AS avg_calories
FROM Fact_Fitness_Activity f
GROUP BY f.weather_conditions, f.location
ORDER BY avg_calories DESC
LIMIT 12""",
    },
]
