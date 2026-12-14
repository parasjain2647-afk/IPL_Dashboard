-- =============================================================================
-- IPL Analytics - Oracle SQL Analytical Queries
-- Target Platform: Oracle Database 12c+
-- Demonstrates: INNER JOIN, LEFT JOIN, GROUP BY, HAVING, ORDER BY, Subqueries,
--               Aggregate Functions, DENSE_RANK(), ROW_NUMBER(), and Views.
-- =============================================================================

-- -----------------------------------------------------------------------------
-- Query 1: Top 10 Run Scorers (Computed from DELIVERIES + DENSE_RANK)
-- Explains career batting aggregation directly from ball-by-ball records
-- (regular innings only, excluding wides from balls faced).
-- -----------------------------------------------------------------------------
WITH bat_appearances AS (
    SELECT DISTINCT match_id, inning, batsman_id AS player_id
    FROM deliveries
    WHERE is_super_over = 0
    UNION
    SELECT DISTINCT match_id, inning, non_striker_id AS player_id
    FROM deliveries
    WHERE is_super_over = 0
),
bat_innings AS (
    SELECT player_id, COUNT(*) AS innings
    FROM bat_appearances
    GROUP BY player_id
),
bat_agg AS (
    SELECT
        batsman_id AS player_id,
        SUM(batsman_runs) AS total_runs,
        SUM(CASE WHEN wide_runs = 0 THEN 1 ELSE 0 END) AS balls_faced,
        SUM(CASE WHEN batsman_runs = 4 THEN 1 ELSE 0 END) AS fours,
        SUM(CASE WHEN batsman_runs = 6 THEN 1 ELSE 0 END) AS sixes
    FROM deliveries
    WHERE is_super_over = 0
    GROUP BY batsman_id
)
SELECT
    DENSE_RANK() OVER (ORDER BY ba.total_runs DESC) AS batting_rank,
    ROW_NUMBER() OVER (ORDER BY ba.total_runs DESC, ba.balls_faced ASC) AS row_num,
    p.player_name,
    bi.innings,
    ba.total_runs,
    ba.balls_faced,
    ROUND(100.0 * ba.total_runs / NULLIF(ba.balls_faced, 0), 2) AS strike_rate,
    ba.fours,
    ba.sixes
FROM bat_agg ba
INNER JOIN bat_innings bi ON ba.player_id = bi.player_id
INNER JOIN players p      ON ba.player_id = p.player_id
ORDER BY ba.total_runs DESC
FETCH FIRST 10 ROWS ONLY;

-- -----------------------------------------------------------------------------
-- Query 2: Top 10 Wicket Takers (Bowler-Credited Wickets + DENSE_RANK)
-- Excludes run-outs, retired hurt, and obstructing the field via is_bowler_wicket.
-- -----------------------------------------------------------------------------
SELECT
    DENSE_RANK() OVER (ORDER BY wickets DESC) AS bowling_rank,
    player_name,
    innings,
    wickets,
    runs_conceded,
    ROUND(legal_balls / 6.0, 2) AS overs_bowled,
    ROUND(runs_conceded / NULLIF(legal_balls / 6.0, 0), 2) AS economy
FROM (
    SELECT
        p.player_name,
        COUNT(DISTINCT d.match_id || '-' || d.inning) AS innings,
        SUM(d.is_bowler_wicket) AS wickets,
        SUM(d.batsman_runs + d.wide_runs + d.noball_runs) AS runs_conceded,
        SUM(d.is_legal_delivery) AS legal_balls
    FROM deliveries d
    INNER JOIN players p
        ON d.bowler_id = p.player_id
    WHERE d.is_super_over = 0
    GROUP BY p.player_name
)
ORDER BY wickets DESC, economy ASC
FETCH FIRST 10 ROWS ONLY;

-- -----------------------------------------------------------------------------
-- Query 3: Highest Batting Averages (Minimum 20 Innings & >= 1 Dismissal)
-- Queries the vw_player_batting_summary view with HAVING/WHERE filter & DENSE_RANK.
-- -----------------------------------------------------------------------------
SELECT
    DENSE_RANK() OVER (ORDER BY batting_average DESC) AS avg_rank,
    player_name,
    innings,
    dismissals,
    not_outs,
    total_runs,
    batting_average,
    strike_rate
FROM vw_player_batting_summary
WHERE innings >= 20
  AND dismissals >= 1
ORDER BY batting_average DESC, total_runs DESC
FETCH FIRST 10 ROWS ONLY;

-- -----------------------------------------------------------------------------
-- Query 4: Highest Strike Rates (Minimum 300 Balls Faced)
-- Demonstrates DENSE_RANK handling tied strike rates (e.g., CH Gayle & RR Pant).
-- -----------------------------------------------------------------------------
SELECT
    DENSE_RANK() OVER (ORDER BY strike_rate DESC) AS sr_rank,
    ROW_NUMBER() OVER (ORDER BY strike_rate DESC, player_name ASC) AS row_num,
    player_name,
    innings,
    total_runs,
    balls_faced,
    strike_rate,
    sixes
FROM (
    SELECT
        p.player_name,
        b.innings,
        b.total_runs,
        b.balls_faced,
        b.strike_rate,
        b.sixes
    FROM players p
    INNER JOIN player_batting_stats b
        ON p.player_id = b.player_id
    GROUP BY p.player_name, b.innings, b.total_runs, b.balls_faced, b.strike_rate, b.sixes
    HAVING b.balls_faced >= 300
)
ORDER BY strike_rate DESC, player_name ASC
FETCH FIRST 10 ROWS ONLY;

-- -----------------------------------------------------------------------------
-- Query 5: Best Bowling Economy (Minimum 50 Overs = 300 Legal Balls)
-- Uses lower economy = better rank (ORDER BY economy ASC).
-- -----------------------------------------------------------------------------
SELECT
    DENSE_RANK() OVER (ORDER BY economy ASC) AS economy_rank,
    player_name,
    innings,
    overs_bowled,
    runs_conceded,
    wickets,
    economy,
    bowling_average
FROM vw_player_bowling_summary
WHERE overs_bowled >= 50
ORDER BY economy ASC, wickets DESC
FETCH FIRST 10 ROWS ONLY;

-- -----------------------------------------------------------------------------
-- Query 6: Season-Wise Total Runs & Top Batsman per Season
-- Combines vw_season_summary with a correlated/windowed subquery on DELIVERIES.
-- -----------------------------------------------------------------------------
SELECT
    s.season,
    s.total_matches,
    s.regular_total_runs,
    s.total_runs_incl_super_over,
    top_bat.player_name AS top_batsman,
    top_bat.season_runs AS top_batsman_runs
FROM vw_season_summary s
INNER JOIN (
    SELECT
        season,
        player_name,
        season_runs,
        DENSE_RANK() OVER (PARTITION BY season ORDER BY season_runs DESC) AS rnk
    FROM (
        SELECT
            m.season,
            p.player_name,
            SUM(d.batsman_runs) AS season_runs
        FROM matches m
        INNER JOIN deliveries d ON m.match_id = d.match_id
        INNER JOIN players p    ON d.batsman_id = p.player_id
        WHERE d.is_super_over = 0
        GROUP BY m.season, p.player_name
    )
) top_bat
    ON s.season = top_bat.season
   AND top_bat.rnk = 1
ORDER BY s.season ASC;

-- -----------------------------------------------------------------------------
-- Query 7: Season-Wise Total Wickets & Top Bowler per Season
-- Reports total dismissals, bowler-credited wickets, and Purple Cap leader.
-- -----------------------------------------------------------------------------
SELECT
    s.season,
    s.regular_total_wickets,
    s.regular_bowler_wickets,
    top_bowl.player_name AS top_bowler,
    top_bowl.season_wickets AS top_bowler_wickets
FROM vw_season_summary s
INNER JOIN (
    SELECT
        season,
        player_name,
        season_wickets,
        DENSE_RANK() OVER (PARTITION BY season ORDER BY season_wickets DESC) AS rnk
    FROM (
        SELECT
            m.season,
            p.player_name,
            SUM(d.is_bowler_wicket) AS season_wickets
        FROM matches m
        INNER JOIN deliveries d ON m.match_id = d.match_id
        INNER JOIN players p    ON d.bowler_id = p.player_id
        WHERE d.is_super_over = 0
        GROUP BY m.season, p.player_name
    )
) top_bowl
    ON s.season = top_bowl.season
   AND top_bowl.rnk = 1
ORDER BY s.season ASC;

-- -----------------------------------------------------------------------------
-- Query 8: Team-Wise Wins & Win Percentage (Using vw_team_performance)
-- -----------------------------------------------------------------------------
SELECT
    DENSE_RANK() OVER (ORDER BY matches_won DESC) AS win_rank,
    team_name,
    short_name,
    matches_played,
    matches_won,
    no_results,
    win_percentage
FROM vw_team_performance
ORDER BY matches_won DESC, win_percentage DESC;

-- -----------------------------------------------------------------------------
-- Query 9: Head-to-Head Player Comparison (Using vw_player_comparison)
-- Replace the IN list with any two player names from PLAYERS.
-- -----------------------------------------------------------------------------
SELECT
    player_name,
    runs,
    batting_average,
    strike_rate,
    fours,
    sixes,
    highest_score_display,
    wickets,
    overs_bowled,
    economy,
    best_bowling_figures
FROM vw_player_comparison
WHERE player_name IN ('V Kohli', 'SK Raina')
ORDER BY runs DESC;

-- -----------------------------------------------------------------------------
-- Query 10: Venue-Wise Match Statistics (Subquery + GROUP BY + HAVING)
-- Computes matches hosted, average match runs, and chase vs defend win splits
-- for venues hosting at least 5 IPL matches.
-- -----------------------------------------------------------------------------
SELECT
    m.venue,
    m.city,
    COUNT(*)                                           AS total_matches,
    SUM(CASE WHEN m.win_by_runs > 0 THEN 1 ELSE 0 END) AS bat_first_wins,
    SUM(CASE WHEN m.win_by_wickets > 0 THEN 1 ELSE 0 END) AS chase_wins,
    ROUND(AVG(mr.match_total_runs), 2)                 AS avg_match_runs,
    MAX(mr.match_total_runs)                           AS highest_match_runs
FROM matches m
INNER JOIN (
    SELECT
        match_id,
        SUM(total_runs) AS match_total_runs
    FROM deliveries
    WHERE is_super_over = 0
    GROUP BY match_id
) mr
    ON m.match_id = mr.match_id
GROUP BY m.venue, m.city
HAVING COUNT(*) >= 5
ORDER BY total_matches DESC, avg_match_runs DESC;
