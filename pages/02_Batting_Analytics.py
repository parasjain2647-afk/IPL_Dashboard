"""Page 2: Batting Analytics — Leaders, Averages, Strike Rates, Boundaries & Search."""

import plotly.express as px
import streamlit as st

from src.dashboard_data import get_filtered_batting_stats, load_matches
from src.ui_theme import (
    ACCENT_AMBER,
    ACCENT_BLUE,
    ACCENT_CORAL,
    ACCENT_INDIGO,
    ACCENT_TEAL,
    format_metric,
    render_csv_download,
    render_kpi_row,
    render_page_header,
    render_section_heading,
    style_plotly_fig,
)


render_page_header(
    title="Batting Analytics",
    subtitle="Explore run scorers, batting averages, strike rates, and boundary hitters with cricket-accurate rules (wides excluded from balls faced; retired hurt counted as not out).",
    badge="Batting Performance Engine",
)

try:
    matches_df = load_matches()
except Exception as exc:
    st.error(f"Failed to load match metadata: {exc}")
    st.stop()

all_seasons = sorted(matches_df["season"].unique().tolist())
all_teams = sorted(set(matches_df["team1"].dropna()) | set(matches_df["team2"].dropna()))

with st.sidebar:
    st.subheader("Batting Filters")
    selected_seasons = st.multiselect(
        "Seasons", options=all_seasons, default=all_seasons, key="bat_seasons"
    )
    selected_teams = st.multiselect(
        "Batting Teams", options=all_teams, default=[], key="bat_teams"
    )
    player_search = st.text_input(
        "Search Player Name", placeholder="e.g. Kohli, Raina, Dhoni", key="bat_search"
    )
    min_innings = st.slider(
        "Min Innings (for Batting Avg)", 1, 50, 20, key="bat_min_inn"
    )
    min_balls = st.slider(
        "Min Balls Faced (for Strike Rate)", 30, 1000, 300, step=30, key="bat_min_balls"
    )

if not selected_seasons:
    st.warning("Please select at least one season in the sidebar.")
    st.stop()

try:
    bat_df = get_filtered_batting_stats(
        tuple(selected_seasons), tuple(selected_teams)
    )
except Exception as exc:
    st.error(f"Error computing batting statistics: {exc}")
    st.stop()

if player_search.strip():
    bat_df = bat_df[
        bat_df["player"].str.contains(player_search.strip(), case=False, na=False)
    ]

if bat_df.empty:
    st.warning("No batting records match the selected filters.")
    st.stop()

top_scorer = bat_df.sort_values("total_runs", ascending=False).iloc[0]
avg_qual = bat_df[(bat_df["innings"] >= min_innings) & bat_df["batting_average"].notna()]
sr_qual = bat_df[(bat_df["balls_faced"] >= min_balls) & bat_df["strike_rate"].notna()]

best_avg_player = (
    avg_qual.sort_values("batting_average", ascending=False).iloc[0]
    if not avg_qual.empty
    else None
)
best_sr_player = (
    sr_qual.sort_values("strike_rate", ascending=False).iloc[0]
    if not sr_qual.empty
    else None
)

render_kpi_row(
    [
        {
            "label": "Qualifying Batters",
            "value": f"{len(bat_df):,}",
            "sub": f"{int(bat_df['total_runs'].sum()):,} total batsman runs",
            "accent": ACCENT_BLUE,
        },
        {
            "label": "Top Run Scorer",
            "value": f"{int(top_scorer['total_runs']):,}",
            "sub": f"{top_scorer['player']} (HS {top_scorer['highest_score_display']})",
            "accent": ACCENT_TEAL,
        },
        {
            "label": f"Best Avg (≥{min_innings} Inn)",
            "value": format_metric(best_avg_player["batting_average"]) if best_avg_player is not None else "—",
            "sub": best_avg_player["player"] if best_avg_player is not None else "No qualifier",
            "accent": ACCENT_AMBER,
        },
        {
            "label": f"Best SR (≥{min_balls} Balls)",
            "value": format_metric(best_sr_player["strike_rate"]) if best_sr_player is not None else "—",
            "sub": best_sr_player["player"] if best_sr_player is not None else "No qualifier",
            "accent": ACCENT_CORAL,
        },
        {
            "label": "Boundaries",
            "value": f"{int(bat_df['fours'].sum()):,} / {int(bat_df['sixes'].sum()):,}",
            "sub": "Fours / Sixes",
            "accent": ACCENT_INDIGO,
        },
    ]
)

st.markdown("<br>", unsafe_allow_html=True)

# Row 1: Top 10 Run Scorers & Top 10 Batting Averages
col1, col2 = st.columns(2)
with col1:
    top_runs = bat_df.sort_values("total_runs", ascending=False).head(10).iloc[::-1]
    fig_runs = px.bar(
        top_runs,
        y="player",
        x="total_runs",
        orientation="h",
        text="total_runs",
        color="strike_rate",
        color_continuous_scale="Blues",
        hover_data=["innings", "batting_average", "highest_score_display", "fours", "sixes"],
        labels={"total_runs": "Total Runs", "player": "Player", "strike_rate": "SR"},
    )
    fig_runs.update_traces(textposition="outside")
    style_plotly_fig(fig_runs, title="Top 10 Run Scorers", x_title="Runs", show_legend=False)
    st.plotly_chart(fig_runs, width="stretch")

with col2:
    if avg_qual.empty:
        st.info(f"No batters meet the minimum {min_innings} innings filter.")
    else:
        top_avg = avg_qual.sort_values("batting_average", ascending=False).head(10).iloc[::-1]
        fig_avg = px.bar(
            top_avg,
            y="player",
            x="batting_average",
            orientation="h",
            text="batting_average",
            color_discrete_sequence=[ACCENT_TEAL],
            hover_data=["innings", "dismissals", "not_outs", "total_runs"],
        )
        fig_avg.update_traces(texttemplate="%{text:.2f}", textposition="outside")
        style_plotly_fig(
            fig_avg,
            title=f"Top 10 Batting Averages (Min {min_innings} Innings)",
            x_title="Batting Average",
            show_legend=False,
        )
        st.plotly_chart(fig_avg, width="stretch")

# Row 2: Top 10 Strike Rates & Fours / Sixes
col3, col4 = st.columns(2)
with col3:
    if sr_qual.empty:
        st.info(f"No batters meet the minimum {min_balls} balls faced filter.")
    else:
        top_sr = sr_qual.sort_values("strike_rate", ascending=False).head(10).iloc[::-1]
        fig_sr = px.bar(
            top_sr,
            y="player",
            x="strike_rate",
            orientation="h",
            text="strike_rate",
            color_discrete_sequence=[ACCENT_AMBER],
            hover_data=["total_runs", "balls_faced", "sixes"],
        )
        fig_sr.update_traces(texttemplate="%{text:.2f}", textposition="outside")
        style_plotly_fig(
            fig_sr,
            title=f"Top 10 Strike Rates (Min {min_balls} Balls)",
            x_title="Strike Rate",
            show_legend=False,
        )
        st.plotly_chart(fig_sr, width="stretch")

with col4:
    boundary_tab1, boundary_tab2 = st.tabs(["Most Fours (4s)", "Most Sixes (6s)"])
    with boundary_tab1:
        top_fours = bat_df.sort_values("fours", ascending=False).head(10).iloc[::-1]
        fig_4s = px.bar(
            top_fours,
            y="player",
            x="fours",
            orientation="h",
            text="fours",
            color_discrete_sequence=[ACCENT_INDIGO],
            hover_data=["total_runs", "innings"],
        )
        fig_4s.update_traces(textposition="outside")
        style_plotly_fig(fig_4s, title="Top 10 Most Fours", x_title="Fours", height=370, show_legend=False)
        st.plotly_chart(fig_4s, width="stretch")
    with boundary_tab2:
        top_sixes = bat_df.sort_values("sixes", ascending=False).head(10).iloc[::-1]
        fig_6s = px.bar(
            top_sixes,
            y="player",
            x="sixes",
            orientation="h",
            text="sixes",
            color_discrete_sequence=[ACCENT_CORAL],
            hover_data=["total_runs", "innings"],
        )
        fig_6s.update_traces(textposition="outside")
        style_plotly_fig(fig_6s, title="Top 10 Most Sixes", x_title="Sixes", height=370, show_legend=False)
        st.plotly_chart(fig_6s, width="stretch")

# Row 3: Runs vs Strike Rate Impact Scatter
render_section_heading("Volume vs. Scoring Tempo (Runs vs. Strike Rate)")
scatter_df = bat_df[bat_df["balls_faced"] >= min(min_balls, 100)].copy()
if not scatter_df.empty:
    fig_scatter = px.scatter(
        scatter_df,
        x="total_runs",
        y="strike_rate",
        size="sixes",
        color="batting_average",
        hover_name="player",
        hover_data=["innings", "fours", "sixes", "highest_score_display"],
        color_continuous_scale="Turbo",
        labels={
            "total_runs": "Total Runs",
            "strike_rate": "Strike Rate",
            "batting_average": "Average",
        },
    )
    style_plotly_fig(
        fig_scatter,
        title="Batsman Impact Map (Bubble Size = Sixes, Color = Batting Average)",
        height=440,
        x_title="Total Runs",
        y_title="Strike Rate",
    )
    st.plotly_chart(fig_scatter, width="stretch")

render_section_heading("Detailed Batting Statistics Table")
display_cols = [
    "player",
    "innings",
    "not_outs",
    "total_runs",
    "highest_score_display",
    "batting_average",
    "balls_faced",
    "strike_rate",
    "fours",
    "sixes",
    "fifties",
    "hundreds",
]
st.dataframe(bat_df[display_cols], width="stretch", hide_index=True)
render_csv_download(
    bat_df,
    "batting_analytics_filtered.csv",
    "Download Filtered Batting Stats CSV",
    key="dl_batting",
)
