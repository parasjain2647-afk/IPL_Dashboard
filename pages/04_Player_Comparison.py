"""Page 4: Head-to-Head Player Comparison across Batting, Bowling & Seasons."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from src.analytics import compute_player_comparison
from src.dashboard_data import (
    get_filtered_batting_stats,
    get_filtered_bowling_stats,
    load_matches,
    load_precomputed_tables,
)
from src.ui_theme import (
    ACCENT_BLUE,
    ACCENT_CORAL,
    ACCENT_TEAL,
    format_metric,
    render_csv_download,
    render_page_header,
    render_section_heading,
    style_plotly_fig,
)


render_page_header(
    title="Player Comparison",
    subtitle="Compare any two IPL players head-to-head across batting, bowling, boundary hitting, and season-by-season consistency.",
    badge="Head-to-Head Scouting",
)

try:
    matches_df = load_matches()
    tables = load_precomputed_tables()
    comp_career = tables["comparison"]
    season_stats_df = tables["season"]
except Exception as exc:
    st.error(f"Failed to load player comparison datasets: {exc}")
    st.stop()

all_seasons = sorted(matches_df["season"].unique().tolist())

with st.sidebar:
    st.subheader("Comparison Scope")
    selected_seasons = st.multiselect(
        "Seasons Included", options=all_seasons, default=all_seasons, key="comp_seasons"
    )

if not selected_seasons:
    st.warning("Please select at least one season in the sidebar.")
    st.stop()

if set(selected_seasons) == set(all_seasons):
    comp_df = comp_career.copy()
else:
    bat_f = get_filtered_batting_stats(tuple(selected_seasons), ())
    bowl_f = get_filtered_bowling_stats(tuple(selected_seasons), ())
    comp_df = compute_player_comparison(bat_f, bowl_f)

if comp_df.empty:
    st.warning("No player data available for the selected seasons.")
    st.stop()

player_names = sorted(comp_df["player"].tolist())
default_p1 = player_names.index("V Kohli") if "V Kohli" in player_names else 0
default_p2 = (
    player_names.index("SK Raina")
    if "SK Raina" in player_names
    else (1 if len(player_names) > 1 else 0)
)

sel_col1, sel_col2 = st.columns(2)
with sel_col1:
    player_1 = st.selectbox("Select Player 1", options=player_names, index=default_p1, key="comp_p1")
with sel_col2:
    player_2 = st.selectbox("Select Player 2", options=player_names, index=default_p2, key="comp_p2")

if player_1 == player_2:
    st.warning("Please select two different players for a meaningful comparison.")

row1 = comp_df[comp_df["player"] == player_1].iloc[0]
row2 = comp_df[comp_df["player"] == player_2].iloc[0]

# Side-by-side comparison cards
metrics_spec = [
    ("Total Runs", "runs", 0),
    ("Batting Average", "batting_average", 2),
    ("Strike Rate", "strike_rate", 2),
    ("Fours", "fours", 0),
    ("Sixes", "sixes", 0),
    ("Total Wickets", "wickets", 0),
    ("Economy Rate", "economy", 2),
]

render_section_heading(f"{player_1} vs {player_2}")
cols = st.columns(len(metrics_spec))
for col, (label, field, dec) in zip(cols, metrics_spec):
    v1_str = format_metric(row1[field], decimals=dec)
    v2_str = format_metric(row2[field], decimals=dec)
    with col:
        st.markdown(
            f"""
            <div class="kpi-card" style="--kpi-accent: {ACCENT_BLUE};">
                <div class="kpi-label">{label}</div>
                <div style="font-size:1.15rem;font-weight:800;color:{ACCENT_BLUE};margin-top:4px;">
                    {player_1.split()[-1]}: {v1_str}
                </div>
                <div style="font-size:1.15rem;font-weight:800;color:{ACCENT_TEAL};margin-top:4px;">
                    {player_2.split()[-1]}: {v2_str}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

st.markdown("<br>", unsafe_allow_html=True)

# Grouped Bar Chart + Normalized Radar Chart
chart_col1, chart_col2 = st.columns([1.2, 1.0])

with chart_col1:
    fig_bar = make_subplots(
        rows=1,
        cols=2,
        subplot_titles=("Volume Metrics (Runs, 4s, 6s, Wickets)", "Rate Metrics (Avg, SR, Economy)"),
    )
    vol_labels = ["Runs", "Fours", "Sixes", "Wickets"]
    vol_fields = ["runs", "fours", "sixes", "wickets"]
    fig_bar.add_trace(
        go.Bar(
            name=player_1,
            x=vol_labels,
            y=[float(row1[f]) for f in vol_fields],
            marker_color=ACCENT_BLUE,
            text=[int(row1[f]) for f in vol_fields],
            textposition="auto",
        ),
        row=1,
        col=1,
    )
    fig_bar.add_trace(
        go.Bar(
            name=player_2,
            x=vol_labels,
            y=[float(row2[f]) for f in vol_fields],
            marker_color=ACCENT_TEAL,
            text=[int(row2[f]) for f in vol_fields],
            textposition="auto",
        ),
        row=1,
        col=1,
    )

    rate_labels = ["Bat Avg", "Strike Rate", "Economy"]
    rate_fields = ["batting_average", "strike_rate", "economy"]
    r1_vals = [0.0 if pd.isna(row1[f]) else float(row1[f]) for f in rate_fields]
    r2_vals = [0.0 if pd.isna(row2[f]) else float(row2[f]) for f in rate_fields]
    fig_bar.add_trace(
        go.Bar(
            name=player_1,
            x=rate_labels,
            y=r1_vals,
            marker_color=ACCENT_BLUE,
            text=[format_metric(row1[f], 2) for f in rate_fields],
            textposition="auto",
            showlegend=False,
        ),
        row=1,
        col=2,
    )
    fig_bar.add_trace(
        go.Bar(
            name=player_2,
            x=rate_labels,
            y=r2_vals,
            marker_color=ACCENT_TEAL,
            text=[format_metric(row2[f], 2) for f in rate_fields],
            textposition="auto",
            showlegend=False,
        ),
        row=1,
        col=2,
    )
    fig_bar.update_layout(barmode="group")
    style_plotly_fig(fig_bar, title="Head-to-Head Metric Breakdown", height=430)
    st.plotly_chart(fig_bar, width="stretch")

with chart_col2:
    # Normalize against dataset maxima so radar axes are comparable (0 to 100)
    radar_specs = [
        ("Runs", "runs", False),
        ("Bat Avg", "batting_average", False),
        ("Strike Rate", "strike_rate", False),
        ("Fours", "fours", False),
        ("Sixes", "sixes", False),
        ("Wickets", "wickets", False),
    ]
    cats = [c for c, _, _ in radar_specs]
    p1_norm, p2_norm = [], []
    for _, field, _ in radar_specs:
        max_val = float(comp_df[field].max(skipna=True) or 1.0)
        max_val = max_val if max_val > 0 else 1.0
        v1 = 0.0 if pd.isna(row1[field]) else float(row1[field])
        v2 = 0.0 if pd.isna(row2[field]) else float(row2[field])
        p1_norm.append(round((v1 / max_val) * 100, 1))
        p2_norm.append(round((v2 / max_val) * 100, 1))

    fig_radar = go.Figure()
    fig_radar.add_trace(
        go.Scatterpolar(
            r=p1_norm + [p1_norm[0]],
            theta=cats + [cats[0]],
            fill="toself",
            name=player_1,
            line=dict(color=ACCENT_BLUE, width=2.5),
            fillcolor="rgba(56, 189, 248, 0.22)",
        )
    )
    fig_radar.add_trace(
        go.Scatterpolar(
            r=p2_norm + [p2_norm[0]],
            theta=cats + [cats[0]],
            fill="toself",
            name=player_2,
            line=dict(color=ACCENT_TEAL, width=2.5),
            fillcolor="rgba(45, 212, 191, 0.22)",
        )
    )
    fig_radar.update_layout(
        polar=dict(
            bgcolor="rgba(17, 24, 39, 0.55)",
            radialaxis=dict(visible=True, range=[0, 100], gridcolor="#1e293b"),
            angularaxis=dict(gridcolor="#1e293b"),
        )
    )
    style_plotly_fig(fig_radar, title="Normalized Skill Profile (0–100 vs Cohort Max)", height=430)
    st.plotly_chart(fig_radar, width="stretch")

# Season-by-season trajectory for the two selected players
render_section_heading("Season-by-Season Performance Trajectory")
traj_df = season_stats_df[
    season_stats_df["season"].isin(selected_seasons)
    & season_stats_df["player"].isin([player_1, player_2])
].sort_values("season")

if not traj_df.empty:
    traj_metric = st.radio(
        "Trajectory Metric",
        options=["runs", "wickets", "strike_rate", "economy"],
        format_func=lambda m: {
            "runs": "Runs per Season",
            "wickets": "Wickets per Season",
            "strike_rate": "Strike Rate per Season",
            "economy": "Economy per Season",
        }[m],
        horizontal=True,
        key="comp_traj_metric",
    )
    fig_traj = go.Figure()
    for p_name, color in [(player_1, ACCENT_BLUE), (player_2, ACCENT_CORAL)]:
        sub = traj_df[traj_df["player"] == p_name]
        fig_traj.add_trace(
            go.Scatter(
                x=sub["season"].astype(str),
                y=sub[traj_metric],
                mode="lines+markers",
                name=p_name,
                line=dict(color=color, width=3),
                marker=dict(size=8),
            )
        )
    style_plotly_fig(
        fig_traj,
        title=f"Seasonal Comparison: {traj_metric.replace('_', ' ').title()}",
        height=380,
        x_title="Season",
        y_title=traj_metric.replace("_", " ").title(),
    )
    st.plotly_chart(fig_traj, width="stretch")

# Full comparison table & CSV download
comp_export = pd.DataFrame([row1, row2]).reset_index(drop=True)
st.dataframe(comp_export, width="stretch", hide_index=True)
safe_p1 = player_1.replace(" ", "_")
safe_p2 = player_2.replace(" ", "_")
render_csv_download(
    comp_export,
    f"player_comparison_{safe_p1}_vs_{safe_p2}.csv",
    "Download Head-to-Head Comparison CSV",
    key="dl_comparison",
)
