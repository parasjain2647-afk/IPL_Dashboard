"""Shared dark-theme UI styling, KPI cards, and Plotly helpers for IPL Analytics."""

import html
import pandas as pd
import plotly.graph_objects as go
import streamlit as st


ACCENT_BLUE = "#38bdf8"
ACCENT_TEAL = "#2dd4bf"
ACCENT_AMBER = "#f59e0b"
ACCENT_CORAL = "#fb7185"
ACCENT_INDIGO = "#818cf8"
DARK_CARD_BG = "#111827"
DARK_PLOT_BG = "rgba(17, 24, 39, 0.55)"
GRID_COLOR = "#1e293b"


def inject_custom_css() -> None:
    """Inject premium dark sports-analytics CSS into the active Streamlit page."""
    st.markdown(
        """
        <style>
        /* Global layout spacing */
        .block-container {
            padding-top: 1.6rem;
            padding-bottom: 2.5rem;
            max-width: 1400px;
        }
        /* Sidebar styling */
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #090e1a 0%, #0f172a 100%);
            border-right: 1px solid #1e293b;
        }
        .sidebar-brand {
            padding: 0.75rem 0.85rem;
            margin-bottom: 0.75rem;
            border-radius: 10px;
            background: linear-gradient(135deg, rgba(56, 189, 248, 0.14), rgba(45, 212, 191, 0.08));
            border: 1px solid rgba(56, 189, 248, 0.28);
        }
        .sidebar-brand h2 {
            margin: 0;
            font-size: 1.25rem;
            font-weight: 800;
            letter-spacing: 0.02em;
            color: #f8fafc;
        }
        .sidebar-brand p {
            margin: 0.2rem 0 0 0;
            font-size: 0.76rem;
            color: #94a3b8;
        }
        /* Page header banner */
        .page-hero {
            padding: 1.15rem 1.4rem;
            margin-bottom: 1.25rem;
            border-radius: 14px;
            background: linear-gradient(135deg, #111827 0%, #0f172a 65%, rgba(56, 189, 248, 0.12) 100%);
            border: 1px solid #1e293b;
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.28);
        }
        .page-badge {
            display: inline-block;
            padding: 0.18rem 0.6rem;
            margin-bottom: 0.45rem;
            border-radius: 999px;
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            color: #38bdf8;
            background: rgba(56, 189, 248, 0.14);
            border: 1px solid rgba(56, 189, 248, 0.3);
        }
        .page-hero h1 {
            margin: 0;
            font-size: 1.75rem;
            font-weight: 800;
            color: #f8fafc;
            line-height: 1.25;
        }
        .page-hero p {
            margin: 0.35rem 0 0 0;
            font-size: 0.94rem;
            color: #94a3b8;
        }
        /* KPI cards */
        .kpi-card {
            background: #111827;
            border: 1px solid #1e293b;
            border-top: 3px solid var(--kpi-accent, #38bdf8);
            border-radius: 12px;
            padding: 0.95rem 1.05rem;
            box-shadow: 0 4px 16px rgba(0, 0, 0, 0.22);
            height: 100%;
        }
        .kpi-label {
            font-size: 0.76rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: #94a3b8;
            margin-bottom: 0.3rem;
        }
        .kpi-value {
            font-size: 1.65rem;
            font-weight: 800;
            color: #f8fafc;
            line-height: 1.2;
        }
        .kpi-sub {
            margin-top: 0.3rem;
            font-size: 0.78rem;
            color: #64748b;
        }
        /* Section titles */
        .section-heading {
            font-size: 1.1rem;
            font-weight: 700;
            color: #e2e8f0;
            margin: 0.85rem 0 0.5rem 0;
            padding-left: 0.55rem;
            border-left: 3px solid #38bdf8;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_brand() -> None:
    """Render the IPL Analytics brand badge inside the sidebar."""
    with st.sidebar:
        st.markdown(
            """
            <div class="sidebar-brand">
                <h2>🏏 IPL Analytics</h2>
                <p>IPL Performance Analytics • 2008–2017</p>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_page_header(title: str, subtitle: str, badge: str) -> None:
    """Render a consistent dark hero banner at the top of a dashboard page."""
    st.markdown(
        f"""
        <div class="page-hero">
            <div class="page-badge">{html.escape(badge)}</div>
            <h1>{html.escape(title)}</h1>
            <p>{html.escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_heading(title: str) -> None:
    """Render a styled section subheading."""
    st.markdown(
        f'<div class="section-heading">{html.escape(title)}</div>',
        unsafe_allow_html=True,
    )


def render_kpi_row(
    cards: list[dict[str, str]],
) -> None:
    """Render a horizontal row of styled dark KPI cards.

    Each card dict accepts: label, value, and optional sub and accent.
    """
    cols = st.columns(len(cards))
    for col, card in zip(cols, cards):
        accent = card.get("accent", ACCENT_BLUE)
        sub_html = (
            f'<div class="kpi-sub">{html.escape(card["sub"])}</div>'
            if card.get("sub")
            else ""
        )
        with col:
            st.markdown(
                f"""
                <div class="kpi-card" style="--kpi-accent: {accent};">
                    <div class="kpi-label">{html.escape(card["label"])}</div>
                    <div class="kpi-value">{html.escape(str(card["value"]))}</div>
                    {sub_html}
                </div>
                """,
                unsafe_allow_html=True,
            )


def style_plotly_fig(
    fig: go.Figure,
    title: str = "",
    height: int = 420,
    x_title: str = "",
    y_title: str = "",
    show_legend: bool = True,
) -> go.Figure:
    """Apply consistent dark sports-analytics styling to a Plotly figure."""
    layout_kwargs: dict[str, object] = {
        "template": "plotly_dark",
        "paper_bgcolor": "rgba(0, 0, 0, 0)",
        "plot_bgcolor": DARK_PLOT_BG,
        "height": height,
        "margin": dict(l=40, r=24, t=54 if title else 28, b=40),
        "font": dict(family="Inter, Segoe UI, sans-serif", color="#e2e8f0", size=12),
        "showlegend": show_legend,
        "legend": dict(
            bgcolor="rgba(17, 24, 39, 0.75)",
            bordercolor="#1e293b",
            borderwidth=1,
        ),
        "hoverlabel": dict(bgcolor="#0f172a", bordercolor="#38bdf8", font_color="#f8fafc"),
    }
    if title:
        layout_kwargs["title"] = dict(
            text=title,
            font=dict(size=15, color="#f8fafc"),
            x=0.01,
        )
    fig.update_layout(**layout_kwargs)
    fig.update_xaxes(
        title_text=x_title if x_title else None,
        gridcolor=GRID_COLOR,
        zerolinecolor=GRID_COLOR,
    )
    fig.update_yaxes(
        title_text=y_title if y_title else None,
        gridcolor=GRID_COLOR,
        zerolinecolor=GRID_COLOR,
    )
    return fig


def render_csv_download(
    df: pd.DataFrame,
    filename: str,
    label: str = "Download CSV Report",
    key: str | None = None,
) -> None:
    """Render a CSV download button when data is non-empty."""
    if df.empty:
        st.info("No rows match the current filter selection for CSV export.")
        return
    csv_bytes = df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label=f"⬇ {label}",
        data=csv_bytes,
        file_name=filename,
        mime="text/csv",
        key=key,
    )


def format_metric(val: object, decimals: int = 2, suffix: str = "") -> str:
    """Format numeric metrics cleanly, returning '—' for missing/NaN values."""
    if val is None or pd.isna(val):
        return "—"
    if decimals == 0:
        return f"{int(round(float(val))):,}{suffix}"
    return f"{float(val):,.{decimals}f}{suffix}"
