"""All seven analytical dashboard pages powered by PySpark and Spark SQL."""

import pandas as pd
import streamlit as st
from pyspark.sql import SparkSession

from preprocessing.cleaner import DataQualityReport
from sql_queries.queries import (
    SHOWCASE_SQL_QUERIES,
    FilterSpec,
    get_activity_level_distribution,
    get_activity_steps_trend,
    get_activity_summary,
    get_calories_boxplot_stats,
    get_calories_vs_active_minutes_sample,
    get_executive_kpis,
    get_filtered_exploration_data,
    get_fixed_width_steps_histogram,
    get_health_wellness_summary,
    get_histogram_bins,
    get_monthly_trends,
    get_mood_sleep_heatmap,
    get_steps_by_sleep_boxplot_stats,
    get_warehouse_table_stats,
)
from visualizations.charts import (
    activity_steps_trend_chart,
    bar_chart,
    calories_by_workout_bar_chart,
    donut_chart,
    fixed_steps_histogram_chart,
    histogram_bar_chart,
    monthly_steps_line_chart,
    steps_by_workout_bar_chart,
)
from visualizations.components import (
    render_hero,
    render_key_insights,
    render_kpi_card,
    render_section_header,
)
from visualizations.insights import (
    activity_insights,
    executive_insights,
    health_insights,
)


def page_executive_overview(spark: SparkSession, filters: FilterSpec) -> None:
    render_hero(
        "Executive Overview",
        "Real-time Spark SQL KPIs and macro-level fitness & wellness intelligence across the Star Schema warehouse.",
    )
    kpis = get_executive_kpis(spark, filters)
    activity_df = get_activity_summary(spark, filters)
    monthly_df = get_monthly_trends(spark, filters)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("Total Records", f"{int(kpis['total_records']):,}", "Filtered warehouse facts", "🗄️", "cyan")
    with c2:
        render_kpi_card("Active Users", f"{int(kpis['total_users']):,}", "Distinct tracked user IDs", "👥", "purple")
    with c3:
        render_kpi_card("Avg Daily Steps", f"{kpis['avg_steps']:,.1f}", f"Total: {int(kpis['total_steps']):,}", "👟", "green")
    with c4:
        render_kpi_card("Avg Calories Burned", f"{kpis['avg_calories']:,.1f} kcal", f"Total: {kpis['total_calories']:,.0f} kcal", "🔥", "orange")

    c5, c6, c7, c8 = st.columns(4)
    with c5:
        render_kpi_card("Avg Distance", f"{kpis['avg_distance_km']:.2f} km", "Per activity log", "📍", "blue")
    with c6:
        render_kpi_card("Avg Heart Rate", f"{kpis['avg_heart_rate']:.1f} bpm", "Mean session HR", "❤️", "pink")
    with c7:
        render_kpi_card("Avg Sleep", f"{kpis['avg_sleep_hours']:.2f} hrs", "Nightly duration", "🌙", "purple")
    with c8:
        render_kpi_card("Avg Active Time", f"{kpis['avg_active_minutes']:.1f} min", "Daily active minutes", "⏱️", "cyan")

    render_key_insights(executive_insights(kpis, activity_df, monthly_df))

    if activity_df.empty:
        st.warning("No records match the current filters. Adjust sidebar filters to view charts.")
        return

    col_left, col_right = st.columns(2)
    with col_left:
        st.plotly_chart(
            donut_chart(activity_df, "workout_type", "record_count", "Workout Type Distribution"),
            use_container_width=True,
        )
    with col_right:
        st.plotly_chart(
            bar_chart(
                activity_df.sort_values("avg_calories", ascending=False),
                "workout_type",
                "avg_calories",
                "Average Calories Burned by Workout Type",
                x_label="Workout Type",
                y_label="Avg Calories (kcal)",
            ),
            use_container_width=True,
        )

    if not monthly_df.empty:
        render_section_header("Monthly Fitness Trajectory")
        st.plotly_chart(
            monthly_steps_line_chart(monthly_df),
            use_container_width=True,
        )


def page_fitness_activity(spark: SparkSession, filters: FilterSpec) -> None:
    render_hero(
        "Fitness Activity Analysis",
        "Activity patterns, step tiers, fixed-width step distributions, temporal steps trends, and calorie-activity relationships.",
    )
    activity_df = get_activity_summary(spark, filters)
    level_df = get_activity_level_distribution(spark, filters)

    render_key_insights(activity_insights(activity_df, level_df))

    if activity_df.empty:
        st.warning("No activity data matches the current filters.")
        return

    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(
            steps_by_workout_bar_chart(activity_df),
            use_container_width=True,
        )
    with c2:
        st.plotly_chart(
            donut_chart(level_df, "activity_level", "record_count", "Activity Level Distribution (Steps Tier)"),
            use_container_width=True,
        )

    c3, c4 = st.columns(2)
    with c3:
        steps_hist = get_fixed_width_steps_histogram(spark, filters, bin_width=2500)
        mean_steps = (
            float((activity_df["avg_steps"] * activity_df["record_count"]).sum() / activity_df["record_count"].sum())
            if activity_df["record_count"].sum() > 0
            else 15000.0
        )
        st.plotly_chart(
            fixed_steps_histogram_chart(steps_hist, mean_steps=mean_steps),
            use_container_width=True,
        )
    with c4:
        st.plotly_chart(
            calories_by_workout_bar_chart(activity_df),
            use_container_width=True,
        )

    granularity = st.radio(
        "Steps Trend Granularity",
        options=["weekly", "daily"],
        format_func=lambda g: "Weekly Average" if g == "weekly" else "Daily Average",
        horizontal=True,
        key="fitness_activity_trend_granularity",
    )
    trend_df = get_activity_steps_trend(spark, filters, granularity=granularity)
    st.plotly_chart(
        activity_steps_trend_chart(trend_df, granularity=granularity),
        use_container_width=True,
    )

    render_section_header("Activity Performance Summary Table")
    sort_col = st.selectbox(
        "Sort Summary Table By",
        options=["record_count", "avg_steps", "avg_calories", "avg_distance_km", "avg_active_minutes", "avg_cal_per_min"],
        index=0,
        key="fitness_summary_sort_col",
    )
    sort_desc = st.checkbox("Descending order", value=True, key="fitness_summary_sort_desc")
    sorted_df = activity_df.sort_values(sort_col, ascending=not sort_desc).reset_index(drop=True)
    st.dataframe(sorted_df, use_container_width=True, hide_index=True)


def page_health_wellness(spark: SparkSession, filters: FilterSpec) -> None:
    render_hero(
        "Health & Wellness Analysis",
        "Analyzing heart rate zones, sleep duration categories, and mood states present in the Kaggle dataset.",
    )
    st.info(
        "Note: Analysis strictly reflects actual columns in `fitness_tracker_dataset.csv` "
        "(`heart_rate_avg`, `sleep_hours`, `mood`). Metrics not present in this dataset (e.g., BMI, sleep quality score) are omitted.",
        icon="ℹ️",
    )

    health_data = get_health_wellness_summary(spark, filters)
    render_key_insights(health_insights(health_data))

    hr_df = health_data["heart_rate_zones"]
    sleep_df = health_data["sleep_categories"]
    mood_df = health_data["mood_summary"]

    if hr_df.empty and sleep_df.empty:
        st.warning("No wellness records match the current filters.")
        return

    c1, c2 = st.columns(2)
    with c1:
        hr_hist = get_histogram_bins(spark, filters, "heart_rate_avg", num_bins=18)
        st.plotly_chart(
            histogram_bar_chart(
                hr_hist,
                "Average Heart Rate Distribution (bpm)",
                "Heart Rate (bpm)",
                "#EC4899",
                vlines=[(100, "100 bpm", "#10B981"), (140, "140 bpm", "#F59E0B")],
            ),
            use_container_width=True,
        )
    with c2:
        sleep_hist = get_histogram_bins(spark, filters, "sleep_hours", num_bins=16)
        st.plotly_chart(
            histogram_bar_chart(
                sleep_hist,
                "Sleep Duration Distribution (Hours)",
                "Sleep Hours",
                "#8B5CF6",
                vlines=[(6.0, "6h Optimal", "#10B981"), (8.0, "8h Optimal", "#10B981")],
            ),
            use_container_width=True,
        )

    c3, c4 = st.columns(2)
    with c3:
        st.plotly_chart(
            donut_chart(hr_df, "heart_rate_zone", "record_count", "Heart Rate Zone Breakdown"),
            use_container_width=True,
        )
    with c4:
        st.plotly_chart(
            bar_chart(
                sleep_df,
                "sleep_category",
                "avg_steps",
                "Average Steps by Sleep Duration Category",
                x_label="Sleep Category",
                y_label="Avg Steps",
            ),
            use_container_width=True,
        )

    render_section_header("Mood & Wellness Indicators")
    c5, c6 = st.columns(2)
    with c5:
        st.plotly_chart(
            bar_chart(
                mood_df,
                "mood",
                "avg_sleep_hours",
                "Average Sleep Hours by Mood",
                x_label="Mood",
                y_label="Avg Sleep (hrs)",
            ),
            use_container_width=True,
        )
    with c6:
        st.plotly_chart(
            bar_chart(
                mood_df,
                "mood",
                "avg_hr",
                "Average Heart Rate by Mood",
                x_label="Mood",
                y_label="Avg Heart Rate (bpm)",
            ),
            use_container_width=True,
        )


def page_data_exploration(
    spark: SparkSession, filters: FilterSpec, dq_report: DataQualityReport
) -> None:
    render_hero(
        "Data Exploration & Quality Inspector",
        "Search, filter, inspect schema quality, and export subsets from the 1M-record Spark warehouse.",
    )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("Raw CSV Rows", f"{dq_report.raw_row_count:,}", "Ingested from Kaggle", "📥", "blue")
    with c2:
        render_kpi_card("Cleaned Rows", f"{dq_report.cleaned_row_count:,}", "After Spark validation", "✅", "green")
    with c3:
        render_kpi_card("Nulls Imputed", f"{dq_report.workout_nulls_imputed:,}", "workout_type → Rest", "🧹", "orange")
    with c4:
        render_kpi_card("Duplicates Removed", f"{dq_report.duplicates_removed:,}", "Exact row dedup", "🔍", "purple")

    all_cols = [
        "user_id",
        "date",
        "workout_type",
        "activity_category",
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
        "weather_conditions",
        "location",
        "mood",
    ]
    col_a, col_b, col_c = st.columns([2, 2, 1])
    with col_a:
        selected_cols = st.multiselect(
            "Select Columns to Display",
            options=all_cols,
            default=["user_id", "date", "workout_type", "steps", "calories_burned", "distance_km", "sleep_hours", "heart_rate_avg", "mood"],
        )
    with col_b:
        search_text = st.text_input("Search (User ID, Date, Workout, Location, Mood, Weather)", "")
    with col_c:
        row_limit = st.selectbox("Preview Limit", [100, 250, 500, 1000], index=1)

    total_matches, preview_df = get_filtered_exploration_data(
        spark, filters, selected_cols, search_text=search_text, limit=row_limit
    )

    st.markdown(f"**Matching Records in Warehouse:** `{total_matches:,}` (showing top `{len(preview_df):,}` rows)")
    st.dataframe(preview_df, use_container_width=True, hide_index=True)

    csv_bytes = preview_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⬇️ Download Filtered Preview as CSV",
        data=csv_bytes,
        file_name="fitness_wellness_filtered_preview.csv",
        mime="text/csv",
    )

    render_section_header("Data Quality Summary (Before vs. After PySpark Cleaning)")
    dq_table = pd.DataFrame(
        [
            {
                "Column": col,
                "Missing Before": dq_report.missing_values_before.get(col, 0),
                "Missing After": dq_report.missing_values_after.get(col, 0),
            }
            for col in dq_report.missing_values_before
        ]
    )
    st.dataframe(dq_table, use_container_width=True, hide_index=True)


def page_data_warehouse_spark_sql(spark: SparkSession, dq_report: DataQualityReport) -> None:
    render_hero(
        "Data Warehouse & Spark SQL Architecture",
        "Star Schema design, PySpark ETL pipeline, and live Spark SQL query execution engine.",
    )

    render_section_header("1. Five-Layer Big Data Warehouse Architecture")
    cols = st.columns(5)
    layers = [
        ("Layer 1", "Data Source", "Kaggle fitness_tracker_dataset.csv (1,000,000 records, 12 raw attributes)."),
        ("Layer 2", "PySpark Processing", "Explicit StructType ingestion, type casting, null imputation, deduplication & enrichment."),
        ("Layer 3", "Data Warehouse", "Cached Star Schema: Fact_Fitness_Activity + Dim_User, Dim_Date, Dim_Activity."),
        ("Layer 4", "Spark SQL Query", "Parameterized Star Schema JOINs, aggregations, correlations & histogram binning."),
        ("Layer 5", "Visualization UI", "Interactive Streamlit + Plotly dark-theme analytics dashboard with live filters."),
    ]
    for col, (step, title, desc) in zip(cols, layers):
        with col:
            st.markdown(
                f"""
                <div class="arch-card">
                    <div class="arch-step">{step}</div>
                    <div class="arch-title">{title}</div>
                    <div class="arch-desc">{desc}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    render_section_header("2. Star Schema Diagram")
    star_svg = """
    <div style="background: rgba(16, 19, 42, 0.72); border: 1px solid rgba(139, 92, 246, 0.28); border-radius: 14px; padding: 16px; overflow-x: auto;">
    <svg viewBox="0 0 920 340" width="100%" height="320" xmlns="http://www.w3.org/2000/svg" style="font-family: Inter, sans-serif;">
      <!-- Connectors -->
      <line x1="250" y1="170" x2="345" y2="170" stroke="#00E5FF" stroke-width="2.5" stroke-dasharray="6,4"/>
      <line x1="670" y1="170" x2="575" y2="170" stroke="#8B5CF6" stroke-width="2.5" stroke-dasharray="6,4"/>
      <line x1="460" y1="82" x2="460" y2="112" stroke="#10B981" stroke-width="2.5" stroke-dasharray="6,4"/>
      <text x="296" y="160" fill="#00E5FF" font-size="11" text-anchor="middle">N : 1</text>
      <text x="622" y="160" fill="#8B5CF6" font-size="11" text-anchor="middle">N : 1</text>
      <text x="484" y="102" fill="#10B981" font-size="11">N : 1</text>

      <!-- Dim_Date (Top) -->
      <rect x="335" y="10" width="250" height="74" rx="10" fill="#141833" stroke="#10B981" stroke-width="2"/>
      <text x="460" y="32" fill="#34D399" font-size="13" font-weight="700" text-anchor="middle">Dim_Date (1,000 rows)</text>
      <text x="460" y="50" fill="#CBD5E1" font-size="11" text-anchor="middle">PK: date_key | date, year, quarter</text>
      <text x="460" y="67" fill="#94A3B8" font-size="11" text-anchor="middle">month, week_of_year, day_name, is_weekend</text>

      <!-- Dim_User (Left) -->
      <rect x="18" y="95" width="232" height="150" rx="10" fill="#141833" stroke="#00E5FF" stroke-width="2"/>
      <text x="134" y="120" fill="#00E5FF" font-size="13" font-weight="700" text-anchor="middle">Dim_User (999 rows)</text>
      <text x="32" y="144" fill="#CBD5E1" font-size="11">PK: user_id</text>
      <text x="32" y="163" fill="#94A3B8" font-size="11">• total_records</text>
      <text x="32" y="180" fill="#94A3B8" font-size="11">• avg_daily_steps / calories</text>
      <text x="32" y="197" fill="#94A3B8" font-size="11">• avg_sleep_hours / heart_rate</text>
      <text x="32" y="214" fill="#94A3B8" font-size="11">• primary_workout_type</text>
      <text x="32" y="231" fill="#94A3B8" font-size="11">• user_activity_tier</text>

      <!-- Fact_Fitness_Activity (Center) -->
      <rect x="345" y="112" width="230" height="196" rx="12" fill="#1D1640" stroke="#F59E0B" stroke-width="2.5"/>
      <text x="460" y="137" fill="#FBBF24" font-size="14" font-weight="800" text-anchor="middle">Fact_Fitness_Activity</text>
      <text x="460" y="155" fill="#94A3B8" font-size="11" text-anchor="middle">(1,000,000 rows)</text>
      <text x="362" y="178" fill="#E2E8F0" font-size="11">PK: fact_id</text>
      <text x="362" y="195" fill="#00E5FF" font-size="11">FK: user_id, date_key, activity_key</text>
      <text x="362" y="215" fill="#CBD5E1" font-size="11">Measures: steps, calories_burned,</text>
      <text x="362" y="232" fill="#CBD5E1" font-size="11">distance_km, active_minutes,</text>
      <text x="362" y="249" fill="#CBD5E1" font-size="11">sleep_hours, heart_rate_avg</text>
      <text x="362" y="269" fill="#94A3B8" font-size="11">Context: weather, location, mood</text>
      <text x="362" y="286" fill="#94A3B8" font-size="11">Tiers: activity_level, hr_zone, sleep_cat</text>

      <!-- Dim_Activity (Right) -->
      <rect x="670" y="108" width="232" height="124" rx="10" fill="#141833" stroke="#8B5CF6" stroke-width="2"/>
      <text x="786" y="133" fill="#C084FC" font-size="13" font-weight="700" text-anchor="middle">Dim_Activity (7 rows)</text>
      <text x="686" y="158" fill="#CBD5E1" font-size="11">PK: activity_key</text>
      <text x="686" y="178" fill="#94A3B8" font-size="11">• workout_type</text>
      <text x="686" y="196" fill="#94A3B8" font-size="11">• activity_category</text>
      <text x="686" y="214" fill="#94A3B8" font-size="11">• is_rest_day</text>
    </svg>
    </div>
    """
    st.markdown(star_svg, unsafe_allow_html=True)

    render_section_header("3. Warehouse Tables & PySpark ETL Summary")
    st.dataframe(get_warehouse_table_stats(spark), use_container_width=True, hide_index=True)

    st.markdown(
        f"""
        - **Ingestion & Schema**: Loaded `{dq_report.raw_row_count:,}` records from `fitness_tracker_dataset.csv` using an explicit `StructType` schema.
        - **Missing Value Handling**: Imputed `{dq_report.workout_nulls_imputed:,}` missing `workout_type` values (`14.31%`) as `'Rest / Unspecified'`.
        - **Deduplication & Validation**: Removed `{dq_report.duplicates_removed:,}` duplicate rows and `{dq_report.invalid_rows_removed:,}` invalid rows, yielding `{dq_report.cleaned_row_count:,}` verified records (`{dq_report.date_min}` to `{dq_report.date_max}`).
        """
    )

    render_section_header("4. Spark SQL Query Showcase (Live Execution)")
    query_titles = [q["title"] for q in SHOWCASE_SQL_QUERIES]
    selected_title = st.selectbox("Choose a Star Schema Spark SQL Query", query_titles)
    selected_q = next(q for q in SHOWCASE_SQL_QUERIES if q["title"] == selected_title)

    st.caption(selected_q["description"])
    st.code(selected_q["sql"], language="sql")
    res_df = spark.sql(selected_q["sql"]).toPandas()
    st.dataframe(res_df, use_container_width=True, hide_index=True)

    render_section_header("5. Interactive Spark SQL Playground")
    custom_sql = st.text_area(
        "Run a read-only SELECT query against Fact_Fitness_Activity, Dim_User, Dim_Date, or Dim_Activity:",
        value="SELECT a.activity_category, COUNT(*) AS total_logs, ROUND(AVG(f.calories_burned), 1) AS avg_kcal\nFROM Fact_Fitness_Activity f\nJOIN Dim_Activity a ON f.activity_key = a.activity_key\nGROUP BY a.activity_category\nORDER BY total_logs DESC",
        height=120,
    )
    if st.button("▶️ Execute Spark SQL"):
        cleaned_sql = custom_sql.strip()
        if not cleaned_sql.lower().startswith("select") and not cleaned_sql.lower().startswith("with"):
            st.error("Only read-only SELECT / WITH queries are permitted.")
        else:
            try:
                out_df = spark.sql(cleaned_sql).limit(200).toPandas()
                st.success(f"Query executed successfully — displaying {len(out_df):,} row(s) (capped at 200).")
                st.dataframe(out_df, use_container_width=True, hide_index=True)
            except Exception as exc:
                st.error(f"Spark SQL error: {exc}")
