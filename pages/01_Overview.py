"""Page 1: Executive Overview of IPL Matches, Runs, Wickets, Seasons, and Teams."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.dashboard_data import (
    compute_team_summary,
    get_deliveries_with_season,
    load_matches,
)
from src.ui_theme import (
    ACCENT_AMBER,
    ACCENT_BLUE,
    ACCENT_CORAL,
    ACCENT_INDIGO,
    ACCENT_TEAL,
    render_csv_download,
    render_kpi_row,
    render_page_header,
    render_section_heading,
    style_plotly_fig,
)


render_page_header(
    title="IPL Analytics – IPL Player Performance Analytics Dashboard",
    subtitle="Executive overview of tournament scale, seasonal scoring trends, and franchise success (2008–2017).",
    badge="Overview • Tournament Intelligence",
)

try:
    matches_df = load_matches()
    deliv_df = get_deliveries_with_season()
except Exception as exc:
    st.error(f"Failed to load IPL datasets: {exc}")
    st.stop()

all_seasons = sorted(matches_df["season"].unique().tolist())
all_teams = sorted(set(matches_df["team1"].dropna()) | set(matches_df["team2"].dropna()))

with st.sidebar:
    st.subheader("Overview Filters")
    selected_seasons = st.multiselect(
        "Seasons",
        options=all_seasons,
        default=all_seasons,
        key="overview_seasons",
    )
    selected_teams = st.multiselect(
        "Teams (Optional Filter)",
        options=all_teams,
        default=[],
        key="overview_teams",
    )

if not selected_seasons:
    st.warning("Please select at least one IPL season in the sidebar to display metrics.")
    st.stop()

filtered_matches = matches_df[matches_df["season"].isin(selected_seasons)].copy()
if selected_teams:
    filtered_matches = filtered_matches[
        filtered_matches["team1"].isin(selected_teams)
        | filtered_matches["team2"].isin(selected_teams)
    ]

if filtered_matches.empty:
    st.warning("No matches match the selected Season and Team filters.")
    st.stop()

filtered_match_ids = set(filtered_matches["id"])
filtered_deliv = deliv_df[deliv_df["match_id"].isin(filtered_match_ids)].copy()

total_matches = len(filtered_matches)
total_runs = int(filtered_deliv["total_runs"].sum())
total_wickets = int(filtered_deliv["is_wicket"].sum())
total_seasons = int(filtered_matches["season"].nunique())
active_teams = len(
    set(filtered_matches["team1"].dropna()) | set(filtered_matches["team2"].dropna())
)

render_kpi_row(
    [
        {
            "label": "Total Matches",
            "value": f"{total_matches:,}",
            "sub": f"{int((filtered_matches['result'] == 'tie').sum())} tied • {int((filtered_matches['result'] == 'no result').sum())} no-result",
            "accent": ACCENT_BLUE,
        },
        {
            "label": "Total Runs",
            "value": f"{total_runs:,}",
            "sub": f"{int(filtered_deliv[filtered_deliv['batsman_runs'] == 6].shape[0]):,} sixes • {int(filtered_deliv[filtered_deliv['batsman_runs'] == 4].shape[0]):,} fours",
            "accent": ACCENT_TEAL,
        },
        {
            "label": "Total Wickets",
            "value": f"{total_wickets:,}",
            "sub": f"{int(filtered_deliv['is_bowler_wicket'].sum()):,} bowler-credited",
            "accent": ACCENT_CORAL,
        },
        {
            "label": "Total Seasons",
            "value": f"{total_seasons}",
            "sub": f"{min(selected_seasons)}–{max(selected_seasons)}",
            "accent": ACCENT_AMBER,
        },
        {
            "label": "Total Teams",
            "value": f"{active_teams}",
            "sub": "Standardized franchises",
            "accent": ACCENT_INDIGO,
        },
    ]
)

st.markdown("<br>", unsafe_allow_html=True)

# Season trends
matches_per_season = (
    filtered_matches.groupby("season", as_index=False)["id"]
    .count()
    .rename(columns={"id": "matches"})
    .sort_values("season")
)
runs_per_season = (
    filtered_deliv.groupby("season", as_index=False)["total_runs"]
    .sum()
    .sort_values("season")
)

col1, col2 = st.columns(2)

with col1:
    fig_matches = px.bar(
        matches_per_season,
        x="season",
        y="matches",
        text="matches",
        color_discrete_sequence=[ACCENT_BLUE],
    )
    fig_matches.update_traces(textposition="outside")
    fig_matches.update_xaxes(type="category")
    style_plotly_fig(
        fig_matches,
        title="Matches per Season",
        x_title="Season",
        y_title="Matches Played",
        show_legend=False,
    )
    st.plotly_chart(fig_matches, width="stretch")

with col2:
    fig_runs = go.Figure()
    fig_runs.add_trace(
        go.Scatter(
            x=runs_per_season["season"].astype(str),
            y=runs_per_season["total_runs"],
            mode="lines+markers+text",
            text=runs_per_season["total_runs"].apply(lambda v: f"{v:,}"),
            textposition="top center",
            line=dict(color=ACCENT_TEAL, width=3),
            marker=dict(size=9, color=ACCENT_TEAL),
            fill="tozeroy",
            fillcolor="rgba(45, 212, 191, 0.12)",
            name="Total Runs",
        )
    )
    style_plotly_fig(
        fig_runs,
        title="Total Runs Scored per Season",
        x_title="Season",
        y_title="Total Runs",
        show_legend=False,
    )
    st.plotly_chart(fig_runs, width="stretch")

# Team Performance Chart
render_section_heading("Franchise Win Leaderboard")
team_summary = compute_team_summary(filtered_matches)
if selected_teams:
    team_summary = team_summary[team_summary["team"].isin(selected_teams)]

team_plot_df = team_summary.sort_values("wins", ascending=True)
fig_teams = px.bar(
    team_plot_df,
    y="team",
    x="wins",
    orientation="h",
    text="wins",
    color="win_pct",
    color_continuous_scale="Tealgrn",
    hover_data={"matches_played": True, "losses": True, "win_pct": ":.2f"},
    labels={"win_pct": "Win %", "wins": "Wins", "team": "Team"},
)
fig_teams.update_traces(textposition="outside")
style_plotly_fig(
    fig_teams,
    title="Team Performance (Total Wins Colored by Win %)",
    height=max(380, len(team_plot_df) * 34),
    x_title="Matches Won",
    y_title="",
    show_legend=False,
)
st.plotly_chart(fig_teams, width="stretch")

# Export summary
season_overview_export = matches_per_season.merge(runs_per_season, on="season", how="left")
col_dl1, col_dl2 = st.columns(2)
with col_dl1:
    render_csv_download(
        season_overview_export,
        "overview_season_summary.csv",
        "Download Season Summary CSV",
        key="dl_overview_season",
    )
with col_dl2:
    render_csv_download(
        team_summary,
        "overview_team_summary.csv",
        "Download Team Performance CSV",
        key="dl_overview_teams",
    )
