-- =====================================================================
-- silver.team_matches: table definition
--
-- WHAT:
--   Defines the silver.team_matches table. One row per team per match,
--   so every match appears twice, once from the home side's point of view
--   and once from the away side's.
--
-- HOW:
--   A CREATE TABLE statement with a type for every column, a primary key
--   and CHECK rules, in the same style as silver.matches. is_home says
--   which side of the match the row describes, and goals_for and
--   goals_against are from that team's point of view.
--
-- WHY:
--   The Poisson model is written as "goals scored depends on this team's
--   attack, the opponent's defence, and whether the team is at home".
--   That is one observation per team per match, which is exactly this
--   shape. silver.matches (home and away side by side) is easier to read,
--   and this table is easier to model from.
--
-- DEPENDENCIES:
--   PostgreSQL features used:
--     - PRIMARY KEY, NOT NULL and CHECK constraints (standard SQL)
--     - TIMESTAMPTZ and BOOLEAN types
--     - now() (the current time, used as a default)
--   Must already exist:
--     - the silver schema, which build.py creates before running this file
--   Python:
--     - none. This is plain SQL, run by build.py through SQLAlchemy.
--
-- NOTE ON FORMAT:
--   Keep colons followed by a space or a newline in comments, because
--   SQLAlchemy would read a colon followed straight by a letter as a
--   placeholder.
-- =====================================================================
CREATE TABLE silver.team_matches (

    -- WHAT: The columns that identify the match, plus when and where in
    --       the season it sits.
    -- HOW:  Copied from silver.matches by the load file.
    -- WHY:  Lets us trace any row back to its match, and order rows in
    --       time.
    provider        TEXT         NOT NULL,
    match_id        INTEGER      NOT NULL,
    league_id       INTEGER      NOT NULL,
    season          SMALLINT     NOT NULL,
    kickoff_utc     TIMESTAMPTZ  NOT NULL,
    matchweek       SMALLINT     NOT NULL,

    -- WHAT: The team this row is about, and its opponent.
    -- HOW:  For the home-side row, team is the home team. For the
    --       away-side row, team is the away team.
    -- WHY:  The model gives each team an attack rating and a defence
    --       rating, so each row must say who scored (team) and who they
    --       scored against (opponent).
    team_id         INTEGER      NOT NULL,
    team_name       TEXT         NOT NULL,
    opponent_id     INTEGER      NOT NULL,
    opponent_name   TEXT         NOT NULL,

    -- WHAT: Whether the team was playing at home, and the goals from its
    --       point of view.
    -- HOW:  goals_for is what the team scored, and goals_against is what
    --       it conceded. Neither can be negative or missing.
    -- WHY:  goals_for is the number the Poisson model predicts. is_home
    --       is how the model learns home advantage.
    is_home         BOOLEAN      NOT NULL,
    goals_for       SMALLINT     NOT NULL CHECK (goals_for >= 0),
    goals_against   SMALLINT     NOT NULL CHECK (goals_against >= 0),

    -- WHAT: When this table was built.
    -- HOW:  The database fills it in with the current time on insert.
    -- WHY:  The table is a snapshot, so we need to be able to tell how old
    --       it is.
    built_at        TIMESTAMPTZ  NOT NULL DEFAULT now(),

    -- WHAT: Table-level rules.
    -- HOW:  The primary key is provider, match_id and team_id together,
    --       so each match can appear once per team, and no more. The CHECK
    --       stops a team being its own opponent.
    -- WHY:  A match appearing twice for the same team would double-count
    --       its goals in the model.
    PRIMARY KEY (provider, match_id, team_id),
    CHECK (team_id <> opponent_id)
);