"""Data exploration, validation, and cleaning pipeline for IPL Analytics.

Reads raw datasets from Data/matches.csv and Data/deliveries.csv without modifying
them, applies documented cricket-aware cleaning rules, validates domain
constraints, and writes Data/cleaned_matches.csv and Data/cleaned_deliveries.csv.
"""

from pathlib import Path
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "Data"

RAW_MATCHES_PATH = DATA_DIR / "matches.csv"
RAW_DELIVERIES_PATH = DATA_DIR / "deliveries.csv"
CLEANED_MATCHES_PATH = DATA_DIR / "cleaned_matches.csv"
CLEANED_DELIVERIES_PATH = DATA_DIR / "cleaned_deliveries.csv"

TEAM_NAME_MAP = {
    "Rising Pune Supergiants": "Rising Pune Supergiant",
}

BOWLER_WICKET_KINDS = frozenset(
    {
        "caught",
        "bowled",
        "lbw",
        "stumped",
        "caught and bowled",
        "hit wicket",
    }
)


def load_raw_data(
    matches_path: Path = RAW_MATCHES_PATH,
    deliveries_path: Path = RAW_DELIVERIES_PATH,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load the raw IPL matches and deliveries CSV files."""
    matches = pd.read_csv(matches_path)
    deliveries = pd.read_csv(deliveries_path)
    return matches, deliveries


def _strip_object_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Trim leading/trailing whitespace from string columns while preserving NaNs."""
    cleaned = df.copy()
    str_cols = cleaned.select_dtypes(include=["object", "string"]).columns
    for col in str_cols:
        cleaned[col] = cleaned[col].apply(
            lambda val: val.strip() if isinstance(val, str) else val
        )
    return cleaned


def _standardize_team_columns(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Apply consistent franchise naming across the given team columns."""
    cleaned = df.copy()
    for col in columns:
        if col in cleaned.columns:
            cleaned[col] = cleaned[col].replace(TEAM_NAME_MAP)
    return cleaned


def clean_matches(matches: pd.DataFrame) -> pd.DataFrame:
    """Clean match-level data while preserving all valid match records."""
    df = _strip_object_columns(matches)
    df = _standardize_team_columns(
        df, ["team1", "team2", "toss_winner", "winner"]
    )

    # Parse and normalize match dates to ISO YYYY-MM-DD format.
    parsed_dates = pd.to_datetime(df["date"], errors="raise")
    df["date"] = parsed_dates.dt.strftime("%Y-%m-%d")

    # All 7 missing city values correspond to Dubai International Cricket Stadium.
    dubai_mask = df["city"].isna() & (
        df["venue"] == "Dubai International Cricket Stadium"
    )
    df.loc[dubai_mask, "city"] = "Dubai"

    # Drop umpire3 because 100% of its values (636/636) are missing.
    if "umpire3" in df.columns and df["umpire3"].isna().all():
        df = df.drop(columns=["umpire3"])

    # Impute missing umpire metadata with 'Unknown' rather than dropping the match.
    for col in ("umpire1", "umpire2"):
        if col in df.columns:
            df[col] = df[col].fillna("Unknown")

    # Note: winner and player_of_match remain NaN for 'no result' matches (3 rows)
    # so abandoned matches are never counted as team wins or player awards.
    return df


def clean_deliveries(deliveries: pd.DataFrame) -> pd.DataFrame:
    """Clean ball-by-ball data and add cricket validation flags."""
    df = _strip_object_columns(deliveries)
    df = _standardize_team_columns(df, ["batting_team", "bowling_team"])

    # Fix 10th-ball wrapping in 9 overs where ball number wrapped from 9 back to 1
    # (which caused 1 false exact-duplicate row in match_id=221, inning=1, over=4).
    # Preserves all 150,460 valid deliveries while ensuring unique (match_id, inning, over, ball).
    df["ball"] = (
        df.groupby(["match_id", "inning", "over"], sort=False).cumcount() + 1
    )

    # Cricket validation flags (kept alongside original columns):
    # - Legal delivery: neither a wide nor a no-ball (wides/no-balls are re-bowled).
    # - Wicket: any dismissal event (including run-outs, retired hurt, obstructing the field).
    # - Bowler wicket: excludes run out, retired hurt, and obstructing the field.
    df["is_legal_delivery"] = (df["wide_runs"] == 0) & (df["noball_runs"] == 0)
    df["is_wicket"] = df["player_dismissed"].notna()
    df["is_bowler_wicket"] = df["dismissal_kind"].isin(BOWLER_WICKET_KINDS)

    # Note: player_dismissed, dismissal_kind, and fielder remain NaN when not applicable
    # (not-out balls, or dismissals without a fielder such as bowled/lbw).
    return df


def validate_cricket_rules(
    matches: pd.DataFrame, deliveries: pd.DataFrame
) -> dict[str, int]:
    """Run domain and referential integrity assertions on cleaned datasets."""
    match_ids = set(matches["id"])
    delivery_match_ids = set(deliveries["match_id"])

    assert matches["id"].is_unique, "Duplicate match IDs found in matches."
    assert match_ids == delivery_match_ids, (
        "Mismatch between matches.id and deliveries.match_id."
    )
    assert deliveries.duplicated().sum() == 0, (
        "Exact duplicate rows remain in deliveries."
    )
    assert (
        deliveries.duplicated(subset=["match_id", "inning", "over", "ball"]).sum()
        == 0
    ), "Duplicate (match_id, inning, over, ball) keys remain in deliveries."

    extra_sum = (
        deliveries["wide_runs"]
        + deliveries["bye_runs"]
        + deliveries["legbye_runs"]
        + deliveries["noball_runs"]
        + deliveries["penalty_runs"]
    )
    assert (deliveries["extra_runs"] == extra_sum).all(), (
        "extra_runs does not equal sum of component extra columns."
    )
    assert (
        deliveries["total_runs"]
        == deliveries["batsman_runs"] + deliveries["extra_runs"]
    ).all(), "total_runs does not equal batsman_runs + extra_runs."

    assert (
        deliveries["player_dismissed"].notna()
        == deliveries["dismissal_kind"].notna()
    ).all(), "Mismatch between player_dismissed and dismissal_kind presence."
    assert (
        deliveries["fielder"].notna() & deliveries["player_dismissed"].isna()
    ).sum() == 0, "Fielder recorded on a non-dismissal delivery."

    # Verify every delivery's batting/bowling team belongs to that match's teams.
    merged = deliveries[["match_id", "batting_team", "bowling_team"]].merge(
        matches[["id", "team1", "team2"]],
        left_on="match_id",
        right_on="id",
        how="left",
    )
    assert (
        (merged["batting_team"] == merged["team1"])
        | (merged["batting_team"] == merged["team2"])
    ).all(), "Delivery batting_team does not match either team in matches."
    assert (
        (merged["bowling_team"] == merged["team1"])
        | (merged["bowling_team"] == merged["team2"])
    ).all(), "Delivery bowling_team does not match either team in matches."

    return {
        "matches_rows": int(len(matches)),
        "matches_cols": int(matches.shape[1]),
        "deliveries_rows": int(len(deliveries)),
        "deliveries_cols": int(deliveries.shape[1]),
        "legal_deliveries": int(deliveries["is_legal_delivery"].sum()),
        "wides": int((deliveries["wide_runs"] > 0).sum()),
        "noballs": int((deliveries["noball_runs"] > 0).sum()),
        "super_over_deliveries": int((deliveries["is_super_over"] == 1).sum()),
        "total_wickets": int(deliveries["is_wicket"].sum()),
        "bowler_wickets": int(deliveries["is_bowler_wicket"].sum()),
        "non_bowler_wickets": int(
            (deliveries["is_wicket"] & ~deliveries["is_bowler_wicket"]).sum()
        ),
        "not_out_deliveries": int((~deliveries["is_wicket"]).sum()),
    }


def run_cleaning_pipeline() -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int]]:
    """Execute the full exploration, cleaning, validation, and export pipeline."""
    raw_matches, raw_deliveries = load_raw_data()

    print("=== RAW DATA EXPLORATION ===")
    print(f"Raw matches shape: {raw_matches.shape}")
    print(f"Raw deliveries shape: {raw_deliveries.shape}")
    print("\nMatches missing values (before):\n", raw_matches.isna().sum())
    print("\nDeliveries missing values (before):\n", raw_deliveries.isna().sum())

    cleaned_matches = clean_matches(raw_matches)
    cleaned_deliveries = clean_deliveries(raw_deliveries)
    metrics = validate_cricket_rules(cleaned_matches, cleaned_deliveries)

    cleaned_matches.to_csv(CLEANED_MATCHES_PATH, index=False)
    cleaned_deliveries.to_csv(CLEANED_DELIVERIES_PATH, index=False)

    print("\n=== CLEANING & VALIDATION COMPLETE ===")
    print(f"Cleaned matches shape: {cleaned_matches.shape} -> {CLEANED_MATCHES_PATH}")
    print(
        f"Cleaned deliveries shape: {cleaned_deliveries.shape} -> {CLEANED_DELIVERIES_PATH}"
    )
    print("\nMatches missing values (after):\n", cleaned_matches.isna().sum())
    print("\nDeliveries missing values (after):\n", cleaned_deliveries.isna().sum())
    print("\nCricket validation summary:")
    for key, value in metrics.items():
        print(f"  {key}: {value:,}")

    return cleaned_matches, cleaned_deliveries, metrics


if __name__ == "__main__":
    run_cleaning_pipeline()
