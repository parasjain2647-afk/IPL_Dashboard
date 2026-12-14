"""Page 5: Season Analysis — Champion, Orange/Purple Cap, Teams & Player Stats."""

import plotly.express as px
import streamlit as st

from src.dashboard_data import (
    compute_team_summary,
    get_deliveries_with_season,
    get_season_winners,
    load_matches,
    load_precomputed_tables,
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
    title="Season Analysis",
    subtitle="Deep dive into any IPL season: champion, Orange & Purple Cap leaders, franchise standings, and player leaderboards.",
    badge="Season-Wise Breakdown",
)

try:
    matches_df = load_matches()
    deliv_df = get_deliveries_with_season()
    season_stats_df = load_precomputed_tables()["season"]
    winners_df = get_season_winners()
except Exception as exc:
    st.error(f"Failed to load season analysis data: {exc}")
    st.stop()

all_seasons = sorted(matches_df["season"].unique().tolist())

with st.sidebar:
    st.subheader("Season Selection")
    selected_season = st.selectbox(
        "Select IPL Season",
        options=all_seasons,
        index=len(all_seasons) - 1,
        key="season_select",
    )
    player_filter = st.text_input(
        "Filter Season Players", placeholder="Search player name...", key="season_player_search"
    )

s_matches = matches_df[matches_df["season"] == selected_season]
s_deliv = deliv_df[deliv_df["season"] == selected_season]
s_players = season_stats_df[season_stats_df["season"] == selected_season].copy()
s_winner_row = winners_df[winners_df["season"] == selected_season].iloc[0]

top_bat = s_players[s_players["is_top_batsman"]].sort_values("runs", ascending=False).iloc[0]
top_bowl = s_players[s_players["is_top_bowler"]].sort_values("wickets", ascending=False).iloc[0]

total_matches = len(s_matches)
total_runs = int(s_deliv["total_runs"].sum())

render_kpi_row(
    [
        {
            "label": f"{selected_season} Champion",
            "value": str(s_winner_row["winner"]),
            "sub": f"Beat {s_winner_row['runner_up']} on {s_winner_row['date']}",
            "accent": ACCENT_AMBER,
        },
        {
            "label": "Total Matches",
            "value": f"{total_matches}",
            "sub": f"{s_matches['venue'].nunique()} venues",
            "accent": ACCENT_BLUE,
        },
        {
            "label": "Total Runs",
            "value": f"{total_runs:,}",
            "sub": f"{int(s_deliv['is_wicket'].sum()):,} total wickets",
            "accent": ACCENT_TEAL,
        },
        {
            "label": "Top Batsman",
            "value": str(top_bat["player"]),
            "sub": f"{int(top_bat['runs'])} runs (SR {top_bat['strike_rate']:.2f})",
            "accent": ACCENT_INDIGO,
        },
        {
            "label": "Top Bowler",
            "value": str(top_bowl["player"]),
            "sub": f"{int(top_bowl['wickets'])} wickets (Econ {top_bowl['economy']:.2f})",
            "accent": ACCENT_CORAL,
        },
    ]
)

st.markdown("<br>", unsafe_allow_html=True)

# Team Performance in selected season
render_section_heading(f"Team Performance in IPL {selected_season}")
team_season_df = compute_team_summary(s_matches)
fig_team = px.bar(
    team_season_df.sort_values("wins", ascending=True),
    y="team",
    x="wins",
    orientation="h",
    text="wins",
    color="win_pct",
    color_continuous_scale="Blues",
    hover_data={"matches_played": True, "losses": True, "win_pct": ":.2f"},
    labels={"wins": "Wins", "team": "Team", "win_pct": "Win %"},
)
fig_team.update_traces(textposition="outside")
style_plotly_fig(
    fig_team,
    title=f"Franchise Wins & Win % — {selected_season}",
    height=max(340, len(team_season_df) * 34),
    x_title="Matches Won",
    y_title="",
    show_legend=False,
)
st.plotly_chart(fig_team, width="stretch")

# Top 10 Batters & Top 10 Bowlers in selected season
col1, col2 = st.columns(2)
with col1:
    top10_bat = (
        s_players[s_players["batting_innings"] > 0]
        .sort_values("runs", ascending=False)
        .head(10)
        .iloc[::-1]
    )
    fig_sbat = px.bar(
        top10_bat,
        y="player",
        x="runs",
        orientation="h",
        text="runs",
        color_discrete_sequence=[ACCENT_BLUE],
        hover_data=["batting_innings", "batting_average", "strike_rate", "sixes"],
    )
    fig_sbat.update_traces(textposition="outside")
    style_plotly_fig(
        fig_sbat,
        title=f"Top 10 Run Scorers ({selected_season})",
        x_title="Runs",
        show_legend=False,
    )
    st.plotly_chart(fig_sbat, width="stretch")

with col2:
    top10_bowl = (
        s_players[s_players["bowling_innings"] > 0]
        .sort_values(["wickets", "economy"], ascending=[False, True])
        .head(10)
        .iloc[::-1]
    )
    fig_sbowl = px.bar(
        top10_bowl,
        y="player",
        x="wickets",
        orientation="h",
        text="wickets",
        color_discrete_sequence=[ACCENT_CORAL],
        hover_data=["bowling_innings", "overs_bowled", "economy", "bowling_average"],
    )
    fig_sbowl.update_traces(textposition="outside")
    style_plotly_fig(
        fig_sbowl,
        title=f"Top 10 Wicket Takers ({selected_season})",
        x_title="Wickets",
        show_legend=False,
    )
    st.plotly_chart(fig_sbowl, width="stretch")

# Season-wise player statistics table
render_section_heading(f"Season {selected_season} Player Statistics")
if player_filter.strip():
    s_players = s_players[
        s_players["player"].str.contains(player_filter.strip(), case=False, na=False)
    ]

if s_players.empty:
    st.warning("No players match your search filter in this season.")
else:
    cols_show = [
        "player",
        "batting_innings",
        "runs",
        "batting_average",
        "strike_rate",
        "fours",
        "sixes",
        "highest_score",
        "bowling_innings",
        "wickets",
        "overs_bowled",
        "economy",
    ]
    st.dataframe(s_players[cols_show], width="stretch", hide_index=True)

render_csv_download(
    s_players,
    f"season_{selected_season}_player_stats.csv",
    f"Download IPL {selected_season} Player Stats CSV",
    key="dl_season_stats",
)
