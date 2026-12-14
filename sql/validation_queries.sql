-- =============================================================================
-- IPL Analytics - Oracle SQL Data & Metric Validation Queries
-- Target Platform: Oracle Database 12c+
-- Purpose: Reconcile Oracle table row counts, referential integrity, and
--          recomputed batting/bowling KPIs against Python-exported CSV stats.
-- =============================================================================

-- -----------------------------------------------------------------------------
-- Validation 1: Table Row Count Reconciliation
-- Expected counts from Phase 2 & 3 CSVs:
--   TEAMS: 13 | PLAYERS: 547 | MATCHES: 636 | DELIVERIES: 150,460
--   PLAYER_BATTING_STATS: 465 | PLAYER_BOWLING_STATS: 356
-- -----------------------------------------------------------------------------
SELECT 'TEAMS'                AS table_name, COUNT(*) AS row_count FROM teams
UNION ALL
SELECT 'PLAYERS'              AS table_name, COUNT(*) AS row_count FROM players
UNION ALL
SELECT 'MATCHES'              AS table_name, COUNT(*) AS row_count FROM matches
UNION ALL
SELECT 'DELIVERIES'           AS table_name, COUNT(*) AS row_count FROM deliveries
UNION ALL
SELECT 'PLAYER_BATTING_STATS' AS table_name, COUNT(*) AS row_count FROM player_batting_stats
UNION ALL
SELECT 'PLAYER_BOWLING_STATS' AS table_name, COUNT(*) AS row_count FROM player_bowling_stats;

-- -----------------------------------------------------------------------------
-- Validation 2: Orphan / Referential Integrity Checks (All should return 0)
-- -----------------------------------------------------------------------------
SELECT 'Matches missing from DELIVERIES' AS check_name, COUNT(*) AS issue_count
FROM matches m
LEFT JOIN deliveries d ON m.match_id = d.match_id
WHERE d.match_id IS NULL
UNION ALL
SELECT 'Deliveries arithmetic mismatch' AS check_name, COUNT(*) AS issue_count
FROM deliveries
WHERE total_runs <> batsman_runs + extra_runs
   OR extra_runs <> wide_runs + bye_runs + legbye_runs + noball_runs + penalty_runs
UNION ALL
SELECT 'Negative not-out innings' AS check_name, COUNT(*) AS issue_count
FROM player_batting_stats
WHERE not_outs < 0 OR innings <> dismissals + not_outs;

-- -----------------------------------------------------------------------------
-- Validation 3: Recompute Batting KPIs from DELIVERIES vs PLAYER_BATTING_STATS
-- Verifies 7 sample players (SK Raina, V Kohli, MS Dhoni, CH Gayle,
-- SL Malinga, DJ Bravo, R Ashwin). Any mismatch_flag <> 'OK' indicates drift.
-- -----------------------------------------------------------------------------
WITH appearances AS (
    SELECT DISTINCT match_id, inning, batsman_id AS player_id
    FROM deliveries
    WHERE is_super_over = 0
    UNION
    SELECT DISTINCT match_id, inning, non_striker_id AS player_id
    FROM deliveries
    WHERE is_super_over = 0
),
raw_innings AS (
    SELECT player_id, COUNT(*) AS calc_innings
    FROM appearances
    GROUP BY player_id
),
raw_bat AS (
    SELECT
        batsman_id AS player_id,
        SUM(batsman_runs) AS calc_runs,
        SUM(CASE WHEN wide_runs = 0 THEN 1 ELSE 0 END) AS calc_balls
    FROM deliveries
    WHERE is_super_over = 0
    GROUP BY batsman_id
),
raw_outs AS (
    SELECT
        player_dismissed_id AS player_id,
        COUNT(*) AS calc_dismissals
    FROM deliveries
    WHERE is_super_over = 0
      AND player_dismissed_id IS NOT NULL
      AND dismissal_kind <> 'retired hurt'
    GROUP BY player_dismissed_id
)
SELECT
    p.player_name,
    ri.calc_innings,
    b.innings                AS stored_innings,
    NVL(rb.calc_runs, 0)     AS calc_runs,
    b.total_runs             AS stored_runs,
    NVL(rb.calc_balls, 0)    AS calc_balls,
    b.balls_faced            AS stored_balls,
    NVL(ro.calc_dismissals, 0) AS calc_dismissals,
    b.dismissals             AS stored_dismissals,
    ROUND(NVL(rb.calc_runs, 0) / NULLIF(NVL(ro.calc_dismissals, 0), 0), 2) AS calc_avg,
    b.batting_average        AS stored_avg,
    CASE
        WHEN ri.calc_innings = b.innings
         AND NVL(rb.calc_runs, 0) = b.total_runs
         AND NVL(rb.calc_balls, 0) = b.balls_faced
         AND NVL(ro.calc_dismissals, 0) = b.dismissals
        THEN 'OK'
        ELSE 'MISMATCH'
    END AS validation_status
FROM players p
INNER JOIN player_batting_stats b ON p.player_id = b.player_id
INNER JOIN raw_innings ri         ON p.player_id = ri.player_id
LEFT JOIN raw_bat rb              ON p.player_id = rb.player_id
LEFT JOIN raw_outs ro             ON p.player_id = ro.player_id
WHERE p.player_name IN (
    'SK Raina', 'V Kohli', 'MS Dhoni', 'CH Gayle',
    'SL Malinga', 'DJ Bravo', 'R Ashwin'
)
ORDER BY b.total_runs DESC;

-- -----------------------------------------------------------------------------
-- Validation 4: Recompute Bowling KPIs from DELIVERIES vs PLAYER_BOWLING_STATS
-- Verifies bowler-credited wickets, legal balls, runs conceded, and economy.
-- -----------------------------------------------------------------------------
WITH raw_bowl AS (
    SELECT
        bowler_id AS player_id,
        SUM(is_bowler_wicket) AS calc_wickets,
        SUM(batsman_runs + wide_runs + noball_runs) AS calc_runs_conceded,
        SUM(is_legal_delivery) AS calc_legal_balls
    FROM deliveries
    WHERE is_super_over = 0
    GROUP BY bowler_id
)
SELECT
    p.player_name,
    rb.calc_wickets,
    bw.wickets               AS stored_wickets,
    rb.calc_runs_conceded,
    bw.runs_conceded         AS stored_runs_conceded,
    rb.calc_legal_balls,
    bw.legal_balls           AS stored_legal_balls,
    ROUND(rb.calc_runs_conceded / NULLIF(rb.calc_legal_balls / 6.0, 0), 2) AS calc_economy,
    bw.economy               AS stored_economy,
    CASE
        WHEN rb.calc_wickets = bw.wickets
         AND rb.calc_runs_conceded = bw.runs_conceded
         AND rb.calc_legal_balls = bw.legal_balls
        THEN 'OK'
        ELSE 'MISMATCH'
    END AS validation_status
FROM players p
INNER JOIN player_bowling_stats bw ON p.player_id = bw.player_id
INNER JOIN raw_bowl rb             ON p.player_id = rb.player_id
WHERE p.player_name IN (
    'SK Raina', 'V Kohli', 'CH Gayle', 'SL Malinga', 'DJ Bravo', 'R Ashwin'
)
ORDER BY bw.wickets DESC;

-- -----------------------------------------------------------------------------
-- Validation 5: Verify Tied Ranking Handling (DENSE_RANK vs ROW_NUMBER)
-- Confirms CH Gayle and RR Pant share rank 5 (151.21) without skipping rank 6.
-- -----------------------------------------------------------------------------
SELECT
    DENSE_RANK() OVER (ORDER BY strike_rate DESC) AS dense_rk,
    ROW_NUMBER() OVER (ORDER BY strike_rate DESC, player_name ASC) AS row_num,
    player_name,
    strike_rate
FROM vw_player_batting_summary
WHERE balls_faced >= 300
ORDER BY strike_rate DESC, player_name ASC
FETCH FIRST 10 ROWS ONLY;
