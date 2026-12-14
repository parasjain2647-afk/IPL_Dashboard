"""Cached data loading and cricket-consistent aggregation helpers for Streamlit."""

from pathlib import Path
import pandas as pd
import streamlit as st

from src.analytics import (
    BATTING_STATS_PATH,
    BOWLING_STATS_PATH,
    CLEANED_DELIVERIES_PATH,
    CLEANED_MATCHES_PATH,
    PLAYER_COMPARISON_PATH,
    PLAYER_RANKINGS_PATH,
    SEASON_STATS_PATH,
    compute_batting_stats,
    compute_bowling_stats,
)


def _ensure_exists(path: Path) -> None:
    """Raise a clear error if a required cleaned/analytics CSV is missing."""
    if not path.exists():
        raise FileNotFoundError(
            f"Required dataset file not found: {path}. "
            "Please run src/data_cleaning.py and src/analytics.py first."
        )


@st.cache_data(show_spinner=False)
def load_matches() -> pd.DataFrame:
    """Load cleaned IPL matches dataset."""
    _ensure_exists(CLEANED_MATCHES_PATH)
    df = pd.read_csv(CLEANED_MATCHES_PATH)
    df["date_dt"] = pd.to_datetime(df["date"], errors="coerce")
    return df


@st.cache_data(show_spinner=False)
def load_deliveries() -> pd.DataFrame:
    """Load cleaned IPL ball-by-ball deliveries dataset."""
    _ensure_exists(CLEANED_DELIVERIES_PATH)
    return pd.read_csv(CLEANED_DELIVERIES_PATH)


@st.cache_data(show_spinner=False)
def load_precomputed_tables() -> dict[str, pd.DataFrame]:
    """Load precomputed Phase 3 analytics CSV tables."""
    paths = {
        "batting": BATTING_STATS_PATH,
        "bowling": BOWLING_STATS_PATH,
        "season": SEASON_STATS_PATH,
        "rankings": PLAYER_RANKINGS_PATH,
        "comparison": PLAYER_COMPARISON_PATH,
    }
    tables: dict[str, pd.DataFrame] = {}
    for key, path in paths.items():
        _ensure_exists(path)
        tables[key] = pd.read_csv(path)
    return tables


@st.cache_data(show_spinner=False)
def get_deliveries_with_season() -> pd.DataFrame:
    """Join deliveries with season from matches for fast filtered queries."""
    matches = load_matches()[["id", "season", "city", "venue"]]
    deliveries = load_deliveries()
    return deliveries.merge(matches, left_on="match_id", right_on="id", how="left")


@st.cache_data(show_spinner=False)
def get_filtered_batting_stats(
    seasons: tuple[int, ...], teams: tuple[str, ...]
) -> pd.DataFrame:
    """Return batting stats filtered by season(s) and/or batting team(s)."""
    tables = load_precomputed_tables()
    all_seasons = tuple(sorted(load_matches()["season"].unique().tolist()))
    if (not seasons or set(seasons) == set(all_seasons)) and not teams:
        return tables["batting"].copy()

    df = get_deliveries_with_season()
    if seasons:
        df = df[df["season"].isin(seasons)]
    if teams:
        df = df[df["batting_team"].isin(teams)]
    if df.empty or df[df["is_super_over"] == 0].empty:
        return tables["batting"].iloc[0:0].copy()
    return compute_batting_stats(df)


@st.cache_data(show_spinner=False)
def get_filtered_bowling_stats(
    seasons: tuple[int, ...], teams: tuple[str, ...]
) -> pd.DataFrame:
    """Return bowling stats filtered by season(s) and/or bowling team(s)."""
    tables = load_precomputed_tables()
    all_seasons = tuple(sorted(load_matches()["season"].unique().tolist()))
    if (not seasons or set(seasons) == set(all_seasons)) and not teams:
        return tables["bowling"].copy()

    df = get_deliveries_with_season()
    if seasons:
        df = df[df["season"].isin(seasons)]
    if teams:
        df = df[df["bowling_team"].isin(teams)]
    if df.empty or df[df["is_super_over"] == 0].empty:
        return tables["bowling"].iloc[0:0].copy()
    return compute_bowling_stats(df)


@st.cache_data(show_spinner=False)
def get_season_winners() -> pd.DataFrame:
    """Determine each season's champion from the chronological final match."""
    matches = load_matches()
    finals = (
        matches.sort_values(["season", "date_dt", "id"])
        .groupby("season", as_index=False)
        .tail(1)
        .copy()
    )
    finals["runner_up"] = finals.apply(
        lambda r: r["team2"] if r["winner"] == r["team1"] else r["team1"],
        axis=1,
    )
    return finals[
        ["season", "date", "team1", "team2", "winner", "runner_up", "venue", "win_by_runs", "win_by_wickets"]
    ].sort_values("season").reset_index(drop=True)


def compute_team_summary(matches_df: pd.DataFrame) -> pd.DataFrame:
    """Compute matches played, wins, losses, no-results, and win% for teams."""
    if matches_df.empty:
        return pd.DataFrame(
            columns=["team", "matches_played", "wins", "no_results", "losses", "win_pct"]
        )

    teams = sorted(
        set(matches_df["team1"].dropna()) | set(matches_df["team2"].dropna())
    )
    rows: list[dict[str, object]] = []
    for team in teams:
        played_mask = (matches_df["team1"] == team) | (matches_df["team2"] == team)
        played_df = matches_df[played_mask]
        matches_played = len(played_df)
        wins = int((played_df["winner"] == team).sum())
        no_results = int((played_df["result"] == "no result").sum())
        decided = matches_played - no_results
        losses = decided - wins
        win_pct = round((wins / decided) * 100, 2) if decided > 0 else 0.0
        rows.append(
            {
                "team": team,
                "matches_played": matches_played,
                "wins": wins,
                "losses": losses,
                "no_results": no_results,
                "win_pct": win_pct,
            }
        )
    return (
        pd.DataFrame(rows)
        .sort_values(["wins", "win_pct"], ascending=[False, False])
        .reset_index(drop=True)
    )


@st.cache_data(show_spinner=False)
def get_venue_innings_data(seasons: tuple[int, ...]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Compute per-innings venue runs and aggregated venue statistics."""
    matches = load_matches()
    deliv = load_deliveries()

    if seasons:
        matches = matches[matches["season"].isin(seasons)]

    reg = deliv[(deliv["is_super_over"] == 0) & (deliv["match_id"].isin(matches["id"]))]
    innings_runs = (
        reg.groupby(["match_id", "inning"], as_index=False)["total_runs"]
        .sum()
        .merge(matches[["id", "season", "city", "venue"]], left_on="match_id", right_on="id", how="inner")
    )

    first_inn = (
        innings_runs[innings_runs["inning"] == 1]
        .groupby("venue", as_index=False)["total_runs"]
        .mean()
        .rename(columns={"total_runs": "avg_first_innings_score"})
    )
    second_inn = (
        innings_runs[innings_runs["inning"] == 2]
        .groupby("venue", as_index=False)["total_runs"]
        .mean()
        .rename(columns={"total_runs": "avg_second_innings_score"})
    )
    max_inn = (
        innings_runs.groupby("venue", as_index=False)["total_runs"]
        .max()
        .rename(columns={"total_runs": "highest_innings_score"})
    )

    venue_summary = (
        matches.groupby("venue", as_index=False)
        .agg(
            city=("city", "first"),
            matches_hosted=("id", "count"),
            bat_first_wins=("win_by_runs", lambda s: int((s > 0).sum())),
            chase_wins=("win_by_wickets", lambda s: int((s > 0).sum())),
        )
        .merge(first_inn, on="venue", how="left")
        .merge(second_inn, on="venue", how="left")
        .merge(max_inn, on="venue", how="left")
        .sort_values("matches_hosted", ascending=False)
        .reset_index(drop=True)
    )
    for col in ("avg_first_innings_score", "avg_second_innings_score"):
        venue_summary[col] = venue_summary[col].round(2)

    return venue_summary, innings_runs
