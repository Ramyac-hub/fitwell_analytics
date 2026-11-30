"""Interactive Plotly visualizations styled for the dark navy/purple analytics theme."""

from typing import Dict, List, Optional, Tuple
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots


PALETTE = [
    "#00E5FF",  # Cyan
    "#8B5CF6",  # Purple
    "#10B981",  # Emerald Green
    "#F59E0B",  # Amber Orange
    "#3B82F6",  # Electric Blue
    "#EC4899",  # Pink
    "#22D3EE",  # Light Cyan
]

DARK_LAYOUT = dict(
    template="plotly_dark",
    paper_bgcolor="rgba(16, 19, 42, 0.55)",
    plot_bgcolor="rgba(11, 15, 30, 0.45)",
    font=dict(family="Inter, sans-serif", color="#E2E8F0", size=12),
    margin=dict(l=48, r=24, t=54, b=46),
    hovermode="closest",
    legend=dict(
        bgcolor="rgba(15, 23, 42, 0.65)",
        bordercolor="rgba(148, 163, 184, 0.2)",
        borderwidth=1,
        font=dict(size=11),
    ),
)


def _apply_theme(fig: go.Figure, title: str, height: int = 410) -> go.Figure:
    fig.update_layout(
        **DARK_LAYOUT,
        title=dict(text=title, font=dict(size=15, color="#F8FAFC"), x=0.01),
        height=height,
    )
    fig.update_xaxes(showgrid=True, gridcolor="rgba(148, 163, 184, 0.12)", zeroline=False)
    fig.update_yaxes(showgrid=True, gridcolor="rgba(148, 163, 184, 0.12)", zeroline=False)
    return fig


def bar_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    title: str,
    color: Optional[str] = None,
    x_label: Optional[str] = None,
    y_label: Optional[str] = None,
    height: int = 400,
    orientation: str = "v",
) -> go.Figure:
    fig = px.bar(
        df,
        x=x,
        y=y,
        color=color or x,
        color_discrete_sequence=PALETTE,
        orientation=orientation,
        text_auto=".2s",
        labels={x: x_label or x, y: y_label or y},
    )
    fig.update_traces(
        marker_line_width=0,
        textposition="outside",
        cliponaxis=False,
        hovertemplate="%{x}: %{y:,.2f}<extra></extra>" if orientation == "v" else "%{y}: %{x:,.2f}<extra></extra>",
    )
    fig = _apply_theme(fig, title, height=height)
    if color is None:
        fig.update_layout(showlegend=False)
    return fig


def donut_chart(
    df: pd.DataFrame,
    names: str,
    values: str,
    title: str,
    height: int = 400,
) -> go.Figure:
    fig = px.pie(
        df,
        names=names,
        values=values,
        hole=0.56,
        color_discrete_sequence=PALETTE,
    )
    fig.update_traces(
        textposition="inside",
        textinfo="percent+label",
        hovertemplate="<b>%{label}</b><br>Records: %{value:,}<br>Share: %{percent}<extra></extra>",
    )
    return _apply_theme(fig, title, height=height)


def line_or_area_chart(
    df: pd.DataFrame,
    x: str,
    y_cols: List[str],
    title: str,
    y_label: str,
    area: bool = False,
    height: int = 410,
) -> go.Figure:
    if area and len(y_cols) == 1:
        fig = px.area(
            df,
            x=x,
            y=y_cols[0],
            color_discrete_sequence=[PALETTE[0]],
            labels={x: x.replace("_", " ").title(), y_cols[0]: y_label},
        )
        fig.update_traces(
            line=dict(width=2.4, color="#00E5FF"),
            fillcolor="rgba(0, 229, 255, 0.16)",
        )
    else:
        fig = px.line(
            df,
            x=x,
            y=y_cols,
            color_discrete_sequence=PALETTE,
            markers=len(df) <= 60,
            labels={x: x.replace("_", " ").title(), "value": y_label},
        )
        fig.update_traces(line=dict(width=2.5))
    fig = _apply_theme(fig, title, height=height)
    fig.update_layout(hovermode="x unified")
    return fig


def histogram_bar_chart(
    df: pd.DataFrame,
    title: str,
    x_label: str,
    color_hex: str = "#8B5CF6",
    height: int = 380,
    vlines: Optional[List[Tuple[float, str, str]]] = None,
) -> go.Figure:
    fig = go.Figure(
        data=[
            go.Bar(
                x=df["bin_label"],
                y=df["record_count"],
                marker=dict(color=color_hex, line=dict(color="rgba(255,255,255,0.15)", width=0.8)),
                hovertemplate="Range: %{x}<br>Records: %{y:,}<extra></extra>",
            )
        ]
    )
    if vlines and not df.empty:
        for val, label, line_color in vlines:
            # Find the bin index closest to val for categorical x-axis placement
            mids = (df["bin_start"] + df["bin_end"]) / 2.0
            idx = int((mids - val).abs().idxmin())
            fig.add_vline(
                x=idx,
                line_dash="dash",
                line_color=line_color,
                line_width=2,
                annotation_text=label,
                annotation_position="top",
                annotation_font=dict(color=line_color, size=11),
            )
    fig.update_xaxes(title_text=x_label, tickangle=-35)
    fig.update_yaxes(title_text="Record Count")
    return _apply_theme(fig, title, height=height)


def calories_box_plot(stats_df: pd.DataFrame, height: int = 400) -> go.Figure:
    """Interactive box plot of actual calories_burned quartiles & range grouped by workout_type."""
    fig = go.Figure()
    for idx, row in stats_df.iterrows():
        color = PALETTE[idx % len(PALETTE)]
        wt = row["workout_type"]
        fig.add_trace(
            go.Box(
                name=wt,
                x=[wt],
                q1=[row["q1"]],
                median=[row["median_val"]],
                q3=[row["q3"]],
                lowerfence=[row["min_val"]],
                upperfence=[row["max_val"]],
                mean=[row["mean_val"]],
                boxmean=True,
                boxpoints="outliers",
                marker=dict(color=color),
                line=dict(color=color, width=2),
                fillcolor=color,
                opacity=0.65,
            )
        )
    fig = _apply_theme(fig, "Calories Burned Distribution by Workout Type", height=height)
    fig.update_xaxes(title_text="Workout Type")
    fig.update_yaxes(title_text="Calories Burned (kcal)")
    fig.update_layout(showlegend=True, legend_title_text="Workout Type")
    return fig


def monthly_steps_line_chart(df: pd.DataFrame, height: int = 410) -> go.Figure:
    """Clean cyan line chart with circular markers for Monthly Average Daily Steps Trend."""
    plot_df = df.copy()
    plot_df["month_label"] = pd.to_datetime(plot_df["year_month"] + "-01").dt.strftime("%b %Y")
    fig = go.Figure(
        data=[
            go.Scatter(
                x=plot_df["month_label"],
                y=plot_df["avg_steps"],
                customdata=plot_df["record_count"],
                mode="lines+markers",
                name="Avg Daily Steps",
                line=dict(color="#00E5FF", width=2.8),
                marker=dict(size=7, color="#00E5FF", symbol="circle", line=dict(color="#0B0F1E", width=1.2)),
                hovertemplate="<b>%{x}</b><br>Avg Daily Steps: %{y:,.1f}<br>Records: %{customdata:,}<extra></extra>",
            )
        ]
    )
    fig = _apply_theme(fig, "Monthly Average Daily Steps Trend", height=height)
    fig.update_xaxes(
        type="category",
        title_text="Month & Year",
        tickangle=-35,
        showgrid=True,
        gridcolor="rgba(148, 163, 184, 0.12)",
    )
    fig.update_yaxes(title_text="Average Daily Steps")
    fig.update_layout(hovermode="x unified", showlegend=False)
    return fig


def category_box_plot(
    stats_df: pd.DataFrame,
    category_col: str,
    title: str,
    x_label: str,
    y_label: str,
    height: int = 400,
) -> go.Figure:
    """Interactive box plot from precomputed Spark SQL quartiles, fences, and mean."""
    fig = go.Figure()
    for idx, row in stats_df.iterrows():
        color = PALETTE[idx % len(PALETTE)]
        cat = row[category_col]
        fig.add_trace(
            go.Box(
                name=str(cat),
                x=[str(cat)],
                q1=[row["q1"]],
                median=[row["median_val"]],
                q3=[row["q3"]],
                lowerfence=[row["min_val"]],
                upperfence=[row["max_val"]],
                mean=[row["mean_val"]],
                boxmean=True,
                boxpoints="outliers",
                marker=dict(color=color),
                line=dict(color=color, width=2),
                fillcolor=color,
                opacity=0.65,
            )
        )
    fig = _apply_theme(fig, title, height=height)
    fig.update_xaxes(title_text=x_label)
    fig.update_yaxes(title_text=y_label)
    fig.update_layout(showlegend=True, legend_title_text=x_label)
    return fig


def steps_lollipop_chart(activity_df: pd.DataFrame, height: int = 400) -> go.Figure:
    """Horizontal dot/lollipop chart highlighting exact avg_steps differences vs. overall mean."""
    plot_df = activity_df.sort_values("avg_steps", ascending=True).copy()
    overall_mean = (
        (plot_df["avg_steps"] * plot_df["record_count"]).sum() / plot_df["record_count"].sum()
        if plot_df["record_count"].sum() > 0
        else 0.0
    )
    min_s = float(plot_df["avg_steps"].min())
    max_s = float(plot_df["avg_steps"].max())
    pad = max((max_s - min_s) * 0.35, 25.0)

    fig = go.Figure()
    for idx, row in plot_df.iterrows():
        wt = row["workout_type"]
        val = float(row["avg_steps"])
        delta = val - overall_mean
        color = "#10B981" if delta >= 0 else "#F59E0B"
        fig.add_trace(
            go.Scatter(
                x=[overall_mean, val],
                y=[wt, wt],
                mode="lines",
                line=dict(color=color, width=3),
                showlegend=False,
                hoverinfo="skip",
            )
        )
    fig.add_trace(
        go.Scatter(
            x=plot_df["avg_steps"],
            y=plot_df["workout_type"],
            mode="markers+text",
            text=[f"{v:,.1f}" for v in plot_df["avg_steps"]],
            textposition="middle right",
            textfont=dict(color="#E2E8F0", size=11),
            marker=dict(size=12, color="#00E5FF", line=dict(color="#0B0F1E", width=1.5)),
            customdata=plot_df["record_count"],
            hovertemplate="<b>%{y}</b><br>Avg Steps: %{x:,.1f}<br>Records: %{customdata:,}<extra></extra>",
            showlegend=False,
        )
    )
    fig.add_vline(
        x=overall_mean,
        line_dash="dash",
        line_color="#C084FC",
        line_width=2,
        annotation_text=f"Overall Mean: {overall_mean:,.1f}",
        annotation_position="top",
        annotation_font=dict(color="#C084FC", size=11),
    )
    fig = _apply_theme(fig, "Average Steps by Workout Type (vs. Overall Mean)", height=height)
    fig.update_xaxes(title_text="Average Daily Steps (Zoomed Range)", range=[min_s - pad, max_s + pad * 1.6])
    fig.update_yaxes(title_text="Workout Type")
    return fig


def activity_efficiency_scatter(activity_df: pd.DataFrame, height: int = 400) -> go.Figure:
    """Bubble scatter comparing Avg Distance (km) vs. Caloric Efficiency (kcal/min)."""
    fig = px.scatter(
        activity_df,
        x="avg_distance_km",
        y="avg_cal_per_min",
        size="record_count",
        color="workout_type",
        text="workout_type",
        color_discrete_sequence=PALETTE,
        size_max=28,
        labels={
            "avg_distance_km": "Average Distance (km)",
            "avg_cal_per_min": "Avg Caloric Efficiency (kcal/min)",
            "workout_type": "Workout Type",
        },
        hover_data={"record_count": ":,", "avg_calories": ":,.1f", "avg_active_minutes": ":,.1f"},
    )
    fig.update_traces(textposition="top center", textfont=dict(size=11, color="#E2E8F0"))
    fig = _apply_theme(fig, "Distance vs. Caloric Efficiency by Workout Type", height=height)
    fig.update_layout(showlegend=False)
    return fig


def mood_sleep_heatmap_chart(df: pd.DataFrame, height: int = 390) -> go.Figure:
    """Heatmap of Mood x Sleep Category showing Average Steps and Record Counts."""
    pivot_steps = df.pivot(index="mood", columns="sleep_category", values="avg_steps")
    pivot_cnt = df.pivot(index="mood", columns="sleep_category", values="record_count")
    hover_text = [
        [
            f"Mood: {m}<br>Sleep: {s}<br>Avg Steps: {pivot_steps.loc[m, s]:,.1f}<br>Records: {int(pivot_cnt.loc[m, s]):,}"
            if pd.notna(pivot_steps.loc[m, s])
            else ""
            for s in pivot_steps.columns
        ]
        for m in pivot_steps.index
    ]
    fig = go.Figure(
        data=go.Heatmap(
            z=pivot_steps.values,
            x=list(pivot_steps.columns),
            y=list(pivot_steps.index),
            colorscale=[[0.0, "#1E1B4B"], [0.5, "#3B82F6"], [1.0, "#00E5FF"]],
            text=pivot_steps.round(1).values,
            texttemplate="%{text:,.1f} steps",
            textfont=dict(size=12, color="#F8FAFC"),
            hovertext=hover_text,
            hoverinfo="text",
        )
    )
    fig = _apply_theme(fig, "Mood × Sleep Category: Average Steps Heatmap", height=height)
    fig.update_xaxes(title_text="Sleep Duration Category")
    fig.update_yaxes(title_text="Mood")
    return fig


def mood_dual_axis_chart(mood_df: pd.DataFrame, height: int = 390) -> go.Figure:
    """Dual Y-axis comparison of Sleep Hours (hrs) and Heart Rate (bpm) by Mood."""
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=mood_df["mood"],
            y=mood_df["avg_sleep_hours"],
            name="Avg Sleep Hours (hrs)",
            marker_color="#8B5CF6",
            offsetgroup=0,
            hovertemplate="<b>%{x}</b><br>Avg Sleep: %{y:.2f} hrs<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Bar(
            x=mood_df["mood"],
            y=mood_df["avg_hr"],
            name="Avg Heart Rate (bpm)",
            marker_color="#00E5FF",
            offsetgroup=1,
            hovertemplate="<b>%{x}</b><br>Avg HR: %{y:.1f} bpm<extra></extra>",
        ),
        secondary_y=True,
    )
    fig = _apply_theme(fig, "Mood vs. Average Sleep Hours & Heart Rate (Dual Scale)", height=height)
    fig.update_xaxes(title_text="Mood")
    fig.update_yaxes(title_text="Avg Sleep Hours (hrs)", secondary_y=False, range=[0, 8])
    fig.update_yaxes(title_text="Avg Heart Rate (bpm)", secondary_y=True, range=[0, 145])
    fig.update_layout(barmode="group")
    return fig


def fixed_steps_histogram_chart(
    df: pd.DataFrame,
    mean_steps: Optional[float] = None,
    height: int = 400,
) -> go.Figure:
    """Fixed-width 2,500-step histogram using actual Spark SQL frequency counts."""
    fig = go.Figure(
        data=[
            go.Bar(
                x=df["bin_label"],
                y=df["record_count"],
                marker=dict(color="#00E5FF", line=dict(color="rgba(255,255,255,0.18)", width=0.8)),
                hovertemplate="<b>Steps: %{x}</b><br>Frequency: %{y:,} records<extra></extra>",
            )
        ]
    )
    if mean_steps is not None and not df.empty:
        mids = (df["bin_start"] + df["bin_end"]) / 2.0
        idx = int((mids - mean_steps).abs().idxmin())
        fig.add_vline(
            x=idx,
            line_dash="dash",
            line_color="#FBBF24",
            line_width=2,
            annotation_text=f"Mean: {mean_steps:,.0f}",
            annotation_position="top",
            annotation_font=dict(color="#FBBF24", size=11),
        )
    fig = _apply_theme(fig, "Steps Distribution (Fixed 2,500-Step Bins)", height=height)
    fig.update_xaxes(title_text="Steps Range (Fixed 2,500-Step Bins)", tickangle=-35)
    fig.update_yaxes(title_text="Frequency (Record Count)")
    return fig


def activity_steps_trend_chart(
    df: pd.DataFrame,
    granularity: str = "weekly",
    height: int = 400,
) -> go.Figure:
    """Line chart of average daily steps over time (Daily or Weekly)."""
    is_weekly = granularity == "weekly"
    fig = go.Figure(
        data=[
            go.Scatter(
                x=df["period_label"],
                y=df["avg_steps"],
                customdata=df["record_count"],
                mode="lines+markers" if is_weekly and len(df) <= 160 else "lines",
                name="Avg Daily Steps",
                line=dict(color="#00E5FF", width=2.4),
                marker=dict(size=5, color="#00E5FF"),
                hovertemplate="<b>%{x}</b><br>Avg Daily Steps: %{y:,.1f}<br>Records: %{customdata:,}<extra></extra>",
            )
        ]
    )
    title = "Weekly Average Daily Steps Trend" if is_weekly else "Daily Average Steps Trend"
    fig = _apply_theme(fig, title, height=height)
    fig.update_xaxes(
        title_text="Week" if is_weekly else "Date",
        type="category" if is_weekly else "date",
        tickangle=-35 if is_weekly else 0,
    )
    fig.update_yaxes(title_text="Average Daily Steps")
    fig.update_layout(hovermode="x unified", showlegend=False)
    return fig


def calories_by_workout_bar_chart(activity_df: pd.DataFrame, height: int = 400) -> go.Figure:
    """Horizontal bar chart comparing average calories burned across active workout types."""
    target_types = ["Yoga", "Running", "Walking", "Cycling", "Swimming", "Gym Workout"]
    plot_df = activity_df[activity_df["workout_type"].isin(target_types)].copy()
    if plot_df.empty:
        plot_df = activity_df.copy()
    plot_df = plot_df.sort_values("avg_calories", ascending=True)

    fig = px.bar(
        plot_df,
        x="avg_calories",
        y="workout_type",
        color="workout_type",
        orientation="h",
        color_discrete_sequence=PALETTE,
        text="avg_calories",
        labels={"avg_calories": "Average Calories Burned (kcal)", "workout_type": "Workout Type"},
        custom_data=["record_count", "activity_category"],
    )
    fig.update_traces(
        texttemplate="%{text:,.1f} kcal",
        textposition="outside",
        cliponaxis=False,
        hovertemplate="<b>%{y}</b> (%{customdata[1]})<br>Avg Calories: %{x:,.1f} kcal<br>Records: %{customdata[0]:,}<extra></extra>",
    )
    fig = _apply_theme(fig, "Average Calories Burned by Workout Type", height=height)
    max_cal = float(plot_df["avg_calories"].max()) if not plot_df.empty else 3000.0
    fig.update_xaxes(range=[0, max_cal * 1.18])
    fig.update_layout(showlegend=False)
    return fig


def calories_vs_active_minutes_scatter(
    df: pd.DataFrame,
    r_val: float,
    height: int = 410,
) -> go.Figure:
    """Scatter plot of Active Minutes vs. Calories Burned; adds OLS trendline only when |r| >= 0.15."""
    use_trendline = abs(r_val) >= 0.15
    fig = px.scatter(
        df,
        x="active_minutes",
        y="calories_burned",
        color="workout_type",
        color_discrete_sequence=PALETTE,
        opacity=0.62,
        labels={
            "active_minutes": "Active Minutes",
            "calories_burned": "Calories Burned (kcal)",
            "workout_type": "Workout Type",
        },
        hover_data={"user_id": True, "date": True, "steps": ":,"},
    )
    fig.update_traces(marker=dict(size=5.5))

    if use_trendline and len(df) >= 2:
        import numpy as np

        slope, intercept = np.polyfit(df["active_minutes"], df["calories_burned"], 1)
        x_line = [float(df["active_minutes"].min()), float(df["active_minutes"].max())]
        y_line = [slope * x_line[0] + intercept, slope * x_line[1] + intercept]
        fig.add_trace(
            go.Scatter(
                x=x_line,
                y=y_line,
                mode="lines",
                name=f"OLS Trendline (r={r_val:.3f})",
                line=dict(color="#FBBF24", width=2.5, dash="dash"),
            )
        )
        title = f"Calories Burned vs. Active Minutes (Pearson r = {r_val:.4f})"
    else:
        title = f"Calories Burned vs. Active Minutes (r = {r_val:.4f} — no linear trend)"

    fig = _apply_theme(fig, title, height=height)
    return fig


def steps_by_workout_bar_chart(activity_df: pd.DataFrame, height: int = 400) -> go.Figure:
    """Simple horizontal bar chart of average steps by workout type with overall mean line."""
    plot_df = activity_df.sort_values("avg_steps", ascending=True).copy()
    overall_mean = (
        (plot_df["avg_steps"] * plot_df["record_count"]).sum() / plot_df["record_count"].sum()
        if plot_df["record_count"].sum() > 0
        else 0.0
    )
    fig = px.bar(
        plot_df,
        x="avg_steps",
        y="workout_type",
        color="workout_type",
        orientation="h",
        color_discrete_sequence=PALETTE,
        text="avg_steps",
        labels={"avg_steps": "Average Daily Steps", "workout_type": "Workout Type"},
        custom_data=["record_count"],
    )
    fig.update_traces(
        texttemplate="%{text:,.1f}",
        textposition="outside",
        cliponaxis=False,
        hovertemplate="<b>%{y}</b><br>Avg Steps: %{x:,.1f}<br>Records: %{customdata[0]:,}<extra></extra>",
    )
    fig.add_vline(
        x=overall_mean,
        line_dash="dash",
        line_color="#FBBF24",
        line_width=2,
        annotation_text=f"Mean: {overall_mean:,.1f}",
        annotation_position="top",
        annotation_font=dict(color="#FBBF24", size=11),
    )
    fig = _apply_theme(fig, "Average Steps by Workout Type vs. Overall Mean", height=height)
    max_s = float(plot_df["avg_steps"].max()) if not plot_df.empty else 16000.0
    fig.update_xaxes(range=[0, max_s * 1.18])
    fig.update_layout(showlegend=False)
    return fig


def grouped_bar_chart(
    df: pd.DataFrame,
    x: str,
    y_cols: List[str],
    title: str,
    y_label: str,
    height: int = 410,
) -> go.Figure:
    fig = px.bar(
        df,
        x=x,
        y=y_cols,
        barmode="group",
        color_discrete_sequence=PALETTE,
        labels={x: x.replace("_", " ").title(), "value": y_label},
    )
    return _apply_theme(fig, title, height=height)
