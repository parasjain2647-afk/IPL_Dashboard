"""Prepare Power BI Star-Schema dimension and bridge CSV files for IPL Analytics.

Derives clean, strictly-typed dimension and team-season tables exclusively from
the cleaned datasets and Phase 3 analytics CSVs without modifying existing
Streamlit or raw files.
"""

from pathlib import Path
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "Data"

CLEANED_MATCHES_PATH = DATA_DIR / "cleaned_matches.csv"
CLEANED_DELIVERIES_PATH = DATA_DIR / "cleaned_deliveries.csv"
SEASON_STATS_PATH = DATA_DIR / "season_stats.csv"
COMPARISON_PATH = DATA_DIR / "player_comparison.csv"

DIM_TEAMS_PATH = DATA_DIR / "dim_teams.csv"
DIM_PLAYERS_PATH = DATA_DIR / "dim_players.csv"
DIM_SEASONS_PATH = DATA_DIR / "dim_seasons.csv"
TEAM_SEASON_STATS_PATH = DATA_DIR / "team_season_stats.csv"

TEAM_SHORT_NAMES = {
    "Chennai Super Kings": "CSK",
    "Deccan Chargers": "DC",
    "Delhi Daredevils": "DD",
    "Gujarat Lions": "GL",
    "Kings XI Punjab": "KXIP",
    "Kochi Tuskers Kerala": "KTK",
    "Kolkata Knight Riders": "KKR",
    "Mumbai Indians": "MI",
    "Pune Warriors": "PW",
    "Rajasthan Royals": "RR",
    "Rising Pune Supergiant": "RPS",
    "Royal Challengers Bangalore": "RCB",
    "Sunrisers Hyderabad": "SRH",
}


def build_dim_teams(matches: pd.DataFrame, deliveries: pd.DataFrame) -> pd.DataFrame:
    """Create the canonical 13-franchise TEAMS dimension table."""
    teams = sorted(
        set(matches["team1"].dropna())
        | set(matches["team2"].dropna())
        | set(deliveries["batting_team"].dropna())
        | set(deliveries["bowling_team"].dropna())
    )
    return pd.DataFrame(
        {
            "team_id": range(1, len(teams) + 1),
            "team_name": teams,
            "short_name": [TEAM_SHORT_NAMES.get(t, t[:4].upper()) for t in teams],
        }
    )


def build_dim_players(
    matches: pd.DataFrame, deliveries: pd.DataFrame, comparison: pd.DataFrame
) -> pd.DataFrame:
    """Create the canonical PLAYERS dimension table with primary role tags."""
    all_players = sorted(
        set(deliveries["batsman"].dropna())
        | set(deliveries["non_striker"].dropna())
        | set(deliveries["bowler"].dropna())
        | set(deliveries["player_dismissed"].dropna())
        | set(deliveries["fielder"].dropna())
        | set(matches["player_of_match"].dropna())
    )
    comp_lookup = comparison.set_index("player")

    roles: list[str] = []
    for p in all_players:
        if p in comp_lookup.index:
            b_inn = int(comp_lookup.loc[p, "batting_innings"])
            bw_inn = int(comp_lookup.loc[p, "bowling_innings"])
            if b_inn > 0 and bw_inn > 0:
                roles.append("All-Rounder")
            elif b_inn > 0:
                roles.append("Batter")
            else:
                roles.append("Bowler")
        else:
            roles.append("Fielder / Substitute")

    return pd.DataFrame(
        {
            "player_id": range(1, len(all_players) + 1),
            "player_name": all_players,
            "primary_role": roles,
        }
    )


def build_dim_seasons(
    matches: pd.DataFrame, deliveries: pd.DataFrame, season_stats: pd.DataFrame
) -> pd.DataFrame:
    """Create the SEASONS dimension table with verified champions and cap winners."""
    m = matches.copy()
    m["date_dt"] = pd.to_datetime(m["date"])
    finals = (
        m.sort_values(["season", "date_dt", "id"])
        .groupby("season", as_index=False)
        .tail(1)
        .copy()
    )
    finals["runner_up"] = finals.apply(
        lambda r: r["team2"] if r["winner"] == r["team1"] else r["team1"], axis=1
    )

    top_bat = (
        season_stats[season_stats["is_top_batsman"]]
        .sort_values(["season", "runs"], ascending=[True, False])
        .groupby("season", as_index=False)
        .first()[["season", "player", "runs"]]
        .rename(columns={"player": "top_batsman", "runs": "top_batsman_runs"})
    )
    top_bowl = (
        season_stats[season_stats["is_top_bowler"]]
        .sort_values(["season", "wickets"], ascending=[True, False])
        .groupby("season", as_index=False)
        .first()[["season", "player", "wickets"]]
        .rename(columns={"player": "top_bowler", "wickets": "top_bowler_wickets"})
    )

    deliv_s = deliveries.merge(
        matches[["id", "season"]], left_on="match_id", right_on="id", how="left"
    )
    agg_s = (
        deliv_s.groupby("season", as_index=False)
        .agg(
            total_runs_incl_super_over=("total_runs", "sum"),
            regular_total_runs=(
                "total_runs",
                lambda s: int(s[deliv_s.loc[s.index, "is_super_over"] == 0].sum()),
            ),
            regular_total_wickets=(
                "is_wicket",
                lambda s: int(s[deliv_s.loc[s.index, "is_super_over"] == 0].sum()),
            ),
            regular_bowler_wickets=(
                "is_bowler_wicket",
                lambda s: int(s[deliv_s.loc[s.index, "is_super_over"] == 0].sum()),
            ),
        )
    )
    match_counts = (
        matches.groupby("season", as_index=False)["id"]
        .count()
        .rename(columns={"id": "total_matches"})
    )

    dim_seasons = (
        finals[["season", "winner", "runner_up", "date", "venue"]]
        .rename(
            columns={
                "winner": "season_winner",
                "date": "final_date",
                "venue": "final_venue",
            }
        )
        .merge(match_counts, on="season", how="left")
        .merge(agg_s, on="season", how="left")
        .merge(top_bat, on="season", how="left")
        .merge(top_bowl, on="season", how="left")
        .sort_values("season")
        .reset_index(drop=True)
    )
    ordered = [
        "season",
        "total_matches",
        "season_winner",
        "runner_up",
        "final_date",
        "final_venue",
        "top_batsman",
        "top_batsman_runs",
        "top_bowler",
        "top_bowler_wickets",
        "regular_total_runs",
        "total_runs_incl_super_over",
        "regular_total_wickets",
        "regular_bowler_wickets",
    ]
    return dim_seasons[ordered]


def build_team_season_stats(
    matches: pd.DataFrame, deliveries: pd.DataFrame, dim_seasons: pd.DataFrame
) -> pd.DataFrame:
    """Create a per-season, per-team summary table for Power BI Team Analysis."""
    deliv_s = deliveries.merge(
        matches[["id", "season"]], left_on="match_id", right_on="id", how="left"
    )
    scored = (
        deliv_s.groupby(["season", "batting_team"], as_index=False)["total_runs"]
        .sum()
        .rename(columns={"batting_team": "team", "total_runs": "runs_scored"})
    )
    conceded = (
        deliv_s.groupby(["season", "bowling_team"], as_index=False)["total_runs"]
        .sum()
        .rename(columns={"bowling_team": "team", "total_runs": "runs_conceded"})
    )
    champ_map = dict(zip(dim_seasons["season"], dim_seasons["season_winner"]))

    rows: list[dict[str, object]] = []
    for season, s_df in matches.groupby("season"):
        teams = sorted(set(s_df["team1"].dropna()) | set(s_df["team2"].dropna()))
        for team in teams:
            t_df = s_df[(s_df["team1"] == team) | (s_df["team2"] == team)]
            played = len(t_df)
            wins = int((t_df["winner"] == team).sum())
            no_res = int((t_df["result"] == "no result").sum())
            decided = played - no_res
            losses = decided - wins
            win_pct = round((wins / decided) * 100, 2) if decided > 0 else 0.0
            rows.append(
                {
                    "season": int(season),
                    "team": team,
                    "matches_played": played,
                    "wins": wins,
                    "losses": losses,
                    "no_results": no_res,
                    "win_pct": win_pct,
                    "is_champion": champ_map.get(season) == team,
                }
            )

    team_season = (
        pd.DataFrame(rows)
        .merge(scored, on=["season", "team"], how="left")
        .merge(conceded, on=["season", "team"], how="left")
    )
    team_season["runs_scored"] = team_season["runs_scored"].fillna(0).astype(int)
    team_season["runs_conceded"] = team_season["runs_conceded"].fillna(0).astype(int)
    return team_season.sort_values(["season", "wins", "win_pct"], ascending=[True, False, False]).reset_index(drop=True)


def run_powerbi_prep() -> None:
    """Generate and validate all Power BI star-schema CSV files."""
    matches = pd.read_csv(CLEANED_MATCHES_PATH)
    deliveries = pd.read_csv(CLEANED_DELIVERIES_PATH)
    season_stats = pd.read_csv(SEASON_STATS_PATH)
    comparison = pd.read_csv(COMPARISON_PATH)

    dim_teams = build_dim_teams(matches, deliveries)
    dim_players = build_dim_players(matches, deliveries, comparison)
    dim_seasons = build_dim_seasons(matches, deliveries, season_stats)
    team_season = build_team_season_stats(matches, deliveries, dim_seasons)

    # Validation checks against existing datasets
    assert len(dim_teams) == 13
    assert len(dim_players) == 547
    assert len(dim_seasons) == 10
    assert team_season["wins"].sum() == int(matches["winner"].notna().sum())
    assert team_season["runs_scored"].sum() == int(deliveries["total_runs"].sum())

    dim_teams.to_csv(DIM_TEAMS_PATH, index=False)
    dim_players.to_csv(DIM_PLAYERS_PATH, index=False)
    dim_seasons.to_csv(DIM_SEASONS_PATH, index=False)
    team_season.to_csv(TEAM_SEASON_STATS_PATH, index=False)

    print("=== POWER BI STAR-SCHEMA CSVs GENERATED ===")
    print(f"dim_teams:         {dim_teams.shape} -> {DIM_TEAMS_PATH}")
    print(f"dim_players:       {dim_players.shape} -> {DIM_PLAYERS_PATH}")
    print(f"dim_seasons:       {dim_seasons.shape} -> {DIM_SEASONS_PATH}")
    print(f"team_season_stats: {team_season.shape} -> {TEAM_SEASON_STATS_PATH}")
    print("\n--- dim_seasons preview ---")
    print(dim_seasons[["season", "total_matches", "season_winner", "top_batsman", "top_batsman_runs", "top_bowler", "top_bowler_wickets"]].to_string(index=False))


if __name__ == "__main__":
    run_powerbi_prep()
