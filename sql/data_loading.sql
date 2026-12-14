-- =============================================================================
-- IPL Analytics - Oracle Data Loading & ETL Script
-- Purpose: Load cleaned CSV datasets into Oracle staging tables and populate
--          the normalized 3NF relational schema defined in sql/schema.sql.
--
-- HOW TO IMPORT CSVs INTO THE STAGING TABLES BELOW:
--   Option A (Oracle SQL Developer GUI - Recommended for beginners):
--     1. Execute Step 1 (CREATE TABLE stg_*) below.
--     2. In SQL Developer Connections -> Tables, right-click each STG_* table
--        and select "Import Data...".
--     3. Choose the matching CSV file from the Data/ folder:
--          STG_MATCHES       <- Data/cleaned_matches.csv
--          STG_DELIVERIES    <- Data/cleaned_deliveries.csv
--          STG_BATTING_STATS <- Data/batting_stats.csv
--          STG_BOWLING_STATS <- Data/bowling_stats.csv
--        Ensure Header = checked, Format = CSV, Encoding = UTF-8.
--     4. Run Step 2 (ETL INSERT statements) below.
--
--   Option B (Oracle SQL*Loader CLI - High speed for 150,460 deliveries):
--     Sample control file (deliveries.ctl):
--       OPTIONS (SKIP=1)
--       LOAD DATA
--       INFILE 'Data/cleaned_deliveries.csv'
--       INTO TABLE stg_deliveries
--       FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
--       TRAILING NULLCOLS
--       (match_id, inning, batting_team, bowling_team, over_no, ball_no,
--        batsman, non_striker, bowler, is_super_over, wide_runs, bye_runs,
--        legbye_runs, noball_runs, penalty_runs, batsman_runs, extra_runs,
--        total_runs, player_dismissed, dismissal_kind, fielder,
--        is_legal_delivery, is_wicket, is_bowler_wicket)
--     Run: sqlldr userid=user/pass@db control=deliveries.ctl direct=true
-- =============================================================================

-- -----------------------------------------------------------------------------
-- STEP 1: Create Staging Tables matching CSV column structures
-- -----------------------------------------------------------------------------
CREATE TABLE stg_matches (
    id              NUMBER(10),
    season          NUMBER(4),
    city            VARCHAR2(60),
    match_date_str  VARCHAR2(20),
    team1           VARCHAR2(100),
    team2           VARCHAR2(100),
    toss_winner     VARCHAR2(100),
    toss_decision   VARCHAR2(10),
    result          VARCHAR2(20),
    dl_applied      NUMBER(1),
    winner          VARCHAR2(100),
    win_by_runs     NUMBER(4),
    win_by_wickets  NUMBER(2),
    player_of_match VARCHAR2(100),
    venue           VARCHAR2(150),
    umpire1         VARCHAR2(60),
    umpire2         VARCHAR2(60)
);

CREATE TABLE stg_deliveries (
    match_id          NUMBER(10),
    inning            NUMBER(1),
    batting_team      VARCHAR2(100),
    bowling_team      VARCHAR2(100),
    over_no           NUMBER(2),
    ball_no           NUMBER(2),
    batsman           VARCHAR2(100),
    non_striker       VARCHAR2(100),
    bowler            VARCHAR2(100),
    is_super_over     NUMBER(1),
    wide_runs         NUMBER(2),
    bye_runs          NUMBER(2),
    legbye_runs       NUMBER(2),
    noball_runs       NUMBER(2),
    penalty_runs      NUMBER(2),
    batsman_runs      NUMBER(2),
    extra_runs        NUMBER(2),
    total_runs        NUMBER(2),
    player_dismissed  VARCHAR2(100),
    dismissal_kind    VARCHAR2(30),
    fielder           VARCHAR2(100),
    is_legal_delivery VARCHAR2(10),
    is_wicket         VARCHAR2(10),
    is_bowler_wicket  VARCHAR2(10)
);

CREATE TABLE stg_batting_stats (
    player                VARCHAR2(100),
    matches_batted        NUMBER(5),
    innings               NUMBER(5),
    dismissals            NUMBER(5),
    not_outs              NUMBER(5),
    total_runs            NUMBER(7),
    batting_average       NUMBER(6, 2),
    balls_faced           NUMBER(7),
    strike_rate           NUMBER(6, 2),
    fours                 NUMBER(5),
    sixes                 NUMBER(5),
    fifties               NUMBER(4),
    hundreds              NUMBER(4),
    highest_score         NUMBER(4),
    highest_score_not_out VARCHAR2(10),
    highest_score_display VARCHAR2(10)
);

CREATE TABLE stg_bowling_stats (
    player               VARCHAR2(100),
    matches_bowled       NUMBER(5),
    innings              NUMBER(5),
    wickets              NUMBER(5),
    runs_conceded        NUMBER(7),
    legal_balls          NUMBER(7),
    overs_bowled         NUMBER(6, 2),
    overs_cricket        VARCHAR2(10),
    economy              NUMBER(6, 2),
    bowling_average      NUMBER(6, 2),
    bowling_strike_rate  NUMBER(6, 2),
    best_bowling_wickets NUMBER(2),
    best_bowling_runs    NUMBER(3),
    best_bowling_figures VARCHAR2(12),
    wides_conceded       NUMBER(5),
    noballs_conceded     NUMBER(5)
);

-- -----------------------------------------------------------------------------
-- STEP 2: Populate Normalized Dimension & Fact Tables (Run AFTER CSV import)
-- -----------------------------------------------------------------------------

-- 2.1 Load distinct TEAMS
INSERT INTO teams (team_name, short_name)
SELECT DISTINCT team_name,
    CASE team_name
        WHEN 'Chennai Super Kings'         THEN 'CSK'
        WHEN 'Deccan Chargers'             THEN 'DC'
        WHEN 'Delhi Daredevils'            THEN 'DD'
        WHEN 'Gujarat Lions'               THEN 'GL'
        WHEN 'Kings XI Punjab'             THEN 'KXIP'
        WHEN 'Kochi Tuskers Kerala'        THEN 'KTK'
        WHEN 'Kolkata Knight Riders'       THEN 'KKR'
        WHEN 'Mumbai Indians'              THEN 'MI'
        WHEN 'Pune Warriors'               THEN 'PW'
        WHEN 'Rajasthan Royals'            THEN 'RR'
        WHEN 'Rising Pune Supergiant'      THEN 'RPS'
        WHEN 'Royal Challengers Bangalore' THEN 'RCB'
        WHEN 'Sunrisers Hyderabad'         THEN 'SRH'
    END AS short_name
FROM (
    SELECT team1 AS team_name FROM stg_matches WHERE team1 IS NOT NULL
    UNION
    SELECT team2 AS team_name FROM stg_matches WHERE team2 IS NOT NULL
    UNION
    SELECT batting_team AS team_name FROM stg_deliveries WHERE batting_team IS NOT NULL
    UNION
    SELECT bowling_team AS team_name FROM stg_deliveries WHERE bowling_team IS NOT NULL
);

-- 2.2 Load distinct PLAYERS across all roles (batting, bowling, fielding, POTM)
INSERT INTO players (player_name)
SELECT DISTINCT player_name
FROM (
    SELECT batsman AS player_name FROM stg_deliveries WHERE batsman IS NOT NULL
    UNION
    SELECT non_striker AS player_name FROM stg_deliveries WHERE non_striker IS NOT NULL
    UNION
    SELECT bowler AS player_name FROM stg_deliveries WHERE bowler IS NOT NULL
    UNION
    SELECT player_dismissed AS player_name FROM stg_deliveries WHERE player_dismissed IS NOT NULL
    UNION
    SELECT fielder AS player_name FROM stg_deliveries WHERE fielder IS NOT NULL
    UNION
    SELECT player_of_match AS player_name FROM stg_matches WHERE player_of_match IS NOT NULL
);

-- 2.3 Load MATCHES with foreign key lookups
INSERT INTO matches (
    match_id, season, city, match_date, team1_id, team2_id, toss_winner_id,
    toss_decision, result, dl_applied, winner_id, win_by_runs, win_by_wickets,
    player_of_match_id, venue, umpire1, umpire2
)
SELECT
    sm.id,
    sm.season,
    sm.city,
    TO_DATE(sm.match_date_str, 'YYYY-MM-DD'),
    t1.team_id,
    t2.team_id,
    tw.team_id,
    sm.toss_decision,
    sm.result,
    sm.dl_applied,
    wn.team_id,
    sm.win_by_runs,
    sm.win_by_wickets,
    potm.player_id,
    sm.venue,
    sm.umpire1,
    sm.umpire2
FROM stg_matches sm
INNER JOIN teams t1 ON t1.team_name = sm.team1
INNER JOIN teams t2 ON t2.team_name = sm.team2
INNER JOIN teams tw ON tw.team_name = sm.toss_winner
LEFT JOIN teams wn ON wn.team_name = sm.winner
LEFT JOIN players potm ON potm.player_name = sm.player_of_match;

-- 2.4 Load DELIVERIES with foreign key lookups & boolean-to-NUMBER conversion
INSERT INTO deliveries (
    match_id, inning, batting_team_id, bowling_team_id, over_no, ball_no,
    batsman_id, non_striker_id, bowler_id, is_super_over,
    wide_runs, bye_runs, legbye_runs, noball_runs, penalty_runs,
    batsman_runs, extra_runs, total_runs,
    player_dismissed_id, dismissal_kind, fielder_id,
    is_legal_delivery, is_wicket, is_bowler_wicket
)
SELECT
    sd.match_id,
    sd.inning,
    bt.team_id,
    bwt.team_id,
    sd.over_no,
    sd.ball_no,
    bat.player_id,
    ns.player_id,
    bowl.player_id,
    sd.is_super_over,
    sd.wide_runs,
    sd.bye_runs,
    sd.legbye_runs,
    sd.noball_runs,
    sd.penalty_runs,
    sd.batsman_runs,
    sd.extra_runs,
    sd.total_runs,
    dism.player_id,
    sd.dismissal_kind,
    fld.player_id,
    CASE WHEN UPPER(TRIM(sd.is_legal_delivery)) = 'TRUE' THEN 1 ELSE 0 END,
    CASE WHEN UPPER(TRIM(sd.is_wicket)) = 'TRUE' THEN 1 ELSE 0 END,
    CASE WHEN UPPER(TRIM(sd.is_bowler_wicket)) = 'TRUE' THEN 1 ELSE 0 END
FROM stg_deliveries sd
INNER JOIN teams bt     ON bt.team_name = sd.batting_team
INNER JOIN teams bwt    ON bwt.team_name = sd.bowling_team
INNER JOIN players bat  ON bat.player_name = sd.batsman
INNER JOIN players ns   ON ns.player_name = sd.non_striker
INNER JOIN players bowl ON bowl.player_name = sd.bowler
LEFT JOIN players dism  ON dism.player_name = sd.player_dismissed
LEFT JOIN players fld   ON fld.player_name = sd.fielder;

-- 2.5 Load PLAYER_BATTING_STATS
INSERT INTO player_batting_stats (
    player_id, matches_batted, innings, dismissals, not_outs, total_runs,
    batting_average, balls_faced, strike_rate, fours, sixes, fifties,
    hundreds, highest_score, highest_score_not_out, highest_score_display
)
SELECT
    p.player_id,
    sb.matches_batted,
    sb.innings,
    sb.dismissals,
    sb.not_outs,
    sb.total_runs,
    sb.batting_average,
    sb.balls_faced,
    sb.strike_rate,
    sb.fours,
    sb.sixes,
    sb.fifties,
    sb.hundreds,
    sb.highest_score,
    CASE WHEN UPPER(TRIM(sb.highest_score_not_out)) = 'TRUE' THEN 1 ELSE 0 END,
    sb.highest_score_display
FROM stg_batting_stats sb
INNER JOIN players p ON p.player_name = sb.player;

-- 2.6 Load PLAYER_BOWLING_STATS
INSERT INTO player_bowling_stats (
    player_id, matches_bowled, innings, wickets, runs_conceded, legal_balls,
    overs_bowled, overs_cricket, economy, bowling_average, bowling_strike_rate,
    best_bowling_wickets, best_bowling_runs, best_bowling_figures,
    wides_conceded, noballs_conceded
)
SELECT
    p.player_id,
    sb.matches_bowled,
    sb.innings,
    sb.wickets,
    sb.runs_conceded,
    sb.legal_balls,
    sb.overs_bowled,
    sb.overs_cricket,
    sb.economy,
    sb.bowling_average,
    sb.bowling_strike_rate,
    sb.best_bowling_wickets,
    sb.best_bowling_runs,
    sb.best_bowling_figures,
    sb.wides_conceded,
    sb.noballs_conceded
FROM stg_bowling_stats sb
INNER JOIN players p ON p.player_name = sb.player;

COMMIT;
