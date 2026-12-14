-- =============================================================================
-- IPL Analytics - Oracle SQL Views
-- Target Platform: Oracle Database 12c+
-- Purpose: Reusable analytical views for dashboards, comparisons, and reporting.
-- =============================================================================

-- 1. Career Batting Summary View
CREATE OR REPLACE VIEW vw_player_batting_summary AS
SELECT
    p.player_id,
    p.player_name,
    b.matches_batted,
    b.innings,
    b.dismissals,
    b.not_outs,
    b.total_runs,
    b.batting_average,
    b.balls_faced,
    b.strike_rate,
    b.fours,
    b.sixes,
    b.fifties,
    b.hundreds,
    b.highest_score,
    b.highest_score_not_out,
    b.highest_score_display
FROM players p
INNER JOIN player_batting_stats b
    ON p.player_id = b.player_id;

-- 2. Career Bowling Summary View
CREATE OR REPLACE VIEW vw_player_bowling_summary AS
SELECT
    p.player_id,
    p.player_name,
    bw.matches_bowled,
    bw.innings,
    bw.wickets,
    bw.runs_conceded,
    bw.legal_balls,
    bw.overs_bowled,
    bw.overs_cricket,
    bw.economy,
    bw.bowling_average,
    bw.bowling_strike_rate,
    bw.best_bowling_wickets,
    bw.best_bowling_runs,
    bw.best_bowling_figures,
    bw.wides_conceded,
    bw.noballs_conceded
FROM players p
INNER JOIN player_bowling_stats bw
    ON p.player_id = bw.player_id;

-- 3. Unified Player Comparison View (LEFT JOIN across batting & bowling stats)
CREATE OR REPLACE VIEW vw_player_comparison AS
SELECT
    p.player_id,
    p.player_name,
    NVL(b.total_runs, 0)        AS runs,
    b.batting_average,
    b.strike_rate,
    NVL(b.fours, 0)             AS fours,
    NVL(b.sixes, 0)             AS sixes,
    NVL(b.innings, 0)           AS batting_innings,
    NVL(b.balls_faced, 0)       AS balls_faced,
    NVL(b.highest_score, 0)     AS highest_score,
    b.highest_score_display,
    NVL(bw.wickets, 0)          AS wickets,
    bw.economy,
    NVL(bw.innings, 0)          AS bowling_innings,
    NVL(bw.overs_bowled, 0)     AS overs_bowled,
    NVL(bw.runs_conceded, 0)    AS runs_conceded,
    bw.bowling_average,
    bw.bowling_strike_rate,
    bw.best_bowling_figures
FROM players p
LEFT JOIN player_batting_stats b
    ON p.player_id = b.player_id
LEFT JOIN player_bowling_stats bw
    ON p.player_id = bw.player_id
WHERE b.player_id IS NOT NULL
   OR bw.player_id IS NOT NULL;

-- 4. Season-Wise Aggregate Summary View
CREATE OR REPLACE VIEW vw_season_summary AS
SELECT
    m.season,
    COUNT(DISTINCT m.match_id)                                            AS total_matches,
    SUM(CASE WHEN d.is_super_over = 0 THEN d.total_runs ELSE 0 END)       AS regular_total_runs,
    SUM(d.total_runs)                                                     AS total_runs_incl_super_over,
    SUM(CASE WHEN d.is_super_over = 0 THEN d.is_wicket ELSE 0 END)        AS regular_total_wickets,
    SUM(CASE WHEN d.is_super_over = 0 THEN d.is_bowler_wicket ELSE 0 END) AS regular_bowler_wickets
FROM matches m
INNER JOIN deliveries d
    ON m.match_id = d.match_id
GROUP BY m.season;

-- 5. Team Performance View
CREATE OR REPLACE VIEW vw_team_performance AS
SELECT
    t.team_id,
    t.team_name,
    t.short_name,
    COUNT(m.match_id)                                              AS matches_played,
    SUM(CASE WHEN m.winner_id = t.team_id THEN 1 ELSE 0 END)       AS matches_won,
    SUM(CASE WHEN m.result = 'no result' THEN 1 ELSE 0 END)        AS no_results,
    ROUND(
        100.0 * SUM(CASE WHEN m.winner_id = t.team_id THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN m.result <> 'no result' THEN 1 ELSE 0 END), 0),
        2
    ) AS win_percentage
FROM teams t
LEFT JOIN matches m
    ON t.team_id IN (m.team1_id, m.team2_id)
GROUP BY t.team_id, t.team_name, t.short_name;

-- 6. Denormalized Match Details View
CREATE OR REPLACE VIEW vw_match_details AS
SELECT
    m.match_id,
    m.season,
    m.city,
    m.match_date,
    t1.team_name     AS team1,
    t2.team_name     AS team2,
    tw.team_name     AS toss_winner,
    m.toss_decision,
    m.result,
    m.dl_applied,
    wn.team_name     AS winner,
    m.win_by_runs,
    m.win_by_wickets,
    potm.player_name AS player_of_match,
    m.venue,
    m.umpire1,
    m.umpire2
FROM matches m
INNER JOIN teams t1     ON m.team1_id = t1.team_id
INNER JOIN teams t2     ON m.team2_id = t2.team_id
INNER JOIN teams tw     ON m.toss_winner_id = tw.team_id
LEFT JOIN teams wn      ON m.winner_id = wn.team_id
LEFT JOIN players potm  ON m.player_of_match_id = potm.player_id;
