"""Page 6: Team Analysis — Wins, Win Percentage & Season-Wise Franchise Trends."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.dashboard_data import compute_team_summary, load_matches
from src.ui_theme import (
    ACCENT_AMBER,
    ACCENT_BLUE,
    ACCENT_CORAL,
    ACCENT_TEAL,
    render_csv_download,
    render_kpi_row,
    render_page_header,
    render_section_heading,
    style_plotly_fig,
)


render_page_header(
    title="Team Analysis",
    subtitle="Evaluate franchise consistency: total wins, matches played, win percentages, and season-by-season performance trajectories.",
    badge="Franchise Intelligence",
)

try:
    matches_df = load_matches()
except Exception as exc:
    st.error(f"Failed to load match dataset: {exc}")
    st.stop()

all_seasons = sorted(matches_df["season"].unique().tolist())
all_teams = sorted(set(matches_df["team1"].dropna()) | set(matches_df["team2"].dropna()))

with st.sidebar:
    st.subheader("Team Filters")
    selected_seasons = st.multiselect(
        "Seasons", options=all_seasons, default=all_seasons, key="team_seasons"
    )
    selected_teams = st.multiselect(
        "Select Teams to Compare", options=all_teams, default=all_teams, key="team_select"
    )

if not selected_seasons or not selected_teams:
    st.warning("Please select at least one season and one team in the sidebar.")
    st.stop()

f_matches = matches_df[matches_df["season"].isin(selected_seasons)].copy()
team_summary = compute_team_summary(f_matches)
team_summary = team_summary[team_summary["team"].isin(selected_teams)].reset_index(drop=True)

if team_summary.empty:
    st.warning("No team match records found for the selected filters.")
    st.stop()

top_wins_team = team_summary.sort_values("wins", ascending=False).iloc[0]
top_pct_team = team_summary.sort_values(["win_pct", "wins"], ascending=[False, False]).iloc[0]
most_played_team = team_summary.sort_values("matches_played", ascending=False).iloc[0]

render_kpi_row(
    [
        {
            "label": "Selected Franchises",
            "value": f"{len(team_summary)}",
            "sub": f"{min(selected_seasons)}–{max(selected_seasons)}",
            "accent": ACCENT_BLUE,
        },
        {
            "label": "Most Wins",
            "value": f"{int(top_wins_team['wins'])}",
            "sub": top_wins_team["team"],
            "accent": ACCENT_TEAL,
        },
        {
            "label": "Highest Win %",
            "value": f"{top_pct_team['win_pct']:.2f}%",
            "sub": top_pct_team["team"],
            "accent": ACCENT_AMBER,
        },
        {
            "label": "Most Matches Played",
            "value": f"{int(most_played_team['matches_played'])}",
            "sub": most_played_team["team"],
            "accent": ACCENT_CORAL,
        },
    ]
)

st.markdown("<br>", unsafe_allow_html=True)

col1, col2 = st.columns(2)
with col1:
    plot_df = team_summary.sort_values("wins", ascending=False)
    fig_comp = go.Figure()
    fig_comp.add_trace(
        go.Bar(
            name="Matches Played",
            x=plot_df["team"],
            y=plot_df["matches_played"],
            marker_color="#334155",
        )
    )
    fig_comp.add_trace(
        go.Bar(
            name="Wins",
            x=plot_df["team"],
            y=plot_df["wins"],
            marker_color=ACCENT_BLUE,
            text=plot_df["wins"],
            textposition="outside",
        )
    )
    fig_comp.update_layout(barmode="group")
    fig_comp.update_xaxes(tickangle=-32)
    style_plotly_fig(
        fig_comp,
        title="Matches Played vs. Wins by Team",
        height=440,
        y_title="Matches",
    )
    st.plotly_chart(fig_comp, width="stretch")

with col2:
    pct_df = team_summary.sort_values("win_pct", ascending=True)
    fig_pct = px.bar(
        pct_df,
        y="team",
        x="win_pct",
        orientation="h",
        text="win_pct",
        color="win_pct",
        color_continuous_scale="Teal",
        hover_data=["matches_played", "wins", "losses"],
        labels={"win_pct": "Win %", "team": ""},
    )
    fig_pct.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
    style_plotly_fig(
        fig_pct,
        title="Franchise Win Percentage (%)",
        height=440,
        x_title="Win Percentage (%)",
        show_legend=False,
    )
    st.plotly_chart(fig_pct, width="stretch")

# Season-wise team performance
render_section_heading("Season-Wise Team Performance")
season_rows: list[pd.DataFrame] = []
for yr in sorted(f_matches["season"].unique()):
    yr_df = compute_team_summary(f_matches[f_matches["season"] == yr])
    yr_df = yr_df[yr_df["team"].isin(selected_teams)].copy()
    yr_df["season"] = yr
    season_rows.append(yr_df)

team_season_hist = pd.concat(season_rows, ignore_index=True) if season_rows else pd.DataFrame()

if not team_season_hist.empty:
    tab_line, tab_heat = st.tabs(["Wins Trend Across Seasons", "Season-Wise Win Matrix"])
    with tab_line:
        fig_line = px.line(
            team_season_hist,
            x="season",
            y="wins",
            color="team",
            markers=True,
            hover_data=["matches_played", "win_pct"],
        )
        fig_line.update_xaxes(type="category")
        style_plotly_fig(
            fig_line,
            title="Season-by-Season Match Wins",
            height=430,
            x_title="Season",
            y_title="Wins",
        )
        st.plotly_chart(fig_line, width="stretch")
    with tab_heat:
        pivot_wins = team_season_hist.pivot(index="team", columns="season", values="wins").fillna(0)
        fig_heat = px.imshow(
            pivot_wins,
            text_auto=True,
            color_continuous_scale="YlGnBu",
            aspect="auto",
            labels=dict(x="Season", y="Team", color="Wins"),
        )
        style_plotly_fig(
            fig_heat,
            title="Team Wins Heatmap by Season",
            height=max(380, len(pivot_wins) * 34),
            show_legend=False,
        )
        st.plotly_chart(fig_heat, width="stretch")

st.dataframe(team_summary, width="stretch", hide_index=True)
render_csv_download(
    team_summary,
    "team_performance_summary.csv",
    "Download Team Analysis CSV",
    key="dl_team_summary",
)
