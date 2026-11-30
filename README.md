# Fitness and Wellness Data Analytics: A Spark SQL Approach to Data Warehousing Solution

An end-to-end Big Data Technologies (BDT) analytics and data warehousing web application powered by **Apache Spark**, **PySpark**, **Spark SQL**, **Plotly**, and **Streamlit**.

## Dataset

- **Source**: [Kaggle — Fitness Tracker Dataset (`smayanj/fitness-tracker-dataset`)](https://www.kaggle.com/datasets/smayanj/fitness-tracker-dataset)
- **File**: `data/raw/fitness_tracker_dataset.csv`
- **Scale**: 1,000,000 records × 12 columns (`2023-01-01` to `2025-09-26`, 999 distinct users)
- **Columns**: `user_id`, `date`, `steps`, `calories_burned`, `distance_km`, `active_minutes`, `sleep_hours`, `heart_rate_avg`, `workout_type`, `weather_conditions`, `location`, `mood`

## Data Warehouse Architecture (Star Schema)

1. **Data Source Layer**: Raw Kaggle CSV (`1,000,000` rows).
2. **Data Processing Layer (`preprocessing/cleaner.py`)**: PySpark explicit `StructType` ingestion, date casting, whitespace trimming, null imputation (`143,120` missing `workout_type` values imputed as `'Rest / Unspecified'`), exact deduplication, validity filtering, and derived classifications.
3. **Data Warehouse Layer (`warehouse/star_schema.py`)**:
   - `Fact_Fitness_Activity` (1,000,000 rows)
   - `Dim_User` (999 rows)
   - `Dim_Date` (1,000 rows)
   - `Dim_Activity` (7 rows)
4. **Query Layer (`sql_queries/queries.py`)**: Parameterized Spark SQL queries with Star Schema `JOIN`s, aggregations, `CORR()` matrices, and Spark-side histogram binning.
5. **Visualization Layer (`app.py`, `views/pages.py`, `visualizations/`)**: 7-page dark-theme Streamlit & Plotly interactive dashboard with global filters and automated **Key Insights**.

## Project Structure

```text
fitness_wellness_analytics/
├── app.py
├── requirements.txt
├── README.md
├── .streamlit/
│   └── config.toml
├── assets/
│   └── styles.css
├── data/
│   └── raw/
│       └── fitness_tracker_dataset.csv
├── preprocessing/
│   ├── __init__.py
│   └── cleaner.py
├── spark_processing/
│   ├── __init__.py
│   └── session.py
├── warehouse/
│   ├── __init__.py
│   └── star_schema.py
├── sql_queries/
│   ├── __init__.py
│   └── queries.py
├── visualizations/
│   ├── __init__.py
│   ├── charts.py
│   ├── components.py
│   └── insights.py
└── views/
    ├── __init__.py
    └── pages.py
```

## Setup & Execution

1. Ensure **Java (JDK 17 or 21)** and **Python 3.10+** are installed.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the Streamlit application from inside `fitness_wellness_analytics/`:
   ```bash
   streamlit run app.py
   ```
