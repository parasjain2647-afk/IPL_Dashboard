"""Page 3: Bowling Analytics — Wickets, Economy, Bowling Average & Strike Rate."""

import plotly.express as px
import streamlit as st

from src.dashboard_data import get_filtered_bowling_stats, load_matches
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
    title="Bowling Analytics",
    subtitle="Evaluate wicket takers, economy rates, bowling averages, and strike rates (run-outs, byes, leg-byes, and penalty runs properly excluded).",
    badge="Bowling Performance Engine",
)

try:
    matches_df = load_matches()
except Exception as exc:
    st.error(f"Failed to load match metadata: {exc}")
    st.stop()

all_seasons = sorted(matches_df["season"].unique().tolist())
all_teams = sorted(set(matches_df["team1"].dropna()) | set(matches_df["team2"].dropna()))

with st.sidebar:
    st.subheader("Bowling Filters")
    selected_seasons = st.multiselect(
        "Seasons", options=all_seasons, default=all_seasons, key="bowl_seasons"
    )
    selected_teams = st.multiselect(
        "Bowling Teams", options=all_teams, default=[], key="bowl_teams"
    )
    bowler_search = st.text_input(
        "Search Bowler Name", placeholder="e.g. Malinga, Ashwin, Bravo", key="bowl_search"
    )
    min_overs = st.slider(
        "Min Overs Bowled (for Econ/Avg/SR)", 5, 150, 50, step=5, key="bowl_min_overs"
    )

if not selected_seasons:
    st.warning("Please select at least one season in the sidebar.")
    st.stop()

try:
    bowl_df = get_filtered_bowling_stats(
        tuple(selected_seasons), tuple(selected_teams)
    )
except Exception as exc:
    st.error(f"Error computing bowling statistics: {exc}")
    st.stop()

if bowler_search.strip():
    bowl_df = bowl_df[
        bowl_df["player"].str.contains(bowler_search.strip(), case=False, na=False)
    ]

if bowl_df.empty:
    st.warning("No bowling records match the selected filters.")
    st.stop()

top_wkt = bowl_df.sort_values(["wickets", "economy"], ascending=[False, True]).iloc[0]
qual_overs = bowl_df[bowl_df["overs_bowled"] >= min_overs]
qual_wkts = qual_overs[qual_overs["wickets"] > 0]

best_econ = (
    qual_overs.sort_values(["economy", "wickets"], ascending=[True, False]).iloc[0]
    if not qual_overs.empty
    else None
)
best_avg = (
    qual_wkts.sort_values("bowling_average", ascending=True).iloc[0]
    if not qual_wkts.empty
    else None
)
best_sr = (
    qual_wkts.sort_values("bowling_strike_rate", ascending=True).iloc[0]
    if not qual_wkts.empty
    else None
)

render_kpi_row(
    [
        {
            "label": "Qualifying Bowlers",
            "value": f"{len(bowl_df):,}",
            "sub": f"{int(bowl_df['wickets'].sum()):,} bowler-credited wickets",
            "accent": ACCENT_BLUE,
        },
        {
            "label": "Top Wicket Taker",
            "value": f"{int(top_wkt['wickets']):,}",
            "sub": f"{top_wkt['player']} (BBI {top_wkt['best_bowling_figures']})",
            "accent": ACCENT_CORAL,
        },
        {
            "label": f"Best Economy (≥{min_overs} Ov)",
            "value": format_metric(best_econ["economy"]) if best_econ is not None else "—",
            "sub": best_econ["player"] if best_econ is not None else "No qualifier",
            "accent": ACCENT_TEAL,
        },
        {
            "label": f"Best Avg (≥{min_overs} Ov)",
            "value": format_metric(best_avg["bowling_average"]) if best_avg is not None else "—",
            "sub": best_avg["player"] if best_avg is not None else "No qualifier",
            "accent": ACCENT_AMBER,
        },
        {
            "label": f"Best SR (≥{min_overs} Ov)",
            "value": format_metric(best_sr["bowling_strike_rate"]) if best_sr is not None else "—",
            "sub": best_sr["player"] if best_sr is not None else "No qualifier",
            "accent": ACCENT_INDIGO,
        },
    ]
)

st.markdown("<br>", unsafe_allow_html=True)

col1, col2 = st.columns(2)
with col1:
    top10_wkts = bowl_df.sort_values(["wickets", "economy"], ascending=[False, True]).head(10).iloc[::-1]
    fig_wkts = px.bar(
        top10_wkts,
        y="player",
        x="wickets",
        orientation="h",
        text="wickets",
        color="economy",
        color_continuous_scale="OrRd_r",
        hover_data=["innings", "overs_cricket", "economy", "best_bowling_figures"],
        labels={"wickets": "Wickets", "economy": "Economy"},
    )
    fig_wkts.update_traces(textposition="outside")
    style_plotly_fig(fig_wkts, title="Top 10 Wicket Takers", x_title="Wickets", show_legend=False)
    st.plotly_chart(fig_wkts, width="stretch")

with col2:
    if qual_overs.empty:
        st.info(f"No bowlers meet the minimum {min_overs} overs filter.")
    else:
        top10_econ = (
            qual_overs.sort_values(["economy", "wickets"], ascending=[True, False])
            .head(10)
            .iloc[::-1]
        )
        fig_econ = px.bar(
            top10_econ,
            y="player",
            x="economy",
            orientation="h",
            text="economy",
            color_discrete_sequence=[ACCENT_TEAL],
            hover_data=["overs_cricket", "runs_conceded", "wickets"],
        )
        fig_econ.update_traces(texttemplate="%{text:.2f}", textposition="outside")
        style_plotly_fig(
            fig_econ,
            title=f"Best Economy Rates (Min {min_overs} Overs)",
            x_title="Economy Rate (Runs / Over)",
            show_legend=False,
        )
        st.plotly_chart(fig_econ, width="stretch")

col3, col4 = st.columns(2)
with col3:
    if qual_wkts.empty:
        st.info(f"No bowlers with wickets meet the minimum {min_overs} overs filter.")
    else:
        top10_avg = qual_wkts.sort_values("bowling_average", ascending=True).head(10).iloc[::-1]
        fig_bavg = px.bar(
            top10_avg,
            y="player",
            x="bowling_average",
            orientation="h",
            text="bowling_average",
            color_discrete_sequence=[ACCENT_AMBER],
            hover_data=["wickets", "runs_conceded", "overs_cricket"],
        )
        fig_bavg.update_traces(texttemplate="%{text:.2f}", textposition="outside")
        style_plotly_fig(
            fig_bavg,
            title=f"Best Bowling Averages (Min {min_overs} Overs)",
            x_title="Bowling Average (Runs / Wicket)",
            show_legend=False,
        )
        st.plotly_chart(fig_bavg, width="stretch")

with col4:
    if qual_wkts.empty:
        st.info(f"No bowlers with wickets meet the minimum {min_overs} overs filter.")
    else:
        top10_sr = qual_wkts.sort_values("bowling_strike_rate", ascending=True).head(10).iloc[::-1]
        fig_bsr = px.bar(
            top10_sr,
            y="player",
            x="bowling_strike_rate",
            orientation="h",
            text="bowling_strike_rate",
            color_discrete_sequence=[ACCENT_INDIGO],
            hover_data=["wickets", "legal_balls", "overs_cricket"],
        )
        fig_bsr.update_traces(texttemplate="%{text:.2f}", textposition="outside")
        style_plotly_fig(
            fig_bsr,
            title=f"Best Bowling Strike Rates (Min {min_overs} Overs)",
            x_title="Bowling Strike Rate (Balls / Wicket)",
            show_legend=False,
        )
        st.plotly_chart(fig_bsr, width="stretch")

render_section_heading("Control vs. Wicket-Taking Impact (Economy vs. Wickets)")
scatter_bowl = bowl_df[bowl_df["overs_bowled"] >= min(min_overs, 20)].copy()
if not scatter_bowl.empty:
    fig_bscatter = px.scatter(
        scatter_bowl,
        x="economy",
        y="wickets",
        size="overs_bowled",
        color="bowling_strike_rate",
        hover_name="player",
        hover_data=["overs_cricket", "bowling_average", "best_bowling_figures"],
        color_continuous_scale="Viridis_r",
        labels={
            "economy": "Economy Rate",
            "wickets": "Wickets",
            "bowling_strike_rate": "Bowling SR",
        },
    )
    style_plotly_fig(
        fig_bscatter,
        title="Bowler Effectiveness Map (Top-Left = Economical & High-Wicket)",
        height=440,
        x_title="Economy Rate",
        y_title="Bowler-Credited Wickets",
    )
    st.plotly_chart(fig_bscatter, width="stretch")

render_section_heading("Detailed Bowling Statistics Table")
display_cols = [
    "player",
    "innings",
    "overs_cricket",
    "wickets",
    "runs_conceded",
    "economy",
    "bowling_average",
    "bowling_strike_rate",
    "best_bowling_figures",
    "wides_conceded",
    "noballs_conceded",
]
st.dataframe(bowl_df[display_cols], width="stretch", hide_index=True)
render_csv_download(
    bowl_df,
    "bowling_analytics_filtered.csv",
    "Download Filtered Bowling Stats CSV",
    key="dl_bowling",
)
