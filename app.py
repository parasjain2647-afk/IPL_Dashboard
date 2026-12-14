"""Main entry point for the IPL Analytics Streamlit multi-page dashboard."""

import streamlit as st
from src.ui_theme import inject_custom_css, render_sidebar_brand


st.set_page_config(
    page_title="IPL Analytics – IPL Player Performance Analytics Dashboard",
    page_icon="🏏",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_custom_css()
render_sidebar_brand()

pages = [
    st.Page("pages/01_Overview.py", title="Overview", icon="🏏", default=True),
    st.Page("pages/02_Batting_Analytics.py", title="Batting Analytics", icon="🔥"),
    st.Page("pages/03_Bowling_Analytics.py", title="Bowling Analytics", icon="🎯"),
    st.Page("pages/04_Player_Comparison.py", title="Player Comparison", icon="⚔️"),
    st.Page("pages/05_Season_Analysis.py", title="Season Analysis", icon="📅"),
    st.Page("pages/06_Team_Analysis.py", title="Team Analysis", icon="🛡️"),
    st.Page("pages/07_Venue_Analysis.py", title="Venue Analysis", icon="🏟️"),
]

with st.sidebar:
    st.caption("Navigate between analytical modules above and apply page filters below.")

pg = st.navigation(pages)
pg.run()
