-- =====================================================================
-- silver.matches: load from bronze
--
-- WHAT:
--   Fills silver.matches from the bronze table public.fixtures. It keeps
--   only finished regular-season matches that have a recorded score,
--   renames columns into our own vocabulary, and derives two new columns,
--   matchweek and result.
--
-- HOW:
--   An INSERT ... SELECT. The SELECT reads and reshapes rows from bronze,
--   and the INSERT writes them into the silver table. The order of the
--   columns in the INSERT list must match the order in the SELECT list,
--   because rows are matched up by position, not by name.
--
-- WHY:
--   Bronze mirrors the API, with every status code and every round,
--   playoffs included. The Poisson model needs one clean row per
--   regular-season match. Playoffs are left out because they are a
--   different kind of match, and our data for them is incomplete, since
--   matches that went to extra time or penalties never had the FT status
--   we fetched. The regular season is complete, and we confirmed that by
--   checking every team's totals against the official standings.
--
-- DEPENDENCIES:
--   PostgreSQL features used:
--     - INSERT ... SELECT (standard SQL)
--     - regexp_replace() (PostgreSQL text function)
--     - CAST (standard SQL type conversion)
--     - CASE (standard SQL if/else)
--     - LIKE (standard SQL pattern match)
--   Tables read:
--     - public.fixtures, the bronze table loaded by the ingestion code
--   Must already exist, with data loaded:
--     - the silver.matches table from 01_matches_table.sql
--   Python:
--     - none. This is plain SQL, run by build.py through SQLAlchemy.
--
-- NOTE ON FORMAT:
--   Keep colons followed by a space or a newline in comments, because
--   SQLAlchemy would read a colon followed straight by a letter as a
--   placeholder.
-- =====================================================================
INSERT INTO silver.matches (
    provider, match_id, league_id, season, kickoff_utc, matchweek,
    home_team_id, home_team_name, away_team_id, away_team_name,
    home_goals, away_goals, result
)
SELECT
    -- WHAT: The identifying columns, renamed.
    -- HOW:  fixture_id becomes match_id, and league_season becomes season.
    -- WHY:  Our own names stay the same whichever provider supplies the
    --       data, so everything downstream can rely on them.
    f.provider,
    f.fixture_id,
    f.league_id,
    f.league_season,
    f.fixture_date,

    -- WHAT: The matchweek as a number.
    -- HOW:  The bronze round is text like "Regular Season - 12".
    --       regexp_replace removes every character that is not a digit
    --       ('[^0-9]' means "anything except 0 to 9", and 'g' means do it
    --       everywhere in the string), leaving "12". CAST then turns that
    --       text into a whole number.
    -- WHY:  A number can be sorted and compared, which text like
    --       "Regular Season - 9" cannot (it would sort after "- 46").
    CAST(regexp_replace(f.league_round, '[^0-9]', '', 'g') AS SMALLINT),

    -- WHAT: The two teams, by ID and by name.
    -- HOW:  Straight renames of the bronze columns.
    -- WHY:  Keeps the silver column names consistent with the table
    --       definition.
    f.teams_home_id,
    f.teams_home_name,
    f.teams_away_id,
    f.teams_away_name,

    -- WHAT: The final score.
    -- HOW:  Straight renames. The WHERE clause below guarantees neither
    --       value is missing.
    -- WHY:  Goals are what the Poisson model learns from.
    f.goals_home,
    f.goals_away,

    -- WHAT: The result, H for a home win, A for an away win, D for a draw.
    -- HOW:  CASE checks each condition in order and returns the first
    --       one that is true. ELSE catches equal scores.
    -- WHY:  A convenience for quick queries and for scoring predictions
    --       against reality later.
    CASE
        WHEN f.goals_home > f.goals_away THEN 'H'
        WHEN f.goals_home < f.goals_away THEN 'A'
        ELSE 'D'
    END
FROM public.fixtures f

-- WHAT: Which bronze rows are allowed into silver.
-- HOW:  Four conditions that must all be true. FT means the match
--       finished in normal time. LIKE 'Regular Season%' matches any round
--       starting with those words, where the percent sign means "anything
--       after". The last two conditions skip any row without a score.
-- WHY:  This is silver's definition of a usable match. Anything that
--       fails these conditions stays in bronze, where nothing is lost.
WHERE f.fixture_status_short = 'FT'
  AND f.league_round LIKE 'Regular Season%'
  AND f.goals_home IS NOT NULL
  AND f.goals_away IS NOT NULL;