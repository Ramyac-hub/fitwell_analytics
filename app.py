"""
Fitness and Wellness Data Analytics: A Spark SQL Approach to Data Warehousing Solution.
Main Streamlit application entry point.
"""

from datetime import date
from pathlib import Path
import urllib.request
import zipfile
import streamlit as st

from preprocessing.cleaner import DataQualityReport, load_and_clean_fitness_data
from spark_processing.session import get_spark_session
from sql_queries.queries import FilterSpec, get_filter_options
from views.pages import (
    page_data_exploration,
    page_data_warehouse_spark_sql,
    page_executive_overview,
    page_fitness_activity,
    page_health_wellness,
)
from warehouse.star_schema import build_star_schema


APP_DIR = Path(__file__).resolve().parent
DATA_PATH = APP_DIR / "data" / "raw" / "fitness_tracker_dataset.csv"
CSS_PATH = APP_DIR / "assets" / "styles.css"


st.set_page_config(
    page_title="Fitness & Wellness Data Analytics",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)


def load_css() -> None:
    if CSS_PATH.exists():
        st.markdown(f"<style>{CSS_PATH.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


KAGGLE_ZIP_URL = "https://www.kaggle.com/api/v1/datasets/download/smayanj/fitness-tracker-dataset"


def ensure_dataset_present() -> None:
    """Download and extract the Kaggle dataset on first cloud boot if not already present."""
    if DATA_PATH.exists():
        return
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    zip_path = DATA_PATH.parent / "dataset.zip"
    urllib.request.urlretrieve(KAGGLE_ZIP_URL, zip_path)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(DATA_PATH.parent)
    if zip_path.exists():
        zip_path.unlink()


@st.cache_resource(show_spinner="Initializing Apache Spark & Star Schema Data Warehouse (1M records)...")
def init_warehouse():
    ensure_dataset_present()
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Dataset not found at {DATA_PATH}. Please place fitness_tracker_dataset.csv in data/raw/.")
    spark = get_spark_session()
    clean_df, dq_report = load_and_clean_fitness_data(spark, str(DATA_PATH))
    build_star_schema(spark, clean_df)
    filter_opts = get_filter_options(spark)
    return spark, dq_report, filter_opts


def main() -> None:
    load_css()

    try:
        spark, dq_report, opts = init_warehouse()
    except Exception as exc:
        st.error(f"Failed to initialize Spark Data Warehouse: {exc}")
        st.stop()

    with st.sidebar:
        st.markdown(
            """
            <div style="padding: 0.4rem 0 0.8rem 0;">
                <div style="font-size: 1.25rem; font-weight: 800; background: linear-gradient(90deg, #00E5FF, #C084FC);
                            -webkit-background-clip: text; -webkit-text-fill-color: transparent;">
                    ⚡ Fitness & Wellness
                </div>
                <div style="font-size: 0.78rem; color: #94A3B8; margin-top: 2px;">
                    Spark SQL Data Warehouse • 1M Rows
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        page = st.radio(
            "Navigation",
            options=[
                "📊 Executive Overview",
                "🏃 Fitness Activity Analysis",
                "❤️ Health & Wellness Analysis",
                "🔍 Data Exploration",
                "🏛️ Data Warehouse & Spark SQL",
            ],
            label_visibility="collapsed",
        )

        st.divider()
        st.markdown("### 🎛️ Global Filters")

        min_d = date.fromisoformat(opts["min_date"])
        max_d = date.fromisoformat(opts["max_date"])
        date_range = st.date_input(
            "Date Range",
            value=(min_d, max_d),
            min_value=min_d,
            max_value=max_d,
        )
        if isinstance(date_range, tuple) and len(date_range) == 2:
            start_d, end_d = str(date_range[0]), str(date_range[1])
        else:
            start_d, end_d = opts["min_date"], opts["max_date"]

        selected_workouts = st.multiselect("Workout Type", options=opts["workout_types"], default=[])
        selected_weather = st.multiselect("Weather Conditions", options=opts["weather_conditions"], default=[])
        selected_locations = st.multiselect("Location", options=opts["locations"], default=[])
        selected_moods = st.multiselect("Mood", options=opts["moods"], default=[])
        selected_users = st.multiselect("User ID (optional)", options=opts["user_ids"], default=[])

        filters = FilterSpec(
            start_date=start_d,
            end_date=end_d,
            user_ids=selected_users,
            workout_types=selected_workouts,
            weather_conditions=selected_weather,
            locations=selected_locations,
            moods=selected_moods,
        )

        st.divider()
        st.caption(f"Engine: Apache Spark {spark.version} | Records: {dq_report.cleaned_row_count:,}")

    if page == "📊 Executive Overview":
        page_executive_overview(spark, filters)
    elif page == "🏃 Fitness Activity Analysis":
        page_fitness_activity(spark, filters)
    elif page == "❤️ Health & Wellness Analysis":
        page_health_wellness(spark, filters)
    elif page == "🔍 Data Exploration":
        page_data_exploration(spark, filters, dq_report)
    elif page == "🏛️ Data Warehouse & Spark SQL":
        page_data_warehouse_spark_sql(spark, dq_report)


if __name__ == "__main__":
    main()
