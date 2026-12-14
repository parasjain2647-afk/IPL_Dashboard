"""Page 7: Venue Analysis — Stadium Frequency, 1st Innings Averages & Run Distributions."""

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.dashboard_data import get_venue_innings_data, load_matches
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
    title="Venue Analysis",
    subtitle="Explore stadium usage frequency, average first-innings par scores, chase vs. defend splits, and run distributions across IPL venues.",
    badge="Ground & Pitch Intelligence",
)

try:
    matches_df = load_matches()
except Exception as exc:
    st.error(f"Failed to load match dataset: {exc}")
    st.stop()

all_seasons = sorted(matches_df["season"].unique().tolist())
all_cities = sorted(matches_df["city"].dropna().unique().tolist())

with st.sidebar:
    st.subheader("Venue Filters")
    selected_seasons = st.multiselect(
        "Seasons", options=all_seasons, default=all_seasons, key="venue_seasons"
    )
    selected_cities = st.multiselect(
        "Cities (Optional)", options=all_cities, default=[], key="venue_cities"
    )
    min_venue_matches = st.slider(
        "Min Matches Hosted (for Scoring Charts)", 1, 30, 5, key="venue_min_matches"
    )
    venue_search = st.text_input(
        "Search Venue Name", placeholder="e.g. Wankhede, Eden, Chinnaswamy", key="venue_search"
    )

if not selected_seasons:
    st.warning("Please select at least one season in the sidebar.")
    st.stop()

venue_summary, innings_runs = get_venue_innings_data(tuple(selected_seasons))

if selected_cities:
    venue_summary = venue_summary[venue_summary["city"].isin(selected_cities)]
    innings_runs = innings_runs[innings_runs["city"].isin(selected_cities)]

if venue_search.strip():
    q = venue_search.strip()
    venue_summary = venue_summary[
        venue_summary["venue"].str.contains(q, case=False, na=False)
    ]
    innings_runs = innings_runs[
        innings_runs["venue"].str.contains(q, case=False, na=False)
    ]

if venue_summary.empty:
    st.warning("No venues match the current filters.")
    st.stop()

busiest_venue = venue_summary.iloc[0]
qual_venues = venue_summary[venue_summary["matches_hosted"] >= min_venue_matches]
highest_avg_venue = (
    qual_venues.sort_values("avg_first_innings_score", ascending=False).iloc[0]
    if not qual_venues.empty
    else busiest_venue
)
max_score_venue = venue_summary.sort_values("highest_innings_score", ascending=False).iloc[0]

render_kpi_row(
    [
        {
            "label": "Total Venues",
            "value": f"{len(venue_summary)}",
            "sub": f"{venue_summary['city'].nunique()} cities",
            "accent": ACCENT_BLUE,
        },
        {
            "label": "Most Used Venue",
            "value": f"{int(busiest_venue['matches_hosted'])} matches",
            "sub": busiest_venue["venue"],
            "accent": ACCENT_TEAL,
        },
        {
            "label": f"Highest Avg 1st Inn (≥{min_venue_matches}M)",
            "value": f"{highest_avg_venue['avg_first_innings_score']:.1f}",
            "sub": highest_avg_venue["venue"],
            "accent": ACCENT_AMBER,
        },
        {
            "label": "Highest Team Total",
            "value": f"{int(max_score_venue['highest_innings_score'])}",
            "sub": max_score_venue["venue"],
            "accent": ACCENT_CORAL,
        },
    ]
)

st.markdown("<br>", unsafe_allow_html=True)

col1, col2 = st.columns(2)
with col1:
    top_freq = venue_summary.head(12).iloc[::-1]
    fig_freq = px.bar(
        top_freq,
        y="venue",
        x="matches_hosted",
        orientation="h",
        text="matches_hosted",
        color="avg_first_innings_score",
        color_continuous_scale="Blues",
        hover_data=["city", "bat_first_wins", "chase_wins", "avg_first_innings_score"],
        labels={"matches_hosted": "Matches", "venue": "", "avg_first_innings_score": "Avg 1st Inn"},
    )
    fig_freq.update_traces(textposition="outside")
    style_plotly_fig(
        fig_freq,
        title="Most Frequently Used IPL Venues",
        height=450,
        x_title="Matches Hosted",
        show_legend=False,
    )
    st.plotly_chart(fig_freq, width="stretch")

with col2:
    if qual_venues.empty:
        st.info(f"No venues have hosted at least {min_venue_matches} matches under these filters.")
    else:
        top_1st = (
            qual_venues.sort_values("avg_first_innings_score", ascending=False)
            .head(12)
            .iloc[::-1]
        )
        fig_1st = go.Figure()
        fig_1st.add_trace(
            go.Bar(
                name="Avg 1st Innings",
                y=top_1st["venue"],
                x=top_1st["avg_first_innings_score"],
                orientation="h",
                marker_color=ACCENT_TEAL,
                text=top_1st["avg_first_innings_score"].apply(lambda v: f"{v:.1f}"),
                textposition="outside",
            )
        )
        fig_1st.add_trace(
            go.Bar(
                name="Avg 2nd Innings",
                y=top_1st["venue"],
                x=top_1st["avg_second_innings_score"],
                orientation="h",
                marker_color="#64748b",
            )
        )
        fig_1st.update_layout(barmode="group")
        style_plotly_fig(
            fig_1st,
            title=f"Average 1st vs. 2nd Innings Scores (Min {min_venue_matches} Matches)",
            height=450,
            x_title="Average Runs",
        )
        st.plotly_chart(fig_1st, width="stretch")

render_section_heading("Venue-Wise Innings Run Distribution")
top_dist_venues = venue_summary.head(10)["venue"].tolist()
dist_df = innings_runs[
    innings_runs["venue"].isin(top_dist_venues) & innings_runs["inning"].isin([1, 2])
].copy()

if not dist_df.empty:
    dist_df["inning_label"] = dist_df["inning"].map({1: "1st Innings", 2: "2nd Innings"})
    fig_box = px.box(
        dist_df,
        x="venue",
        y="total_runs",
        color="inning_label",
        color_discrete_map={"1st Innings": ACCENT_BLUE, "2nd Innings": ACCENT_AMBER},
        labels={"venue": "Venue", "total_runs": "Innings Total Runs", "inning_label": "Innings"},
    )
    fig_box.update_xaxes(tickangle=-28)
    style_plotly_fig(
        fig_box,
        title="Run Distribution Across Top 10 Venues (1st vs. 2nd Innings)",
        height=470,
        y_title="Innings Runs",
    )
    st.plotly_chart(fig_box, width="stretch")

render_section_heading("Venue Summary Table")
st.dataframe(venue_summary, width="stretch", hide_index=True)
render_csv_download(
    venue_summary,
    "venue_analysis_summary.csv",
    "Download Venue Analysis CSV",
    key="dl_venue_summary",
)
