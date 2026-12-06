"""
Fixtures loader: raw JSON file -> PostgreSQL fixtures table

WHAT:
    Reads a saved raw fixtures file, flattens it into one row per match,
    and upserts those rows into the fixtures table. "Upsert" means a row
    whose (provider, fixture_id) already exists is replaced with the new
    version, and any other row is inserted.

HOW:
    The table is defined once in Python (fixtures_table). Four small
    functions then do the work:
        - flatten_fixtures():       raw dictionary -> tidy DataFrame
        - to_records():             DataFrame -> list of dictionaries
        - upsert_fixtures():        records -> database, replacing duplicates
        - load_fixtures_file():     ties the steps together for one file
    The database connection comes from reader.py.

WHY:
    Loading from the saved file (not straight from the API) means we can
    re-run or fix the loader any number of times without spending API
    requests. Defining the table in one place stops the table definition
    and the column handling drifting apart. The upsert makes re-running
    harmless: no duplicates, and corrected data replaces old data.

DEPENDENCIES:
    Third-party (installed with pip):
        - pandas: json_normalize() flattens the nested JSON into a table.
        - sqlalchemy: defines the table and builds the upsert. The
          PostgreSQL-specific insert() (from sqlalchemy.dialects.postgresql)
          is what provides ON CONFLICT DO UPDATE.
        - psycopg (v3): the driver SQLAlchemy uses to talk to PostgreSQL.
          Not imported here, loaded behind the scenes via reader.py.
    Our own modules:
        - quant_fc.data.reader: provides get_engine()
    Built into Python (nothing to install):
        - json, pathlib
"""

# USES: json and pathlib (Python built-ins).
import json
from pathlib import Path

# USES: pandas (third-party, pip install pandas).
import pandas as pd

# USES: sqlalchemy (third-party). These describe the table's columns and
#       their PostgreSQL types.
from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    Integer,
    MetaData,
    SmallInteger,
    Table,
    Text,
    func,
)

# USES: sqlalchemy's PostgreSQL dialect. This version of insert() adds
#       .on_conflict_do_update(), which is PostgreSQL's upsert.
from sqlalchemy.dialects.postgresql import insert

# USES: our own module reader.py (not a library, part of this project).
from quant_fc.data.reader import get_engine


# WHAT: The value stored in every row's provider column.
# WHY:  Marks where the data came from, and forms half of the primary key
#       so a second data source can't collide with API-Football's IDs.
PROVIDER = "API-Football"

# WHAT: A container that collects table definitions.
# HOW:  Tables created with it register themselves in this object, which
#       can then create them all in the database with create_all().
# USES: MetaData (sqlalchemy).
metadata = MetaData()

# WHAT: The definition of the fixtures table, as Python.
# HOW:  One Column per field, with its PostgreSQL type. (provider,
#       fixture_id) together form the primary key, which is what makes the
#       duplicate check possible. This matches the table we already created
#       by hand, so it changes nothing about the existing data.
# WHY:  A single source of truth: the loader takes its column list from
#       here, so adding a column means editing one place.
# USES: Table and Column (sqlalchemy).
fixtures_table = Table(
    "fixtures",
    metadata,
    Column("provider", Text, primary_key=True, server_default=PROVIDER),
    Column("fixture_id", Integer, primary_key=True),
    Column("fixture_referee", Text),
    Column("fixture_timezone", Text),
    Column("fixture_date", DateTime(timezone=True), nullable=False),
    Column("fixture_timestamp", BigInteger),
    Column("fixture_periods_first", BigInteger),
    Column("fixture_periods_second", BigInteger),
    Column("fixture_venue_id", Integer),
    Column("fixture_venue_name", Text),
    Column("fixture_venue_city", Text),
    Column("fixture_status_long", Text),
    Column("fixture_status_short", Text),
    Column("fixture_status_elapsed", SmallInteger),
    Column("fixture_status_extra", SmallInteger),
    Column("league_id", Integer),
    Column("league_name", Text),
    Column("league_country", Text),
    Column("league_season", SmallInteger),
    Column("league_round", Text),
    Column("league_standings", Boolean),
    Column("teams_home_id", Integer),
    Column("teams_home_name", Text),
    Column("teams_home_winner", Boolean),
    Column("teams_away_id", Integer),
    Column("teams_away_name", Text),
    Column("teams_away_winner", Boolean),
    Column("goals_home", SmallInteger),
    Column("goals_away", SmallInteger),
    Column("score_halftime_home", SmallInteger),
    Column("score_halftime_away", SmallInteger),
    Column("score_fulltime_home", SmallInteger),
    Column("score_fulltime_away", SmallInteger),
    Column("ingested_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
)

# WHAT: The columns whose values come from the API file.
# HOW:  Every column in the table except provider (we set it ourselves) and
#       ingested_at (the database fills it in).
# WHY:  This list drives the flattening step: it decides which API fields
#       we keep, so fields we don't store are ignored automatically.
DATA_COLUMNS = [
    c.name for c in fixtures_table.columns if c.name not in ("provider", "ingested_at")
]


def flatten_fixtures(raw):
    # WHAT: Turn the raw API dictionary into a tidy DataFrame, one row per
    #       match, with exactly the columns the table expects.
    # HOW:  json_normalize() flattens nested fields into dotted column names
    #       (teams.home.name), which we rewrite with underscores
    #       (teams_home_name) to match the table. We then keep only the
    #       columns in DATA_COLUMNS.
    # WHY:  This is the one place that knows how the API's shape maps onto
    #       our table. If a column we expect is missing, we fail with a
    #       clear message instead of loading incomplete data.
    # USES: pandas.
    df = pd.json_normalize(raw["response"])
    df.columns = df.columns.str.replace(".", "_", regex=False)

    missing = [c for c in DATA_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Raw file is missing expected columns: {missing}")

    df = df[DATA_COLUMNS].copy()

    # Dates arrive as text; make them proper timezone-aware timestamps.
    df["fixture_date"] = pd.to_datetime(df["fixture_date"], utc=True)

    # Stoppage time arrives as decimals (3.0) only because pandas can't hold
    # gaps in a whole-number column. Int64 (capital I) can hold gaps, so the
    # values go to the database as whole numbers.
    df["fixture_status_extra"] = df["fixture_status_extra"].astype("Int64")

    # Turn every kind of "missing" (NaN, NA) into None, which the database
    # stores as NULL.
    df = df.astype(object).where(df.notna(), None)

    df["provider"] = PROVIDER
    return df


def to_records(df):
    # WHAT: Convert the DataFrame into a list of dictionaries, one per row.
    # HOW:  to_dict(orient="records") does the conversion. We then turn
    #       pandas' Timestamp into a standard Python datetime.
    # WHY:  SQLAlchemy inserts a list of dictionaries in one batch, and
    #       plain Python types are the safest thing to hand to the driver.
    # USES: pandas DataFrame.to_dict().
    records = df.to_dict(orient="records")
    for record in records:
        record["fixture_date"] = record["fixture_date"].to_pydatetime()
    return records


def upsert_fixtures(engine, records):
    # WHAT: Write the records to the fixtures table, replacing any row whose
    #       (provider, fixture_id) already exists.
    # HOW:  insert() builds an INSERT, and on_conflict_do_update() says
    #       "if the primary key already exists, overwrite these columns with
    #       the new values" (excluded refers to the row we tried to insert).
    #       engine.begin() opens a transaction that commits if everything
    #       worked and rolls back if anything failed.
    # WHY:  Re-running the loader never creates duplicates, corrected data
    #       replaces old data, and a failure part-way leaves the table
    #       exactly as it was. Note ingested_at is not updated, so it keeps
    #       meaning "when this row was first loaded".
    # USES: insert (sqlalchemy PostgreSQL dialect), engine from reader.py.
    stmt = insert(fixtures_table)
    stmt = stmt.on_conflict_do_update(
        index_elements=["provider", "fixture_id"],
        set_={c: stmt.excluded[c] for c in DATA_COLUMNS if c != "fixture_id"},
    )

    with engine.begin() as conn:
        conn.execute(stmt, records)

    return len(records)


def load_fixtures_file(path, engine=None):
    # WHAT: Load one raw fixtures file into the database. Returns the number
    #       of rows written.
    # HOW:  Read the file, flatten, sanity-check, make sure the table
    #       exists, then upsert.
    # WHY:  This is the function other code calls. The engine can be passed
    #       in (handy for tests) but defaults to the shared one.
    # USES: json and pathlib (Python built-ins), plus the functions above.
    engine = engine or get_engine()

    with open(Path(path), encoding="utf-8") as f:
        raw = json.load(f)

    if not raw.get("response"):
        raise ValueError(f"No fixtures found in {path}")

    df = flatten_fixtures(raw)

    # Two rows with the same key in one batch would make the upsert fail, so
    # check up front and fail with a clearer message.
    if df["fixture_id"].duplicated().any():
        raise ValueError(f"Duplicate fixture IDs inside {path}")

    # Creates the table only if it doesn't already exist, so it leaves your
    # existing fixtures table and its data alone.
    metadata.create_all(engine)

    return upsert_fixtures(engine, to_records(df))