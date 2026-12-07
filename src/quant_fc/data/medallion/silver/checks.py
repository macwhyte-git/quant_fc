"""
Silver checks

WHAT:
    Runs a set of quality checks against the silver tables, prints PASS or
    FAIL for each, and returns True only if every check passed.

HOW:
    Each check is a SQL query written to return the ROWS THAT BREAK THE
    RULE. No rows back means the check passes. Any rows back means it
    fails, and the first ten offending rows are printed so you can see
    exactly what is wrong. The queries are held in a dictionary (check
    name -> SQL), and run_checks() loops over it.

WHY:
    "Silver is correct" should be something we test, not assume. Writing
    each check as "show me the offenders" makes a failure easy to
    diagnose, because the evidence is printed. The checks work out their
    expected numbers from the data itself (for example the number of teams
    in a league), so they keep working when more leagues and seasons are
    added.

DEPENDENCIES:
    Third-party (installed with pip):
        - pandas: read_sql() runs a query and returns the result as a
          DataFrame, which makes "is it empty?" a one-line test.
        - sqlalchemy: text() marks a string as raw SQL. Also provides the
          engine that reader.py sets up.
        - psycopg (v3): the driver that talks to PostgreSQL. Not imported
          here, SQLAlchemy loads it behind the scenes.
    Our own modules:
        - quant_fc.data.reader: provides get_engine(), the shared database
          connection
    Built into Python (nothing to install):
        - none beyond basic language features

NOTE ON FORMAT:
    SQLAlchemy reads a colon followed straight by a letter inside a SQL
    string as a placeholder. None of the queries below use one. If you add
    a check, avoid writing that pattern in the SQL.
"""

# USES: pandas (third-party, pip install pandas).
import pandas as pd

# USES: sqlalchemy (third-party, pip install sqlalchemy).
from sqlalchemy import text

# USES: our own module reader.py (not a library, part of this project).
from quant_fc.data.reader import get_engine


# WHAT: The checks themselves, as a dictionary of name -> SQL query.
# HOW:  Every query returns the rows that break the rule, so an empty
#       result means PASS. Dictionaries keep their order, so the checks
#       run, and print, in the order written here.
# WHY:  Adding a check later means adding one entry. Nothing else changes.
CHECKS = {

    # WHAT: Each season has the right number of matches.
    # HOW:  In a league of n teams, everyone hosts everyone else once, so
    #       there are n * (n - 1) matches. For the Championship that is
    #       24 * 23 = 552. We count the teams from the data (distinct
    #       home teams), count the matches, and return any league and
    #       season where they disagree.
    # WHY:  Catches missing or extra matches. A missing match would quietly
    #       shift every team's rating a little.
    # USES: Plain SQL (WITH, GROUP BY, JOIN) on silver.matches.
    "matches per season = n * (n - 1)": """
        WITH teams AS (
            SELECT league_id, season, COUNT(DISTINCT home_team_id) AS n_teams
            FROM silver.matches
            GROUP BY league_id, season
        ),
        counts AS (
            SELECT league_id, season, COUNT(*) AS n_matches
            FROM silver.matches
            GROUP BY league_id, season
        )
        SELECT c.league_id, c.season, c.n_matches,
               t.n_teams * (t.n_teams - 1) AS expected
        FROM counts c
        JOIN teams t ON t.league_id = c.league_id AND t.season = c.season
        WHERE c.n_matches <> t.n_teams * (t.n_teams - 1)
    """,

    # WHAT: Every team plays the right number of matches.
    # HOW:  Each team plays every other team twice, once at home and once
    #       away, so 2 * (n - 1) matches (46 in the Championship). We count
    #       each team's rows in silver.team_matches and return any team
    #       whose count is different.
    # WHY:  The first check can pass while an individual team is wrong, for
    #       example one team missing a match and another having an extra
    #       one. This catches it per team.
    # USES: Plain SQL on silver.team_matches and silver.matches.
    "every team plays 2 * (n - 1) matches": """
        WITH n AS (
            SELECT league_id, season, COUNT(DISTINCT home_team_id) AS n_teams
            FROM silver.matches
            GROUP BY league_id, season
        )
        SELECT tm.league_id, tm.season, tm.team_name,
               COUNT(*) AS n_matches, 2 * (n.n_teams - 1) AS expected
        FROM silver.team_matches tm
        JOIN n ON n.league_id = tm.league_id AND n.season = tm.season
        GROUP BY tm.league_id, tm.season, tm.team_id, tm.team_name, n.n_teams
        HAVING COUNT(*) <> 2 * (n.n_teams - 1)
    """,

    # WHAT: No match appears twice.
    # HOW:  Groups rows by provider and match_id, and returns any group
    #       with more than one row.
    # WHY:  A duplicated match would double-count its goals. The primary
    #       key on silver.matches already makes this impossible, so this
    #       is a safety net in case that rule is ever loosened.
    # USES: Plain SQL.
    "no duplicate matches": """
        SELECT provider, match_id, COUNT(*) AS n
        FROM silver.matches
        GROUP BY provider, match_id
        HAVING COUNT(*) > 1
    """,

    # WHAT: Every match has a valid score.
    # HOW:  Returns rows where either goal count is missing or negative.
    # WHY:  Goals are what the model learns from. The NOT NULL and CHECK
    #       rules on the table already forbid this, so this is a safety
    #       net too.
    # USES: Plain SQL.
    "goals are present and not negative": """
        SELECT *
        FROM silver.matches
        WHERE home_goals IS NULL OR away_goals IS NULL
           OR home_goals < 0 OR away_goals < 0
    """,

    # WHAT: A team never plays itself.
    # HOW:  Returns rows where the home and away team IDs are the same.
    # WHY:  It would mean a data error upstream. Again, a CHECK rule on
    #       the table already forbids it, so this is a safety net.
    # USES: Plain SQL.
    "a team never plays itself": """
        SELECT *
        FROM silver.matches
        WHERE home_team_id = away_team_id
    """,

    # WHAT: team_matches has exactly twice as many rows as matches.
    # HOW:  Counts both tables and returns a row only if the team_matches
    #       count differs from double the matches count. The WHERE with
    #       no FROM works because the query selects constants and
    #       subqueries, so it returns one row or none.
    # WHY:  Every match should appear once from each side. A different
    #       count means the two tables have drifted apart.
    # USES: Plain SQL.
    "team_matches has exactly twice the rows of matches": """
        SELECT (SELECT COUNT(*) FROM silver.team_matches) AS team_match_rows,
               2 * (SELECT COUNT(*) FROM silver.matches) AS expected
        WHERE (SELECT COUNT(*) FROM silver.team_matches)
              <> 2 * (SELECT COUNT(*) FROM silver.matches)
    """,

    # WHAT: Silver agrees with the official league table.
    # HOW:  Adds up each team's matches played, goals for and goals against
    #       from silver.team_matches, and compares them with the same
    #       numbers in the bronze standings table. Returns any team where
    #       something differs. It is a LEFT JOIN from standings, so a team
    #       that is in the standings but missing from silver is caught
    #       too, instead of silently dropped.
    # WHY:  The standings come from a different API endpoint than the
    #       fixtures, so agreement between them is strong evidence that
    #       silver is complete and correct. This is the strongest check
    #       in the set.
    # USES: Plain SQL, reading the bronze table public.standings.
    "silver agrees with the official standings": """
        WITH per_team AS (
            SELECT league_id, season, team_id,
                   COUNT(*) AS played,
                   SUM(goals_for) AS gf,
                   SUM(goals_against) AS ga
            FROM silver.team_matches
            GROUP BY league_id, season, team_id
        )
        SELECT s.season, s.team_name,
               s.overall_played, p.played,
               s.overall_goals_for, p.gf,
               s.overall_goals_against, p.ga
        FROM public.standings s
        LEFT JOIN per_team p
          ON p.league_id = s.league_id
         AND p.season = s.season
         AND p.team_id = s.team_id
        WHERE p.team_id IS NULL
           OR s.overall_played <> p.played
           OR s.overall_goals_for <> p.gf
           OR s.overall_goals_against <> p.ga
    """,

    # WHAT: Silver is up to date with bronze.
    # HOW:  Looks for bronze fixtures that qualify for silver (finished,
    #       regular season, with a score) but have no matching row in
    #       silver.matches. A LEFT JOIN keeps every bronze row, and rows
    #       with no silver match show up as NULL on the silver side.
    # WHY:  Silver is a snapshot table, so it goes stale if new data is
    #       loaded into bronze and silver is not rebuilt. This check is
    #       the reminder.
    # USES: Plain SQL, reading the bronze table public.fixtures.
    "silver is up to date with bronze": """
        SELECT f.fixture_id, f.league_season, f.teams_home_name, f.teams_away_name
        FROM public.fixtures f
        LEFT JOIN silver.matches m
          ON m.provider = f.provider AND m.match_id = f.fixture_id
        WHERE f.fixture_status_short = 'FT'
          AND f.league_round LIKE 'Regular Season%'
          AND f.goals_home IS NOT NULL
          AND f.goals_away IS NOT NULL
          AND m.match_id IS NULL
    """,
}


def run_checks(engine=None):
    # WHAT: Run every check, print the outcome of each, and report whether
    #       all of them passed.
    # HOW:  Loops over CHECKS. For each, read_sql runs the query and
    #       returns the offending rows as a DataFrame. An empty DataFrame
    #       means PASS. Otherwise it prints FAIL, the number of offending
    #       rows, and the first ten of them. The engine can be passed in
    #       (handy for tests) but defaults to the shared one.
    # WHY:  Returns True or False, not printing and exiting, so the caller
    #       decides what to do with the result. The runner script turns a
    #       False into a non-zero exit code, which would let a future
    #       automated pipeline stop on a failed check.
    # USES: get_engine() from our own reader.py, pd.read_sql (pandas), and
    #       text (sqlalchemy).
    engine = engine or get_engine()
    all_passed = True

    for name, sql in CHECKS.items():
        offenders = pd.read_sql(text(sql), engine)

        if offenders.empty:
            print(f"PASS  {name}")
        else:
            all_passed = False
            print(f"FAIL  {name}  ({len(offenders)} rows)")
            print(offenders.head(10).to_string(index=False))

    return all_passed