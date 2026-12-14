"""Player performance analytics engine for IPL Analytics.

Computes cricket-accurate batting, bowling, ranking, season-wise, and
player-comparison datasets from Data/cleaned_matches.csv and
Data/cleaned_deliveries.csv, and validates calculations against raw
ball-by-ball records in Data/deliveries.csv and Data/matches.csv.
"""

from pathlib import Path
import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "Data"

CLEANED_MATCHES_PATH = DATA_DIR / "cleaned_matches.csv"
CLEANED_DELIVERIES_PATH = DATA_DIR / "cleaned_deliveries.csv"
RAW_MATCHES_PATH = DATA_DIR / "matches.csv"
RAW_DELIVERIES_PATH = DATA_DIR / "deliveries.csv"

BATTING_STATS_PATH = DATA_DIR / "batting_stats.csv"
BOWLING_STATS_PATH = DATA_DIR / "bowling_stats.csv"
SEASON_STATS_PATH = DATA_DIR / "season_stats.csv"
PLAYER_RANKINGS_PATH = DATA_DIR / "player_rankings.csv"
PLAYER_COMPARISON_PATH = DATA_DIR / "player_comparison.csv"

MIN_INNINGS_FOR_AVG = 20
MIN_BALLS_FOR_SR = 300
MIN_OVERS_FOR_ECON = 50.0


def load_cleaned_data(
    matches_path: Path = CLEANED_MATCHES_PATH,
    deliveries_path: Path = CLEANED_DELIVERIES_PATH,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load the cleaned IPL matches and deliveries datasets."""
    matches = pd.read_csv(matches_path)
    deliveries = pd.read_csv(deliveries_path)
    return matches, deliveries


def _regular_deliveries(deliveries: pd.DataFrame) -> pd.DataFrame:
    """Return regular-innings deliveries (excluding Super Overs)."""
    return deliveries[deliveries["is_super_over"] == 0].copy()


def _safe_divide(
    numerator: pd.Series, denominator: pd.Series, scale: float = 1.0, decimals: int = 2
) -> pd.Series:
    """Safely divide two numeric series, returning NaN when denominator is 0."""
    num = numerator.astype(float)
    den = denominator.astype(float)
    result = np.where(den > 0, (num / den) * scale, np.nan)
    return pd.Series(result, index=numerator.index).round(decimals)


def _compute_batting_group(df: pd.DataFrame, group_prefix: list[str]) -> pd.DataFrame:
    """Compute batting KPIs grouped by optional prefix keys (e.g. season) + player."""
    # Every batter who walked to the crease appeared as either striker or non-striker.
    striker_app = df[group_prefix + ["match_id", "inning", "batsman"]].rename(
        columns={"batsman": "player"}
    )
    non_striker_app = df[group_prefix + ["match_id", "inning", "non_striker"]].rename(
        columns={"non_striker": "player"}
    )
    appearances = pd.concat([striker_app, non_striker_app], ignore_index=True).drop_duplicates()

    key_cols = group_prefix + ["player"]
    innings_df = (
        appearances.groupby(key_cols, as_index=False)
        .agg(
            matches_batted=("match_id", "nunique"),
            innings=("inning", "count"),
        )
    )

    # Actual dismissals exclude 'retired hurt' per official cricket Laws.
    dismissal_rows = df[
        df["player_dismissed"].notna() & (df["dismissal_kind"] != "retired hurt")
    ].copy()
    dismissal_rows["player"] = dismissal_rows["player_dismissed"]
    dismissals_df = (
        dismissal_rows.groupby(key_cols, as_index=False)
        .size()
        .rename(columns={"size": "dismissals"})
    )

    # Batting runs, boundaries, and balls faced (exclude wides; include no-balls faced).
    work = df.copy()
    work["player"] = work["batsman"]
    work["ball_faced"] = (work["wide_runs"] == 0).astype(int)
    work["is_four"] = (work["batsman_runs"] == 4).astype(int)
    work["is_six"] = (work["batsman_runs"] == 6).astype(int)

    runs_df = (
        work.groupby(key_cols, as_index=False)
        .agg(
            total_runs=("batsman_runs", "sum"),
            balls_faced=("ball_faced", "sum"),
            fours=("is_four", "sum"),
            sixes=("is_six", "sum"),
        )
    )

    # Per-inning scores for highest individual score, fifties, and hundreds.
    inning_runs = (
        work.groupby(key_cols + ["match_id", "inning"], as_index=False)["batsman_runs"]
        .sum()
        .rename(columns={"batsman_runs": "inning_runs"})
    )
    inning_dismissed = (
        dismissal_rows.groupby(key_cols + ["match_id", "inning"], as_index=False)
        .size()
        .rename(columns={"size": "was_out"})
    )
    inning_scores = appearances.merge(
        inning_runs, on=key_cols + ["match_id", "inning"], how="left"
    ).merge(inning_dismissed, on=key_cols + ["match_id", "inning"], how="left")
    inning_scores["inning_runs"] = inning_scores["inning_runs"].fillna(0).astype(int)
    inning_scores["not_out_in_inning"] = inning_scores["was_out"].fillna(0).eq(0)

    # Sort so highest score comes first, preferring not-out on ties for display '*'.
    inning_scores_sorted = inning_scores.sort_values(
        key_cols + ["inning_runs", "not_out_in_inning"],
        ascending=[True] * len(key_cols) + [False, False],
    )
    best_scores = (
        inning_scores_sorted.groupby(key_cols, as_index=False)
        .first()[key_cols + ["inning_runs", "not_out_in_inning"]]
        .rename(
            columns={
                "inning_runs": "highest_score",
                "not_out_in_inning": "highest_score_not_out",
            }
        )
    )
    milestones = (
        inning_scores.assign(
            fifty=(inning_scores["inning_runs"] >= 50) & (inning_scores["inning_runs"] < 100),
            hundred=inning_scores["inning_runs"] >= 100,
        )
        .groupby(key_cols, as_index=False)
        .agg(fifties=("fifty", "sum"), hundreds=("hundred", "sum"))
    )

    batting = (
        innings_df.merge(dismissals_df, on=key_cols, how="left")
        .merge(runs_df, on=key_cols, how="left")
        .merge(best_scores, on=key_cols, how="left")
        .merge(milestones, on=key_cols, how="left")
    )

    for col in ("dismissals", "total_runs", "balls_faced", "fours", "sixes", "highest_score", "fifties", "hundreds"):
        batting[col] = batting[col].fillna(0).astype(int)
    batting["highest_score_not_out"] = batting["highest_score_not_out"].fillna(True).astype(bool)
    batting["not_outs"] = (batting["innings"] - batting["dismissals"]).astype(int)
    batting["batting_average"] = _safe_divide(batting["total_runs"], batting["dismissals"])
    batting["strike_rate"] = _safe_divide(batting["total_runs"], batting["balls_faced"], scale=100.0)
    batting["highest_score_display"] = np.where(
        batting["highest_score_not_out"],
        batting["highest_score"].astype(str) + "*",
        batting["highest_score"].astype(str),
    )
    return batting


def compute_batting_stats(deliveries: pd.DataFrame) -> pd.DataFrame:
    """Compute career batting statistics for all players (regular innings)."""
    reg = _regular_deliveries(deliveries)
    batting = _compute_batting_group(reg, group_prefix=[])
    ordered_cols = [
        "player",
        "matches_batted",
        "innings",
        "dismissals",
        "not_outs",
        "total_runs",
        "batting_average",
        "balls_faced",
        "strike_rate",
        "fours",
        "sixes",
        "fifties",
        "hundreds",
        "highest_score",
        "highest_score_not_out",
        "highest_score_display",
    ]
    return (
        batting[ordered_cols]
        .sort_values(["total_runs", "batting_average"], ascending=[False, False])
        .reset_index(drop=True)
    )


def _compute_bowling_group(df: pd.DataFrame, group_prefix: list[str]) -> pd.DataFrame:
    """Compute bowling KPIs grouped by optional prefix keys (e.g. season) + player."""
    work = df.copy()
    work["player"] = work["bowler"]
    # Bowler runs conceded exclude byes, leg-byes, and team penalty runs.
    work["bowler_runs_conceded"] = (
        work["batsman_runs"] + work["wide_runs"] + work["noball_runs"]
    )
    work["legal_ball"] = work["is_legal_delivery"].astype(int)
    work["bowler_wicket"] = work["is_bowler_wicket"].astype(int)
    work["is_wide"] = (work["wide_runs"] > 0).astype(int)
    work["is_noball"] = (work["noball_runs"] > 0).astype(int)

    key_cols = group_prefix + ["player"]
    bowling = (
        work.groupby(key_cols, as_index=False)
        .agg(
            matches_bowled=("match_id", "nunique"),
            innings=("inning", lambda s: work.loc[s.index, ["match_id", "inning"]].drop_duplicates().shape[0]),
            wickets=("bowler_wicket", "sum"),
            runs_conceded=("bowler_runs_conceded", "sum"),
            legal_balls=("legal_ball", "sum"),
            wides_conceded=("is_wide", "sum"),
            noballs_conceded=("is_noball", "sum"),
        )
    )

    # Best bowling figures in an innings: most wickets, then fewest runs conceded.
    inning_bowling = (
        work.groupby(key_cols + ["match_id", "inning"], as_index=False)
        .agg(
            inning_wickets=("bowler_wicket", "sum"),
            inning_runs=("bowler_runs_conceded", "sum"),
        )
        .sort_values(
            key_cols + ["inning_wickets", "inning_runs"],
            ascending=[True] * len(key_cols) + [False, True],
        )
    )
    best_bowling = (
        inning_bowling.groupby(key_cols, as_index=False)
        .first()[key_cols + ["inning_wickets", "inning_runs"]]
        .rename(
            columns={
                "inning_wickets": "best_bowling_wickets",
                "inning_runs": "best_bowling_runs",
            }
        )
    )

    bowling = bowling.merge(best_bowling, on=key_cols, how="left")
    bowling["overs_bowled"] = (bowling["legal_balls"] / 6.0).round(2)
    bowling["overs_cricket"] = (
        (bowling["legal_balls"] // 6).astype(str)
        + "."
        + (bowling["legal_balls"] % 6).astype(str)
    )
    bowling["economy"] = _safe_divide(bowling["runs_conceded"], bowling["legal_balls"] / 6.0)
    bowling["bowling_average"] = _safe_divide(bowling["runs_conceded"], bowling["wickets"])
    bowling["bowling_strike_rate"] = _safe_divide(bowling["legal_balls"], bowling["wickets"])
    bowling["best_bowling_figures"] = (
        bowling["best_bowling_wickets"].astype(int).astype(str)
        + "/"
        + bowling["best_bowling_runs"].astype(int).astype(str)
    )
    return bowling


def compute_bowling_stats(deliveries: pd.DataFrame) -> pd.DataFrame:
    """Compute career bowling statistics for all bowlers (regular innings)."""
    reg = _regular_deliveries(deliveries)
    bowling = _compute_bowling_group(reg, group_prefix=[])
    ordered_cols = [
        "player",
        "matches_bowled",
        "innings",
        "wickets",
        "runs_conceded",
        "legal_balls",
        "overs_bowled",
        "overs_cricket",
        "economy",
        "bowling_average",
        "bowling_strike_rate",
        "best_bowling_wickets",
        "best_bowling_runs",
        "best_bowling_figures",
        "wides_conceded",
        "noballs_conceded",
    ]
    return (
        bowling[ordered_cols]
        .sort_values(["wickets", "economy"], ascending=[False, True])
        .reset_index(drop=True)
    )


def compute_player_rankings(
    batting_stats: pd.DataFrame, bowling_stats: pd.DataFrame
) -> pd.DataFrame:
    """Build Top 10 player rankings across 5 categories using DENSE_RANK."""
    combined = batting_stats.merge(
        bowling_stats,
        on="player",
        how="outer",
        suffixes=("_bat", "_bowl"),
    )

    specs = [
        {
            "category": "Top 10 Run Scorers",
            "source": combined[combined["total_runs"].notna()],
            "metric_col": "total_runs",
            "metric_name": "Runs",
            "ascending": False,
            "filter_desc": "All batsmen (regular innings)",
        },
        {
            "category": "Top 10 Wicket Takers",
            "source": combined[combined["wickets"].notna()],
            "metric_col": "wickets",
            "metric_name": "Wickets",
            "ascending": False,
            "filter_desc": "All bowlers (bowler-credited wickets, regular innings)",
        },
        {
            "category": "Top 10 Batting Averages",
            "source": combined[
                (combined["innings_bat"] >= MIN_INNINGS_FOR_AVG)
                & combined["batting_average"].notna()
            ],
            "metric_col": "batting_average",
            "metric_name": "Batting Average",
            "ascending": False,
            "filter_desc": f"Minimum {MIN_INNINGS_FOR_AVG} innings & >= 1 dismissal",
        },
        {
            "category": "Top 10 Strike Rates",
            "source": combined[
                (combined["balls_faced"] >= MIN_BALLS_FOR_SR)
                & combined["strike_rate"].notna()
            ],
            "metric_col": "strike_rate",
            "metric_name": "Strike Rate",
            "ascending": False,
            "filter_desc": f"Minimum {MIN_BALLS_FOR_SR} balls faced",
        },
        {
            "category": "Top 10 Economical Bowlers",
            "source": combined[
                (combined["overs_bowled"] >= MIN_OVERS_FOR_ECON)
                & combined["economy"].notna()
            ],
            "metric_col": "economy",
            "metric_name": "Economy Rate",
            "ascending": True,
            "filter_desc": f"Minimum {int(MIN_OVERS_FOR_ECON)} overs ({int(MIN_OVERS_FOR_ECON * 6)} legal balls)",
        },
    ]

    frames: list[pd.DataFrame] = []
    for spec in specs:
        df = spec["source"].copy()
        df["dense_rank"] = (
            df[spec["metric_col"]]
            .rank(method="dense", ascending=spec["ascending"])
            .astype(int)
        )
        top_df = (
            df[df["dense_rank"] <= 10]
            .sort_values(["dense_rank", "player"])
            .head(10)
            .copy()
        )
        top_df["category"] = spec["category"]
        top_df["metric_name"] = spec["metric_name"]
        top_df["metric_value"] = top_df[spec["metric_col"]]
        top_df["qualification_filter"] = spec["filter_desc"]
        frames.append(
            top_df[
                [
                    "category",
                    "dense_rank",
                    "player",
                    "metric_name",
                    "metric_value",
                    "qualification_filter",
                    "innings_bat",
                    "total_runs",
                    "balls_faced",
                    "batting_average",
                    "strike_rate",
                    "wickets",
                    "overs_bowled",
                    "economy",
                ]
            ].rename(columns={"innings_bat": "batting_innings", "total_runs": "runs"})
        )

    return pd.concat(frames, ignore_index=True)


def compute_season_stats(
    matches: pd.DataFrame, deliveries: pd.DataFrame
) -> pd.DataFrame:
    """Compute player-by-season batting/bowling stats and season-level totals."""
    deliv_with_season = deliveries.merge(
        matches[["id", "season"]], left_on="match_id", right_on="id", how="left"
    )
    reg = deliv_with_season[deliv_with_season["is_super_over"] == 0].copy()

    bat_season = _compute_batting_group(reg, group_prefix=["season"]).rename(
        columns={
            "innings": "batting_innings",
            "total_runs": "runs",
        }
    )
    bowl_season = _compute_bowling_group(reg, group_prefix=["season"]).rename(
        columns={"innings": "bowling_innings"}
    )

    season_players = bat_season.merge(
        bowl_season,
        on=["season", "player"],
        how="outer",
    )

    for int_col in (
        "batting_innings",
        "dismissals",
        "not_outs",
        "runs",
        "balls_faced",
        "fours",
        "sixes",
        "highest_score",
        "bowling_innings",
        "wickets",
        "runs_conceded",
        "legal_balls",
    ):
        season_players[int_col] = season_players[int_col].fillna(0).astype(int)
    season_players["overs_bowled"] = season_players["overs_bowled"].fillna(0.0)

    # Season-level totals (both regular innings and all deliveries including super overs).
    season_totals_reg = (
        reg.groupby("season", as_index=False)
        .agg(
            season_matches=("match_id", "nunique"),
            season_total_runs=("total_runs", "sum"),
            season_total_wickets=("is_wicket", "sum"),
            season_bowler_wickets=("is_bowler_wicket", "sum"),
        )
    )
    season_totals_all = (
        deliv_with_season.groupby("season", as_index=False)["total_runs"]
        .sum()
        .rename(columns={"total_runs": "season_total_runs_incl_super_over"})
    )
    season_players = season_players.merge(season_totals_reg, on="season", how="left").merge(
        season_totals_all, on="season", how="left"
    )

    # DENSE_RANK per season for Orange Cap / Purple Cap identification.
    season_players["season_batting_rank"] = np.where(
        season_players["batting_innings"] > 0,
        season_players.groupby("season")["runs"]
        .rank(method="dense", ascending=False),
        np.nan,
    )
    season_players["season_bowling_rank"] = np.where(
        season_players["bowling_innings"] > 0,
        season_players.groupby("season")["wickets"]
        .rank(method="dense", ascending=False),
        np.nan,
    )
    season_players["is_top_batsman"] = season_players["season_batting_rank"] == 1
    season_players["is_top_bowler"] = season_players["season_bowling_rank"] == 1

    ordered_cols = [
        "season",
        "player",
        "batting_innings",
        "runs",
        "dismissals",
        "not_outs",
        "batting_average",
        "balls_faced",
        "strike_rate",
        "fours",
        "sixes",
        "highest_score",
        "bowling_innings",
        "wickets",
        "runs_conceded",
        "legal_balls",
        "overs_bowled",
        "economy",
        "bowling_average",
        "bowling_strike_rate",
        "season_batting_rank",
        "season_bowling_rank",
        "is_top_batsman",
        "is_top_bowler",
        "season_matches",
        "season_total_runs",
        "season_total_runs_incl_super_over",
        "season_total_wickets",
        "season_bowler_wickets",
    ]
    return (
        season_players[ordered_cols]
        .sort_values(["season", "runs", "wickets"], ascending=[True, False, False])
        .reset_index(drop=True)
    )


def compute_player_comparison(
    batting_stats: pd.DataFrame, bowling_stats: pd.DataFrame
) -> pd.DataFrame:
    """Create a unified player comparison table combining batting and bowling KPIs."""
    comp = batting_stats.merge(
        bowling_stats,
        on="player",
        how="outer",
        suffixes=("_bat", "_bowl"),
    )

    for col in (
        "matches_batted",
        "innings_bat",
        "dismissals",
        "not_outs",
        "total_runs",
        "balls_faced",
        "fours",
        "sixes",
        "highest_score",
        "matches_bowled",
        "innings_bowl",
        "wickets",
        "runs_conceded",
        "legal_balls",
    ):
        comp[col] = comp[col].fillna(0).astype(int)
    comp["overs_bowled"] = comp["overs_bowled"].fillna(0.0)

    comp = comp.rename(
        columns={
            "total_runs": "runs",
            "innings_bat": "batting_innings",
            "innings_bowl": "bowling_innings",
        }
    )

    ordered_cols = [
        "player",
        "runs",
        "batting_average",
        "strike_rate",
        "fours",
        "sixes",
        "wickets",
        "economy",
        "batting_innings",
        "dismissals",
        "not_outs",
        "balls_faced",
        "highest_score",
        "highest_score_display",
        "bowling_innings",
        "overs_bowled",
        "runs_conceded",
        "bowling_average",
        "bowling_strike_rate",
        "best_bowling_figures",
    ]
    return (
        comp[ordered_cols]
        .sort_values(["runs", "wickets"], ascending=[False, False])
        .reset_index(drop=True)
    )


def validate_against_raw(
    batting_stats: pd.DataFrame,
    bowling_stats: pd.DataFrame,
    season_stats: pd.DataFrame,
    raw_matches_path: Path = RAW_MATCHES_PATH,
    raw_deliveries_path: Path = RAW_DELIVERIES_PATH,
) -> pd.DataFrame:
    """Independently recompute and verify KPIs from raw CSVs for sample players."""
    raw_matches = pd.read_csv(raw_matches_path)
    raw_deliveries = pd.read_csv(raw_deliveries_path)
    raw_reg = raw_deliveries[raw_deliveries["is_super_over"] == 0].copy()

    # Global invariants across all players.
    assert (batting_stats["not_outs"] >= 0).all(), "Negative not-out innings found."
    assert (
        batting_stats["innings"] == batting_stats["dismissals"] + batting_stats["not_outs"]
    ).all(), "Innings != dismissals + not_outs."
    assert not np.isinf(batting_stats[["batting_average", "strike_rate"]].fillna(0)).any().any()
    assert not np.isinf(
        bowling_stats[["economy", "bowling_average", "bowling_strike_rate"]].fillna(0)
    ).any().any()

    # Verify season total runs against raw matches+deliveries join.
    raw_joined = raw_deliveries.merge(
        raw_matches[["id", "season"]], left_on="match_id", right_on="id", how="left"
    )
    raw_season_runs = (
        raw_joined[raw_joined["is_super_over"] == 0].groupby("season")["total_runs"].sum()
    )
    calc_season_runs = season_stats.groupby("season")["season_total_runs"].first()
    assert (raw_season_runs == calc_season_runs).all(), "Season total runs mismatch vs raw."

    bowler_dismissal_kinds = {
        "caught",
        "bowled",
        "lbw",
        "stumped",
        "caught and bowled",
        "hit wicket",
    }

    sample_players = [
        "SK Raina",
        "V Kohli",
        "MS Dhoni",
        "CH Gayle",
        "SL Malinga",
        "DJ Bravo",
        "R Ashwin",
    ]
    verification_rows: list[dict[str, object]] = []

    for player in sample_players:
        # Independent raw batting check
        p_bat_rows = raw_reg[raw_reg["batsman"] == player]
        p_appearances = pd.concat(
            [
                raw_reg[raw_reg["batsman"] == player][["match_id", "inning"]],
                raw_reg[raw_reg["non_striker"] == player][["match_id", "inning"]],
            ]
        ).drop_duplicates()
        raw_innings = len(p_appearances)
        raw_runs = int(p_bat_rows["batsman_runs"].sum())
        raw_balls = int((p_bat_rows["wide_runs"] == 0).sum())
        raw_fours = int((p_bat_rows["batsman_runs"] == 4).sum())
        raw_sixes = int((p_bat_rows["batsman_runs"] == 6).sum())
        raw_outs = int(
            (
                (raw_reg["player_dismissed"] == player)
                & (raw_reg["dismissal_kind"] != "retired hurt")
            ).sum()
        )
        raw_hs = (
            int(p_bat_rows.groupby(["match_id", "inning"])["batsman_runs"].sum().max())
            if len(p_bat_rows) > 0
            else 0
        )

        bat_row = batting_stats[batting_stats["player"] == player].iloc[0]
        assert int(bat_row["innings"]) == raw_innings
        assert int(bat_row["total_runs"]) == raw_runs
        assert int(bat_row["balls_faced"]) == raw_balls
        assert int(bat_row["fours"]) == raw_fours
        assert int(bat_row["sixes"]) == raw_sixes
        assert int(bat_row["dismissals"]) == raw_outs
        assert int(bat_row["highest_score"]) == raw_hs

        # Independent raw bowling check (if player bowled)
        p_bowl_rows = raw_reg[raw_reg["bowler"] == player]
        raw_wkts = int(p_bowl_rows["dismissal_kind"].isin(bowler_dismissal_kinds).sum())
        raw_conceded = int(
            (p_bowl_rows["batsman_runs"] + p_bowl_rows["wide_runs"] + p_bowl_rows["noball_runs"]).sum()
        )
        raw_legal = int(
            ((p_bowl_rows["wide_runs"] == 0) & (p_bowl_rows["noball_runs"] == 0)).sum()
        )

        bowl_subset = bowling_stats[bowling_stats["player"] == player]
        if len(bowl_subset) > 0:
            bowl_row = bowl_subset.iloc[0]
            assert int(bowl_row["wickets"]) == raw_wkts
            assert int(bowl_row["runs_conceded"]) == raw_conceded
            assert int(bowl_row["legal_balls"]) == raw_legal
            econ_display = bowl_row["economy"]
        else:
            assert raw_legal == 0
            econ_display = np.nan

        verification_rows.append(
            {
                "player": player,
                "runs": raw_runs,
                "innings": raw_innings,
                "dismissals": raw_outs,
                "balls_faced": raw_balls,
                "highest_score": raw_hs,
                "wickets": raw_wkts,
                "legal_balls": raw_legal,
                "runs_conceded": raw_conceded,
                "economy": econ_display,
                "verified": True,
            }
        )

    return pd.DataFrame(verification_rows)


def run_analytics_pipeline() -> None:
    """Run the full Phase 3 analytics engine and export all CSV deliverables."""
    matches, deliveries = load_cleaned_data()

    batting_stats = compute_batting_stats(deliveries)
    bowling_stats = compute_bowling_stats(deliveries)
    player_rankings = compute_player_rankings(batting_stats, bowling_stats)
    season_stats = compute_season_stats(matches, deliveries)
    player_comparison = compute_player_comparison(batting_stats, bowling_stats)

    verification_df = validate_against_raw(batting_stats, bowling_stats, season_stats)

    batting_stats.to_csv(BATTING_STATS_PATH, index=False)
    bowling_stats.to_csv(BOWLING_STATS_PATH, index=False)
    season_stats.to_csv(SEASON_STATS_PATH, index=False)
    player_rankings.to_csv(PLAYER_RANKINGS_PATH, index=False)
    player_comparison.to_csv(PLAYER_COMPARISON_PATH, index=False)

    print("=== ANALYTICS PIPELINE COMPLETE ===")
    print(f"batting_stats:     {batting_stats.shape} -> {BATTING_STATS_PATH}")
    print(f"bowling_stats:     {bowling_stats.shape} -> {BOWLING_STATS_PATH}")
    print(f"season_stats:      {season_stats.shape} -> {SEASON_STATS_PATH}")
    print(f"player_rankings:   {player_rankings.shape} -> {PLAYER_RANKINGS_PATH}")
    print(f"player_comparison: {player_comparison.shape} -> {PLAYER_COMPARISON_PATH}")

    print("\n=== SAMPLE PLAYER VERIFICATION AGAINST RAW RECORDS ===")
    print(verification_df.to_string(index=False))

    print("\n=== SEASON TOP PERFORMERS (ORANGE & PURPLE CAP) ===")
    top_bat = season_stats[season_stats["is_top_batsman"]][
        ["season", "player", "runs", "strike_rate", "season_total_runs"]
    ].rename(columns={"player": "top_batsman", "runs": "top_runs"})
    top_bowl = season_stats[season_stats["is_top_bowler"]][
        ["season", "player", "wickets", "economy", "season_bowler_wickets", "season_total_wickets"]
    ].rename(columns={"player": "top_bowler", "wickets": "top_wickets"})
    print(top_bat.merge(top_bowl, on="season").to_string(index=False))

    print("\n=== PLAYER RANKINGS PREVIEW ===")
    for cat, group in player_rankings.groupby("category", sort=False):
        print(f"\n-- {cat} ({group['qualification_filter'].iloc[0]}) --")
        print(group[["dense_rank", "player", "metric_name", "metric_value"]].to_string(index=False))


if __name__ == "__main__":
    run_analytics_pipeline()
