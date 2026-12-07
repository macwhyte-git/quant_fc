-- =====================================================================
-- silver.team_matches: load from silver.matches
--
-- WHAT:
--   Fills silver.team_matches by turning each row of silver.matches into
--   two rows, one for each side of the match.
--
-- HOW:
--   Two SELECTs from silver.matches joined with UNION ALL. The first
--   treats the home team as "the team", and the second treats the away
--   team as "the team". Goals are swapped to match, so goals_for always
--   means what that team scored. is_home is TRUE in the first SELECT and
--   FALSE in the second.
--
-- WHY:
--   This is the shape the Poisson model reads from. It is built from
--   silver.matches, not from bronze, so the two silver tables can never
--   disagree about which matches exist. UNION ALL is used, not plain
--   UNION, because plain UNION removes duplicate rows. We want every row
--   kept, and checking for duplicates would be wasted work.
--
-- DEPENDENCIES:
--   PostgreSQL features used:
--     - INSERT ... SELECT (standard SQL)
--     - UNION ALL (standard SQL, stacks two result sets)
--   Tables read:
--     - silver.matches, which must already be loaded by
--       02_matches_load.sql
--   Must already exist:
--     - the silver.team_matches table from 03_team_matches_table.sql
--   Python:
--     - none. This is plain SQL, run by build.py through SQLAlchemy.
--
-- NOTE ON FORMAT:
--   Keep colons followed by a space or a newline in comments, because
--   SQLAlchemy would read a colon followed straight by a letter as a
--   placeholder.
-- =====================================================================
INSERT INTO silver.team_matches (
    provider, match_id, league_id, season, kickoff_utc, matchweek,
    team_id, team_name, opponent_id, opponent_name,
    is_home, goals_for, goals_against
)

-- WHAT: The home side's view of every match.
-- HOW:  The home team is the team and the away team is the opponent.
--       Goals keep their order, because the home team's goals are the
--       goals scored.
-- WHY:  Gives one row per match for the team playing at home.
SELECT
    provider, match_id, league_id, season, kickoff_utc, matchweek,
    home_team_id, home_team_name, away_team_id, away_team_name,
    TRUE, home_goals, away_goals
FROM silver.matches

UNION ALL

-- WHAT: The away side's view of every match.
-- HOW:  The away team is the team and the home team is the opponent.
--       Goals are swapped, because the away team's goals are the goals
--       scored.
-- WHY:  Gives the second row per match, for the team playing away. The
--       two halves together mean every match appears exactly twice.
SELECT
    provider, match_id, league_id, season, kickoff_utc, matchweek,
    away_team_id, away_team_name, home_team_id, home_team_name,
    FALSE, away_goals, home_goals
FROM silver.matches;