-- =====================================================================
-- silver.matches: table definition
--
-- WHAT:
--   Defines the silver.matches table. One row per finished regular-season
--   match, with the home and away goals side by side.
--
-- HOW:
--   A CREATE TABLE statement with a type for every column, a primary key,
--   and CHECK rules that the database enforces on every insert. built_at
--   records when this snapshot of the table was made.
--
-- WHY:
--   Declaring the table up front makes the rules part of the table itself,
--   so bad rows are rejected on the way in instead of being discovered
--   later. This is the clean, model-ready record of what happened on the
--   pitch. Playoffs are excluded (by the load file, not here).
--
-- DEPENDENCIES:
--   PostgreSQL features used:
--     - PRIMARY KEY, NOT NULL and CHECK constraints (standard SQL)
--     - TIMESTAMPTZ (a date and time that knows its time zone)
--     - now() (the current time, used as a default)
--   Must already exist:
--     - the silver schema, which build.py creates before running this file
--   Python:
--     - none. This is plain SQL, run by build.py through SQLAlchemy.
--
-- NOTE ON FORMAT:
--   SQLAlchemy treats a colon followed straight by a letter as a
--   placeholder, even inside comments. Keep colons followed by a space
--   or a newline, as in the headings above.
-- =====================================================================
CREATE TABLE silver.matches (

    -- WHAT: The columns that identify one match.
    -- HOW:  provider says where the data came from, and match_id is that
    --       provider's own ID for the match. Together they form the
    --       primary key at the bottom of the table definition.
    -- WHY:  Two providers could in future use the same ID for different
    --       matches, so the ID alone is not safe as a key.
    provider        TEXT         NOT NULL,
    match_id        INTEGER      NOT NULL,

    -- WHAT: Which competition, which season, and when the match kicked off.
    -- HOW:  season is the start year (2024 means 2024/25). kickoff_utc is a
    --       timestamp with a time zone, stored in UTC. matchweek is the
    --       round number (1 to 46 in the Championship).
    -- WHY:  Kickoff time lets us order matches in time later, which
    --       matters for weighting recent games more and for splitting
    --       earlier matches from later ones when testing the model.
    league_id       INTEGER      NOT NULL,
    season          SMALLINT     NOT NULL,
    kickoff_utc     TIMESTAMPTZ  NOT NULL,
    matchweek       SMALLINT     NOT NULL,

    -- WHAT: The two teams, by ID and by name.
    -- HOW:  Plain columns. Names are stored as they were at the time of
    --       the match.
    -- WHY:  IDs are what we join and group on, because names can be
    --       spelled differently across sources. Names are kept so results
    --       are readable without a lookup.
    home_team_id    INTEGER      NOT NULL,
    home_team_name  TEXT         NOT NULL,
    away_team_id    INTEGER      NOT NULL,
    away_team_name  TEXT         NOT NULL,

    -- WHAT: The final score, and the result derived from it.
    -- HOW:  Goals are whole numbers that cannot be negative or missing.
    --       result is one character, H (home win), D (draw) or A (away
    --       win), and the CHECK rejects anything else.
    -- WHY:  Goals are what the Poisson model learns from, so they must
    --       always be present and valid. The result is a convenience for
    --       quick queries and for scoring predictions later.
    home_goals      SMALLINT     NOT NULL CHECK (home_goals >= 0),
    away_goals      SMALLINT     NOT NULL CHECK (away_goals >= 0),
    result          CHAR(1)      NOT NULL CHECK (result IN ('H', 'D', 'A')),

    -- WHAT: When this table was built.
    -- HOW:  The database fills it in with the current time at the moment
    --       each row is inserted, so every row from one build carries
    --       almost the same value.
    -- WHY:  The table is a snapshot, so we need to be able to tell how old
    --       it is. Later it lets us record which silver build a model was
    --       fitted on.
    built_at        TIMESTAMPTZ  NOT NULL DEFAULT now(),

    -- WHAT: Table-level rules.
    -- HOW:  The primary key means no two rows can share a provider and
    --       match_id. The CHECK stops a team being listed as playing
    --       itself.
    -- WHY:  Duplicate matches would double-count goals in the model, and a
    --       team playing itself would mean a data error upstream.
    PRIMARY KEY (provider, match_id),
    CHECK (home_team_id <> away_team_id)
);