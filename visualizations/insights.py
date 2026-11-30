"""Automated data-driven 'Key Insights' generators grounded in Spark SQL query results."""

from typing import Dict, List
import pandas as pd


def executive_insights(kpis: Dict[str, float], activity_df: pd.DataFrame, monthly_df: pd.DataFrame) -> List[str]:
    insights: List[str] = []
    total_rec = int(kpis.get("total_records", 0))
    total_users = int(kpis.get("total_users", 0))
    if total_rec == 0:
        return ["No records match the current filter selection."]

    insights.append(
        f"Dataset scope covers <b>{total_rec:,}</b> fitness records across <b>{total_users:,}</b> unique users, "
        f"averaging <b>{kpis['avg_steps']:,.1f}</b> steps and <b>{kpis['avg_calories']:,.1f} kcal</b> burned per log."
    )
    if not activity_df.empty:
        top_by_count = activity_df.sort_values("record_count", ascending=False).iloc[0]
        top_by_cal = activity_df.sort_values("avg_calories", ascending=False).iloc[0]
        insights.append(
            f"Most frequent activity is <b>{top_by_count['workout_type']}</b> ({int(top_by_count['record_count']):,} logs), "
            f"while <b>{top_by_cal['workout_type']}</b> records the highest mean burn at <b>{top_by_cal['avg_calories']:,.1f} kcal</b>."
        )
    if not monthly_df.empty:
        peak_month = monthly_df.sort_values("avg_steps", ascending=False).iloc[0]
        insights.append(
            f"Peak monthly step average occurred in <b>{peak_month['year_month']}</b> at "
            f"<b>{peak_month['avg_steps']:,.1f}</b> average steps across {int(peak_month['record_count']):,} records."
        )
    return insights


def activity_insights(activity_df: pd.DataFrame, level_df: pd.DataFrame) -> List[str]:
    if activity_df.empty:
        return ["No activity records available for the selected filters."]
    insights: List[str] = []
    top_steps = activity_df.sort_values("avg_steps", ascending=False).iloc[0]
    top_eff = activity_df.sort_values("avg_cal_per_min", ascending=False).iloc[0]
    insights.append(
        f"<b>{top_steps['workout_type']}</b> leads in average step count (<b>{top_steps['avg_steps']:,.1f}</b> steps), "
        f"while <b>{top_eff['workout_type']}</b> shows the highest caloric efficiency (<b>{top_eff['avg_cal_per_min']:.2f} kcal/min</b>)."
    )
    if not level_df.empty:
        top_lvl = level_df.sort_values("record_count", ascending=False).iloc[0]
        total = level_df["record_count"].sum()
        pct = (top_lvl["record_count"] / total * 100) if total > 0 else 0
        insights.append(
            f"The largest activity tier is <b>{top_lvl['activity_level']}</b>, accounting for <b>{pct:.1f}%</b> ({int(top_lvl['record_count']):,}) of filtered logs."
        )
    return insights


def health_insights(health_data: Dict[str, pd.DataFrame]) -> List[str]:
    insights: List[str] = []
    hr_df = health_data.get("heart_rate_zones", pd.DataFrame())
    sleep_df = health_data.get("sleep_categories", pd.DataFrame())
    mood_df = health_data.get("mood_summary", pd.DataFrame())

    if not hr_df.empty:
        top_hr = hr_df.sort_values("record_count", ascending=False).iloc[0]
        insights.append(
            f"Most sessions fall in the <b>{top_hr['heart_rate_zone']}</b> zone ({int(top_hr['record_count']):,} logs, avg {top_hr['avg_hr']:.1f} bpm)."
        )
    if not sleep_df.empty:
        opt = sleep_df.sort_values("record_count", ascending=False).iloc[0]
        insights.append(
            f"The largest sleep group is <b>{opt['sleep_category']}</b> ({int(opt['record_count']):,} logs, averaging {opt['avg_steps']:,.1f} steps)."
        )
    if not mood_df.empty:
        top_mood = mood_df.sort_values("avg_steps", ascending=False).iloc[0]
        insights.append(
            f"Logs marked with mood <b>{top_mood['mood']}</b> average <b>{top_mood['avg_steps']:,.1f}</b> steps and <b>{top_mood['avg_sleep_hours']:.2f}h</b> sleep."
        )
    return insights or ["No health & wellness records match the current filters."]
