"""Reusable HTML/UI components for KPI cards, headers, and Key Insights panels."""

from typing import List
import streamlit as st


ACCENT_GRADIENTS = {
    "cyan": "linear-gradient(90deg, #00E5FF, #3B82F6)",
    "purple": "linear-gradient(90deg, #8B5CF6, #EC4899)",
    "green": "linear-gradient(90deg, #10B981, #06B6D4)",
    "orange": "linear-gradient(90deg, #F59E0B, #EF4444)",
    "blue": "linear-gradient(90deg, #3B82F6, #6366F1)",
    "pink": "linear-gradient(90deg, #EC4899, #8B5CF6)",
}


def render_hero(title: str, subtitle: str) -> None:
    st.markdown(
        f"""
        <div class="hero-banner">
            <h1 class="hero-title">{title}</h1>
            <p class="hero-subtitle">{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_header(title: str) -> None:
    st.markdown(f'<div class="section-header">{title}</div>', unsafe_allow_html=True)


def render_kpi_card(
    label: str,
    value: str,
    subtitle: str = "",
    icon: str = "📊",
    accent: str = "cyan",
) -> None:
    gradient = ACCENT_GRADIENTS.get(accent, ACCENT_GRADIENTS["cyan"])
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-accent-bar" style="background: {gradient};"></div>
            <div class="kpi-header">
                <span class="kpi-label">{label}</span>
                <span class="kpi-icon">{icon}</span>
            </div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-sub">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_key_insights(insights: List[str]) -> None:
    items_html = "".join(f"<li>{item}</li>" for item in insights)
    st.markdown(
        f"""
        <div class="insights-box">
            <div class="insights-title">💡 Key Insights</div>
            <ul class="insights-list">{items_html}</ul>
        </div>
        """,
        unsafe_allow_html=True,
    )
