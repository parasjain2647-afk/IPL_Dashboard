"""Exploratory Data Analysis (EDA) and visualization generator for IPL Analytics.

Loads cleaned datasets from Data/cleaned_matches.csv and
Data/cleaned_deliveries.csv, computes cricket-accurate aggregations, and saves
both static (Matplotlib/Seaborn PNG) and interactive (Plotly HTML) charts to
the reports/ directory.
"""

from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import seaborn as sns


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "Data"
REPORTS_DIR = PROJECT_ROOT / "reports"

CLEANED_MATCHES_PATH = DATA_DIR / "cleaned_matches.csv"
CLEANED_DELIVERIES_PATH = DATA_DIR / "cleaned_deliveries.csv"

sns.set_theme(style="whitegrid", context="notebook")
PALETTE_PRIMARY = "#1f4e79"
PALETTE_ACCENT = "#e07a5f"


def _save_fig(fig: plt.Figure, filename: str) -> Path:
    """Save a Matplotlib figure into reports/ and release memory."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    output_path = REPORTS_DIR / filename
    fig.tight_layout()
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return output_path


def _annotate_horizontal_bars(ax: plt.Axes, fmt: str = "{:,.0f}") -> None:
    """Add numeric labels at the end of horizontal bar patches."""
    max_width = max((patch.get_width() for patch in ax.patches), default=0)
    offset = max_width * 0.012 if max_width else 0.5
    for patch in ax.patches:
        width = patch.get_width()
        if width <= 0:
            continue
        ax.text(
            width + offset,
            patch.get_y() + patch.get_height() / 2,
            fmt.format(width),
            va="center",
            ha="left",
            fontsize=9,
            color="#222222",
        )
    if max_width:
        ax.set_xlim(0, max_width * 1.14)


def _annotate_vertical_bars(ax: plt.Axes, fmt: str = "{:,.0f}") -> None:
    """Add numeric labels above vertical bar patches."""
    max_height = max((patch.get_height() for patch in ax.patches), default=0)
    offset = max_height * 0.015 if max_height else 0.5
    for patch in ax.patches:
        height = patch.get_height()
        if height <= 0:
            continue
        ax.text(
            patch.get_x() + patch.get_width() / 2,
            height + offset,
            fmt.format(height),
            va="bottom",
            ha="center",
            fontsize=9,
            color="#222222",
        )
    if max_height:
        ax.set_ylim(0, max_height * 1.14)


def compute_eda_tables(
    matches: pd.DataFrame, deliveries: pd.DataFrame
) -> dict[str, pd.DataFrame | pd.Series]:
    """Compute verified EDA tables from the cleaned IPL datasets."""
    # Regular deliveries exclude super-over balls so career player totals follow
    # standard IPL statistical conventions.
    reg_deliveries = deliveries[deliveries["is_super_over"] == 0].copy()
    deliv_with_season = deliveries.merge(
        matches[["id", "season"]], left_on="match_id", right_on="id", how="left"
    )

    matches_per_season = (
        matches.groupby("season")["id"]
        .count()
        .reset_index(name="matches")
        .sort_values("season")
    )

    runs_per_season = (
        deliv_with_season.groupby("season")["total_runs"]
        .sum()
        .reset_index(name="total_runs")
        .sort_values("season")
    )

    top_run_scorers = (
        reg_deliveries.groupby("batsman")["batsman_runs"]
        .sum()
        .sort_values(ascending=False)
        .head(10)
        .reset_index(name="runs")
    )

    top_wicket_takers = (
        reg_deliveries[reg_deliveries["is_bowler_wicket"]]
        .groupby("bowler")["is_bowler_wicket"]
        .sum()
        .sort_values(ascending=False)
        .head(10)
        .reset_index(name="wickets")
    )

    team_wins = (
        matches["winner"]
        .dropna()
        .value_counts()
        .reset_index()
    )
    team_wins.columns = ["team", "wins"]

    top_venues = (
        matches["venue"]
        .value_counts()
        .head(10)
        .reset_index()
    )
    top_venues.columns = ["venue", "matches"]

    delivery_runs_dist = (
        deliveries["total_runs"]
        .value_counts()
        .sort_index()
        .reset_index()
    )
    delivery_runs_dist.columns = ["total_runs", "deliveries"]

    innings_totals = (
        reg_deliveries.groupby(["match_id", "inning"])["total_runs"]
        .sum()
        .reset_index(name="innings_runs")
    )

    dismissal_counts = (
        deliveries[deliveries["is_wicket"]]
        .groupby("dismissal_kind")
        .agg(
            count=("dismissal_kind", "count"),
            bowler_credited=("is_bowler_wicket", "first"),
        )
        .sort_values("count", ascending=False)
        .reset_index()
    )
    dismissal_counts["credit_category"] = dismissal_counts["bowler_credited"].map(
        {True: "Bowler-Credited", False: "Non-Bowler Dismissal"}
    )

    return {
        "matches_per_season": matches_per_season,
        "runs_per_season": runs_per_season,
        "top_run_scorers": top_run_scorers,
        "top_wicket_takers": top_wicket_takers,
        "team_wins": team_wins,
        "top_venues": top_venues,
        "delivery_runs_dist": delivery_runs_dist,
        "innings_totals": innings_totals,
        "dismissal_counts": dismissal_counts,
    }


def generate_static_charts(tables: dict[str, pd.DataFrame | pd.Series]) -> list[Path]:
    """Generate static Matplotlib/Seaborn PNG visualizations in reports/."""
    saved: list[Path] = []

    # 1. Matches per season
    fig, ax = plt.subplots(figsize=(10, 5))
    df_m = tables["matches_per_season"]
    sns.barplot(data=df_m, x="season", y="matches", color=PALETTE_PRIMARY, ax=ax)
    ax.set_title("IPL Matches Played per Season (2008–2017)", fontsize=13, fontweight="bold")
    ax.set_xlabel("Season")
    ax.set_ylabel("Number of Matches")
    _annotate_vertical_bars(ax)
    saved.append(_save_fig(fig, "01_matches_per_season.png"))

    # 2. Total runs per season
    fig, ax = plt.subplots(figsize=(10, 5))
    df_r = tables["runs_per_season"]
    sns.barplot(data=df_r, x="season", y="total_runs", color="#2a9d8f", ax=ax)
    ax.set_title("Total Runs Scored per Season (All Deliveries)", fontsize=13, fontweight="bold")
    ax.set_xlabel("Season")
    ax.set_ylabel("Total Runs")
    _annotate_vertical_bars(ax)
    saved.append(_save_fig(fig, "02_total_runs_per_season.png"))

    # 3. Top 10 run scorers
    fig, ax = plt.subplots(figsize=(10, 6))
    df_bat = tables["top_run_scorers"]
    sns.barplot(
        data=df_bat,
        y="batsman",
        x="runs",
        hue="batsman",
        palette="Blues_r",
        legend=False,
        ax=ax,
    )
    ax.set_title("Top 10 IPL Run Scorers (Regular Innings, 2008–2017)", fontsize=13, fontweight="bold")
    ax.set_xlabel("Total Batsman Runs")
    ax.set_ylabel("Batsman")
    _annotate_horizontal_bars(ax)
    saved.append(_save_fig(fig, "03_top_10_run_scorers.png"))

    # 4. Top 10 wicket takers
    fig, ax = plt.subplots(figsize=(10, 6))
    df_bowl = tables["top_wicket_takers"]
    sns.barplot(
        data=df_bowl,
        y="bowler",
        x="wickets",
        hue="bowler",
        palette="Oranges_r",
        legend=False,
        ax=ax,
    )
    ax.set_title(
        "Top 10 IPL Wicket Takers (Bowler-Credited Wickets, Regular Innings)",
        fontsize=13,
        fontweight="bold",
    )
    ax.set_xlabel("Bowler-Credited Wickets")
    ax.set_ylabel("Bowler")
    _annotate_horizontal_bars(ax)
    saved.append(_save_fig(fig, "04_top_10_wicket_takers.png"))

    # 5. Most successful teams
    fig, ax = plt.subplots(figsize=(10, 6))
    df_teams = tables["team_wins"]
    sns.barplot(
        data=df_teams,
        y="team",
        x="wins",
        hue="team",
        palette="viridis",
        legend=False,
        ax=ax,
    )
    ax.set_title("Most Successful IPL Teams (Total Match Wins)", fontsize=13, fontweight="bold")
    ax.set_xlabel("Matches Won")
    ax.set_ylabel("Team")
    _annotate_horizontal_bars(ax)
    saved.append(_save_fig(fig, "05_most_successful_teams.png"))

    # 6. Most frequently used venues
    fig, ax = plt.subplots(figsize=(11, 6))
    df_venues = tables["top_venues"]
    sns.barplot(
        data=df_venues,
        y="venue",
        x="matches",
        hue="venue",
        palette="mako",
        legend=False,
        ax=ax,
    )
    ax.set_title("Top 10 Most Frequently Used IPL Venues", fontsize=13, fontweight="bold")
    ax.set_xlabel("Matches Hosted")
    ax.set_ylabel("Venue")
    _annotate_horizontal_bars(ax)
    saved.append(_save_fig(fig, "06_most_frequently_used_venues.png"))

    # 7. Distribution of runs (per-delivery and per-innings)
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
    df_dist = tables["delivery_runs_dist"]
    sns.barplot(
        data=df_dist,
        x="total_runs",
        y="deliveries",
        color=PALETTE_PRIMARY,
        ax=axes[0],
    )
    axes[0].set_title("Runs Scored per Delivery", fontsize=12, fontweight="bold")
    axes[0].set_xlabel("Total Runs on Delivery")
    axes[0].set_ylabel("Number of Deliveries")
    _annotate_vertical_bars(axes[0])

    df_inn = tables["innings_totals"]
    sns.histplot(
        data=df_inn,
        x="innings_runs",
        bins=30,
        kde=True,
        color="#2a9d8f",
        ax=axes[1],
    )
    mean_inn = df_inn["innings_runs"].mean()
    median_inn = df_inn["innings_runs"].median()
    axes[1].axvline(mean_inn, color="#d62828", linestyle="--", label=f"Mean: {mean_inn:.1f}")
    axes[1].axvline(median_inn, color="#f77f00", linestyle=":", label=f"Median: {median_inn:.1f}")
    axes[1].set_title("Distribution of Regular Innings Totals", fontsize=12, fontweight="bold")
    axes[1].set_xlabel("Innings Total Runs")
    axes[1].set_ylabel("Frequency (Innings)")
    axes[1].legend()
    saved.append(_save_fig(fig, "07_distribution_of_runs.png"))

    # 8. Dismissal types
    fig, ax = plt.subplots(figsize=(10, 5.5))
    df_dism = tables["dismissal_counts"]
    sns.barplot(
        data=df_dism,
        y="dismissal_kind",
        x="count",
        hue="credit_category",
        palette={"Bowler-Credited": PALETTE_PRIMARY, "Non-Bowler Dismissal": PALETTE_ACCENT},
        dodge=False,
        ax=ax,
    )
    ax.set_title("IPL Dismissal Types Breakdown", fontsize=13, fontweight="bold")
    ax.set_xlabel("Number of Dismissals")
    ax.set_ylabel("Dismissal Kind")
    ax.legend(title="Wicket Credit")
    _annotate_horizontal_bars(ax)
    saved.append(_save_fig(fig, "08_dismissal_types.png"))

    return saved


def generate_interactive_charts(tables: dict[str, pd.DataFrame | pd.Series]) -> list[Path]:
    """Generate interactive Plotly HTML charts in reports/."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []

    # Interactive 1: Season trends (Matches & Total Runs)
    fig_seasons = make_subplots(
        rows=1,
        cols=2,
        subplot_titles=("Matches per Season", "Total Runs per Season"),
    )
    df_m = tables["matches_per_season"]
    df_r = tables["runs_per_season"]
    fig_seasons.add_trace(
        go.Bar(x=df_m["season"], y=df_m["matches"], name="Matches", marker_color="#1f4e79"),
        row=1,
        col=1,
    )
    fig_seasons.add_trace(
        go.Scatter(
            x=df_r["season"],
            y=df_r["total_runs"],
            mode="lines+markers",
            name="Total Runs",
            line=dict(color="#2a9d8f", width=3),
        ),
        row=1,
        col=2,
    )
    fig_seasons.update_layout(
        title_text="IPL Season Overview (2008–2017)",
        template="plotly_white",
        height=450,
    )
    path_seasons = REPORTS_DIR / "interactive_season_analysis.html"
    fig_seasons.write_html(path_seasons)
    saved.append(path_seasons)

    # Interactive 2: Top 10 Run Scorers & Wicket Takers
    fig_players = make_subplots(
        rows=1,
        cols=2,
        subplot_titles=("Top 10 Run Scorers", "Top 10 Wicket Takers"),
        horizontal_spacing=0.18,
    )
    df_bat = tables["top_run_scorers"].iloc[::-1]
    df_bowl = tables["top_wicket_takers"].iloc[::-1]
    fig_players.add_trace(
        go.Bar(
            y=df_bat["batsman"],
            x=df_bat["runs"],
            orientation="h",
            name="Runs",
            marker_color="#1f4e79",
        ),
        row=1,
        col=1,
    )
    fig_players.add_trace(
        go.Bar(
            y=df_bowl["bowler"],
            x=df_bowl["wickets"],
            orientation="h",
            name="Wickets",
            marker_color="#e07a5f",
        ),
        row=1,
        col=2,
    )
    fig_players.update_layout(
        title_text="Top IPL Performers (Regular Innings)",
        template="plotly_white",
        height=500,
    )
    path_players = REPORTS_DIR / "interactive_top_players.html"
    fig_players.write_html(path_players)
    saved.append(path_players)

    # Interactive 3: Teams & Venues
    fig_tv = make_subplots(
        rows=1,
        cols=2,
        subplot_titles=("Most Successful Teams (Wins)", "Top 10 Venues (Matches)"),
        horizontal_spacing=0.28,
    )
    df_teams = tables["team_wins"].iloc[::-1]
    df_venues = tables["top_venues"].iloc[::-1]
    fig_tv.add_trace(
        go.Bar(
            y=df_teams["team"],
            x=df_teams["wins"],
            orientation="h",
            name="Wins",
            marker_color="#264653",
        ),
        row=1,
        col=1,
    )
    fig_tv.add_trace(
        go.Bar(
            y=df_venues["venue"],
            x=df_venues["matches"],
            orientation="h",
            name="Matches",
            marker_color="#2a9d8f",
        ),
        row=1,
        col=2,
    )
    fig_tv.update_layout(
        title_text="Team Success & Venue Frequency",
        template="plotly_white",
        height=550,
    )
    path_tv = REPORTS_DIR / "interactive_teams_and_venues.html"
    fig_tv.write_html(path_tv)
    saved.append(path_tv)

    # Interactive 4: Runs Distribution & Dismissal Types
    fig_rd = make_subplots(
        rows=1,
        cols=2,
        subplot_titles=("Runs per Delivery Distribution", "Dismissal Types"),
        horizontal_spacing=0.18,
    )
    df_dist = tables["delivery_runs_dist"]
    df_dism = tables["dismissal_counts"].iloc[::-1]
    fig_rd.add_trace(
        go.Bar(
            x=df_dist["total_runs"],
            y=df_dist["deliveries"],
            name="Deliveries",
            marker_color="#1f4e79",
        ),
        row=1,
        col=1,
    )
    fig_rd.add_trace(
        go.Bar(
            y=df_dism["dismissal_kind"],
            x=df_dism["count"],
            orientation="h",
            name="Dismissals",
            marker_color="#e07a5f",
        ),
        row=1,
        col=2,
    )
    fig_rd.update_layout(
        title_text="Scoring Distribution & Dismissal Breakdown",
        template="plotly_white",
        height=500,
    )
    path_rd = REPORTS_DIR / "interactive_runs_and_dismissals.html"
    fig_rd.write_html(path_rd)
    saved.append(path_rd)

    return saved


def run_eda() -> list[Path]:
    """Load cleaned datasets, compute EDA tables, and save all charts."""
    matches = pd.read_csv(CLEANED_MATCHES_PATH)
    deliveries = pd.read_csv(CLEANED_DELIVERIES_PATH)

    tables = compute_eda_tables(matches, deliveries)
    static_paths = generate_static_charts(tables)
    interactive_paths = generate_interactive_charts(tables)
    all_paths = static_paths + interactive_paths

    print("=== EDA VISUALIZATIONS GENERATED ===")
    for path in all_paths:
        print(f"  Saved: {path}")
    return all_paths


if __name__ == "__main__":
    run_eda()
