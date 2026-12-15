"""Shared dark-theme UI styling, KPI cards, and Plotly helpers for IPL Analytics."""

import html
import pandas as pd
import plotly.graph_objects as go
import streamlit as st


ACCENT_BLUE = "#60a5fa"
ACCENT_TEAL = "#34d399"
ACCENT_AMBER = "#fbbf24"
ACCENT_CORAL = "#fb7185"
ACCENT_INDIGO = "#a78bfa"
DARK_CARD_BG = "#111827"
DARK_PLOT_BG = "rgba(15, 23, 42, 0.42)"
GRID_COLOR = "#263449"


def inject_custom_css() -> None:
    """Inject premium dark sports-analytics CSS into the active Streamlit page."""
    st.markdown(
        """
        <style>
        :root { --line: rgba(148, 163, 184, .15); }
        html, body, [class*="css"] { font-family: Inter, ui-sans-serif, system-ui, sans-serif; }
        .stApp {
            background:
                radial-gradient(ellipse at 78% -15%, rgba(16, 185, 129, .13), transparent 38%),
                radial-gradient(ellipse at 0% 20%, rgba(59, 130, 246, .08), transparent 35%),
                #080d18;
        }
        .block-container {
            padding-top: 2rem;
            padding-bottom: 3rem;
            max-width: 1500px;
        }
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0b1220 0%, #0b101b 100%);
            border-right: 1px solid var(--line);
        }
        section[data-testid="stSidebar"] > div { padding-top: 1.2rem; }
        section[data-testid="stSidebar"] [data-testid="stNavSection"] {
            border-bottom: 1px solid var(--line); padding-bottom: .7rem;
        }
        section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
        section[data-testid="stSidebar"] label { color: #aebbd0; }
        section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
            color: #d5deea; font-size: .82rem; font-weight: 600;
        }
        section[data-testid="stSidebar"] [data-baseweb="select"] > div,
        section[data-testid="stSidebar"] input {
            background: #101a2b; border-color: #28364b; border-radius: 10px;
        }
        section[data-testid="stSidebar"] [data-testid="stSubheader"] {
            padding-top: .7rem; margin-bottom: .3rem;
        }
        .sidebar-brand {
            padding: 1rem; margin: .2rem 0 1rem; border-radius: 16px;
            background: linear-gradient(135deg, rgba(16, 185, 129, .17), rgba(30, 41, 59, .55) 72%);
            border: 1px solid rgba(52, 211, 153, .24);
            box-shadow: 0 14px 34px rgba(0, 0, 0, .2);
        }
        .sidebar-brand h2 {
            margin: 0; font-size: 1.18rem; font-weight: 800;
            letter-spacing: -.025em; color: #f8fafc;
        }
        .sidebar-brand p {
            margin: .35rem 0 0; font-size: .73rem; color: #a7b8ca;
            letter-spacing: .025em;
        }
        .page-hero {
            position: relative; overflow: hidden;
            padding: 1.55rem 1.7rem; margin-bottom: 1.45rem; border-radius: 20px;
            background: linear-gradient(112deg, rgba(17, 28, 45, .98) 0%, rgba(13, 26, 39, .96) 62%, rgba(6, 95, 70, .34) 100%);
            border: 1px solid rgba(148, 163, 184, .17);
            box-shadow: 0 18px 48px rgba(0, 0, 0, .24);
        }
        .page-hero:after {
            content: ""; position: absolute; right: -42px; top: -110px;
            width: 270px; height: 270px; border-radius: 50%;
            border: 1px solid rgba(52, 211, 153, .14);
            box-shadow: 0 0 0 28px rgba(52, 211, 153, .025), 0 0 0 58px rgba(52, 211, 153, .02);
            pointer-events: none;
        }
        .page-badge {
            display: inline-flex; align-items: center; gap: .45rem;
            padding: .27rem .7rem; margin-bottom: .65rem; border-radius: 999px;
            font-size: .68rem; font-weight: 800; letter-spacing: .1em; text-transform: uppercase;
            color: #6ee7b7; background: rgba(16, 185, 129, .1);
            border: 1px solid rgba(52, 211, 153, .22);
        }
        .page-badge:before { content: ""; width: 6px; height: 6px; border-radius: 50%; background: #34d399; box-shadow: 0 0 10px #34d399; }
        .page-hero h1 {
            position: relative; z-index: 1; margin: 0; font-size: clamp(1.7rem, 3vw, 2.35rem);
            font-weight: 800; letter-spacing: -.045em; color: #f8fafc; line-height: 1.15;
        }
        .page-hero p {
            position: relative; z-index: 1; max-width: 850px; margin: .55rem 0 0;
            font-size: .9rem; line-height: 1.6; color: #a9b8ca;
        }
        .kpi-card {
            position: relative; overflow: hidden; min-height: 112px;
            background: linear-gradient(145deg, rgba(20, 31, 49, .96), rgba(13, 21, 35, .96));
            border: 1px solid rgba(148, 163, 184, .14);
            border-top: 2px solid var(--kpi-accent, #60a5fa); border-radius: 15px;
            padding: 1rem 1.05rem; box-shadow: 0 10px 24px rgba(0, 0, 0, .17);
            height: 100%; transition: transform .18s ease, border-color .18s ease;
        }
        .kpi-card:after { content: ""; position:absolute; right:-28px; bottom:-55px; width:100px; height:100px; border-radius:50%; background:var(--kpi-accent); opacity:.055; filter:blur(2px); }
        .kpi-card:hover { transform: translateY(-2px); border-color: rgba(148, 163, 184, .28); }
        .kpi-label {
            font-size: .69rem; font-weight: 700; text-transform: uppercase;
            letter-spacing: .085em; color: #9aaac0; margin-bottom: .45rem;
        }
        .kpi-value {
            font-size: clamp(1.45rem, 2vw, 1.8rem); font-weight: 800;
            color: #f8fafc; line-height: 1.1; letter-spacing: -.04em;
        }
        .kpi-sub {
            margin-top: .5rem; font-size: .72rem; color: #8292a8;
        }
        .section-heading {
            display:flex; align-items:center; gap:.55rem;
            font-size: 1.02rem; font-weight: 750; color: #e6edf7;
            margin: 1.15rem 0 .65rem; padding: .15rem 0 .15rem .7rem;
            border-left: 3px solid #34d399; letter-spacing: -.015em;
        }
        div[data-testid="stPlotlyChart"] > div {
            border: 1px solid rgba(148, 163, 184, .1); border-radius: 14px; overflow: hidden;
        }
        div[data-testid="stAlert"] { border-radius: 12px; }
        div[data-testid="stDownloadButton"] button, .stButton button {
            border-radius: 10px; border: 1px solid rgba(52, 211, 153, .3);
            background: rgba(16, 185, 129, .1); color: #a7f3d0; font-weight: 650;
            transition: all .18s ease;
        }
        div[data-testid="stDownloadButton"] button:hover, .stButton button:hover {
            border-color: rgba(52, 211, 153, .65); background: rgba(16, 185, 129, .18); color: #ecfdf5;
        }
        hr { border-color: var(--line); }
        @media (max-width: 700px) {
            .block-container { padding-top: 1rem; }
            .page-hero { padding: 1.2rem; border-radius: 16px; }
            .kpi-card { min-height: 100px; padding: .85rem; }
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
                <h2>IPL Analytics</h2>
                <p>TOURNAMENT INTELLIGENCE | 2008-2017</p>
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
