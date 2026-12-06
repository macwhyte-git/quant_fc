"""
Standings loader: raw JSON file -> PostgreSQL standings table

WHAT:
    Reads a saved raw standings file, flattens it into one row per team per
    group, and upserts those rows into the standings table. A row whose key
    (provider, league, season, team, group) already exists is replaced.

HOW:
    The table is defined once in Python (standings_table). Then:
        - flatten_standings():  raw dictionary -> list of flat records
        - upsert_standings():   records -> database, replacing duplicates
        - load_standings_file(): ties the steps together for one file
    Unlike fixtures, the flattening is written by hand instead of using
    pandas, because the league and season sit in a different part of the
    response from the team rows and have to be copied onto every row.

WHY:
    Loading from the saved file means we can re-run it without spending API
    requests. The upsert makes re-running harmless. The primary key
    includes the league and season because the team rows alone don't say
    which table they belong to.

DEPENDENCIES:
    Third-party (installed with pip):
        - sqlalchemy: defines the table and builds the upsert. The
          PostgreSQL-specific insert() provides ON CONFLICT DO UPDATE.
        - psycopg (v3): the driver SQLAlchemy uses to talk to PostgreSQL.
          Not imported here, loaded behind the scenes via reader.py.
    Our own modules:
        - quant_fc.data.reader: provides get_engine()
    Built into Python (nothing to install):
        - json, pathlib, datetime
    Note: no pandas here. The nesting is simple enough to flatten directly.
"""

# USES: json, pathlib and datetime (Python built-ins).
import json
from datetime import datetime
from pathlib import Path

# USES: sqlalchemy (third-party, pip install sqlalchemy).
from sqlalchemy import (
    Column,
    DateTime,
    Integer,
    MetaData,
    SmallInteger,
    Table,
    Text,
    func,
)

# USES: sqlalchemy's PostgreSQL dialect, for on_conflict_do_update().
from sqlalchemy.dialects.postgresql import insert

# USES: our own module reader.py (not a library, part of this project).
from quant_fc.data.reader import get_engine


# WHAT: The value stored in every row's provider column.
# WHY:  Same convention as fixtures, and half of the key so another data
#       source can't collide with API-Football's IDs.
PROVIDER = "API-Football"

# WHAT: A container that collects this module's table definitions.
# NOTE: fixtures_loader.py has its own. Two separate containers is one of
#       the things we may tidy up when we extract shared pieces.
metadata = MetaData()

# WHAT: The three blocks of stats each team row carries, and the fields
#       inside each block.
# HOW:  The API calls the blocks "all", "home" and "away". We name the
#       first one "overall" because ALL is a reserved word in SQL.
# WHY:  Generating the 18 stat columns from these two lists avoids typing
#       them out by hand, and keeps the table and the flatten step in sync.
STAT_BLOCKS = ["overall", "home", "away"]
STAT_FIELDS = ["played", "win", "draw", "lose", "goals_for", "goals_against"]

# WHAT: The definition of the standings table, as Python.
# HOW:  Key columns first, then descriptive columns, then the generated
#       stat columns, then the timestamps. SmallInteger is plenty for
#       counts this size.
# WHY:  A single source of truth: the loader takes its column list from
#       here. Column names avoid the SQL reserved words group, update, all.
# USES: Table and Column (sqlalchemy).
standings_table = Table(
    "standings",
    metadata,
    Column("provider", Text, primary_key=True, server_default=PROVIDER),
    Column("league_id", Integer, primary_key=True),
    Column("season", SmallInteger, primary_key=True),
    Column("team_id", Integer, primary_key=True),
    Column("group_name", Text, primary_key=True),
    Column("team_name", Text),
    Column("rank", SmallInteger),
    Column("points", SmallInteger),
    Column("goals_diff", SmallInteger),
    Column("form", Text),
    Column("status", Text),
    Column("description", Text),
    *[
        Column(f"{block}_{field}", SmallInteger)
        for block in STAT_BLOCKS
        for field in STAT_FIELDS
    ],
    Column("api_updated_at", DateTime(timezone=True)),
    Column("ingested_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
)

# WHAT: The columns that together identify one row.
# WHY:  Used for duplicate checking in the file and as the upsert's
#       conflict target.
KEY_COLUMNS = ["provider", "league_id", "season", "team_id", "group_name"]

# WHAT: Every column whose value comes from our code (not the database).
# HOW:  All columns except ingested_at, which the database fills in.
DATA_COLUMNS = [c.name for c in standings_table.columns if c.name != "ingested_at"]


def _stat_block(prefix, block):
    # WHAT: Turn one nested stats block into flat columns.
    # HOW:  {"played": 46, "win": 29, ..., "goals": {"for": 95, "against": 30}}
    #       becomes {"overall_played": 46, "overall_win": 29, ...,
    #       "overall_goals_for": 95, "overall_goals_against": 30}.
    # WHY:  Called three times (overall, home, away) so the same logic is
    #       written once.
    return {
        f"{prefix}_played": block["played"],
        f"{prefix}_win": block["win"],
        f"{prefix}_draw": block["draw"],
        f"{prefix}_lose": block["lose"],
        f"{prefix}_goals_for": block["goals"]["for"],
        f"{prefix}_goals_against": block["goals"]["against"],
    }


def flatten_standings(raw):
    # WHAT: Turn the raw API dictionary into a list of flat records, one per
    #       team per group.
    # HOW:  Walks the structure response -> league -> standings (a list of
    #       groups) -> rows. The league id and season come from the league
    #       block and are copied onto every row. A missing field raises a
    #       KeyError, so a change in the API's shape fails loudly instead of
    #       loading incomplete data.
    # WHY:  A league can have several groups (some competitions do), so we
    #       loop over all of them rather than assuming there is one.
    # USES: datetime.fromisoformat (Python built-in) to parse the API's
    #       "update" timestamp.
    records = []

    for item in raw["response"]:
        league = item["league"]

        for group_table in league["standings"]:
            for row in group_table:
                record = {
                    "provider": PROVIDER,
                    "league_id": league["id"],
                    "season": league["season"],
                    "team_id": row["team"]["id"],
                    # A missing group becomes "" because a primary key
                    # column can't hold NULL.
                    "group_name": row.get("group") or "",
                    "team_name": row["team"]["name"],
                    "rank": row["rank"],
                    "points": row["points"],
                    "goals_diff": row["goalsDiff"],
                    "form": row.get("form"),
                    "status": row.get("status"),
                    "description": row.get("description"),
                    "api_updated_at": (
                        datetime.fromisoformat(row["update"]) if row.get("update") else None
                    ),
                }
                record.update(_stat_block("overall", row["all"]))
                record.update(_stat_block("home", row["home"]))
                record.update(_stat_block("away", row["away"]))
                records.append(record)

    return records


def upsert_standings(engine, records):
    # WHAT: Write the records to the standings table, replacing any row
    #       whose key already exists.
    # HOW:  insert() builds an INSERT, and on_conflict_do_update() says "if
    #       the key already exists, overwrite the non-key columns with the
    #       new values" (excluded refers to the row we tried to insert).
    #       engine.begin() opens a transaction that commits if everything
    #       worked and rolls back if anything failed.
    # WHY:  Re-running never creates duplicates, corrected data replaces old
    #       data, and a failure part-way leaves the table untouched.
    #       ingested_at is not updated, so it keeps meaning "first loaded".
    # USES: insert (sqlalchemy PostgreSQL dialect), engine from reader.py.
    update_columns = [c for c in DATA_COLUMNS if c not in KEY_COLUMNS]

    stmt = insert(standings_table)
    stmt = stmt.on_conflict_do_update(
        index_elements=KEY_COLUMNS,
        set_={c: stmt.excluded[c] for c in update_columns},
    )

    with engine.begin() as conn:
        conn.execute(stmt, records)

    return len(records)


def load_standings_file(path, engine=None):
    # WHAT: Load one raw standings file into the database. Returns the
    #       number of rows written.
    # HOW:  Read the file, flatten, sanity-check, make sure the table
    #       exists, then upsert.
    # WHY:  This is the function other code calls. The engine can be passed
    #       in (handy for tests) but defaults to the shared one.
    engine = engine or get_engine()

    with open(Path(path), encoding="utf-8") as f:
        raw = json.load(f)

    if not raw.get("response"):
        raise ValueError(f"No standings found in {path}")

    records = flatten_standings(raw)

    if not records:
        raise ValueError(f"No team rows found in {path}")

    # Two rows with the same key in one batch would make the upsert fail, so
    # check up front and fail with a clearer message.
    keys = [tuple(r[k] for k in KEY_COLUMNS) for r in records]
    if len(keys) != len(set(keys)):
        raise ValueError(f"Duplicate standings rows inside {path}")

    # Creates the table only if it doesn't already exist.
    metadata.create_all(engine)

    return upsert_standings(engine, records)