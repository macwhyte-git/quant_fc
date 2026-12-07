"""
Silver build

WHAT:
    Drops and recreates the silver schema in PostgreSQL, then runs every
    .sql file in the sql/ folder next to this file, in filename order.
    Returns the list of files that were applied.

HOW:
    DROP SCHEMA ... CASCADE removes the old silver tables, CREATE SCHEMA
    makes a fresh empty one, and each SQL file (one statement each) is
    executed in turn. All of it happens inside a single database
    transaction. PostgreSQL can roll back structural changes as well as
    data changes, so if any file fails, the whole build is undone and the
    previous silver layer stays exactly as it was.

WHY:
    Silver is derived entirely from bronze, so rebuilding it from scratch
    is safe, and it guarantees silver matches bronze as of right now. The
    numeric file prefixes (01_, 02_, ...) set the order, so each table is
    defined before it is loaded, and silver.matches is loaded before
    silver.team_matches reads from it.
    CAUTION: this deletes everything in the silver schema. Anything that
    cannot be rebuilt from the SQL files must not live there.

DEPENDENCIES:
    Third-party (installed with pip):
        - sqlalchemy: text() marks a string as raw SQL so it can be run.
          Also provides the engine and transaction handling that
          reader.py sets up.
        - psycopg (v3): the driver that actually talks to PostgreSQL.
          Not imported here. SQLAlchemy loads it behind the scenes.
    Our own modules:
        - quant_fc.data.reader: provides get_engine(), the shared database
          connection
    Built into Python (nothing to install):
        - pathlib: finding and reading the SQL files
"""

# USES: pathlib (Python built-in) for locating and reading the SQL files.
from pathlib import Path

# USES: sqlalchemy (third-party, pip install sqlalchemy).
from sqlalchemy import text

# USES: our own module reader.py (not a library, part of this project).
from quant_fc.data.reader import get_engine


# WHAT: The folder that holds the SQL files.
# HOW:  __file__ is the location of this file. .resolve() turns it into a
#       full path, .parent is the folder it sits in (silver/), and
#       / "sql" points at the sql/ folder inside that.
# WHY:  Building the path from this file's own location means it works
#       wherever Python is run from. A plain relative path like "sql"
#       would depend on the folder the script was launched in.
# USES: pathlib (Python built-in).
SQL_DIR = Path(__file__).resolve().parent / "sql"


def build_silver(engine=None):
    # WHAT: Rebuild the whole silver layer from the bronze tables.
    # HOW:  Collects the SQL files, then runs the drop, the create and
    #       every file inside one transaction. The engine can be passed in
    #       (handy for tests) but defaults to the shared one.
    # WHY:  This is the single function other code calls to refresh silver,
    #       so the steps and their order live in one place.
    # USES: get_engine() from our own reader.py.
    engine = engine or get_engine()

    # WHAT: Find the SQL files and put them in order.
    # HOW:  glob("*.sql") lists every file ending in .sql in the folder,
    #       and sorted() puts them in filename order. Because the names
    #       start with two-digit numbers, that is the order we want.
    #       Raising an error when none are found stops a wrong folder
    #       path from silently building an empty silver schema.
    # WHY:  The order is the whole point: a table has to exist before it
    #       can be filled, and matches has to be filled before
    #       team_matches is built from it.
    # USES: pathlib (Python built-in).
    sql_files = sorted(SQL_DIR.glob("*.sql"))
    if not sql_files:
        raise FileNotFoundError(f"No .sql files found in {SQL_DIR}")

    applied = []

    # WHAT: Open a transaction that covers the whole rebuild.
    # HOW:  engine.begin() opens a connection and starts a transaction. If
    #       the block finishes normally it commits, and if any statement
    #       raises an error it rolls back everything done inside the
    #       block, including the drop.
    # WHY:  A failure halfway through must not leave silver half-built or
    #       missing. With this, the worst case is that nothing changes.
    # USES: engine.begin() (sqlalchemy).
    with engine.begin() as conn:

        # WHAT: Remove the old silver schema and everything in it.
        # HOW:  DROP SCHEMA IF EXISTS silver CASCADE deletes the schema,
        #       and CASCADE also deletes the tables inside. IF EXISTS
        #       makes it safe on the very first run, when there is nothing
        #       to drop.
        # WHY:  Starting from a clean slate means silver can never contain
        #       leftovers from an older version of the SQL.
        # USES: text() (sqlalchemy) to mark the string as SQL.
        conn.execute(text("DROP SCHEMA IF EXISTS silver CASCADE"))

        # WHAT: Create a fresh, empty silver schema.
        # HOW:  A schema is a named folder for tables inside a database.
        #       The SQL files create tables as silver.matches and so on,
        #       so the schema has to exist first.
        # WHY:  Keeps silver separate from the bronze tables, which live in
        #       the default public schema.
        # USES: text() (sqlalchemy).
        conn.execute(text("CREATE SCHEMA silver"))

        # WHAT: Run each SQL file in order.
        # HOW:  read_text() loads the file's contents as a string and
        #       text() wraps it as raw SQL for the database to run. Each
        #       file holds exactly one statement.
        # WHY:  The SQL files are the real definition of silver. This
        #       loop only runs them, so changing a rule means editing a
        #       SQL file, not this code.
        # USES: pathlib's read_text (Python built-in), text() (sqlalchemy).
        for sql_file in sql_files:
            conn.execute(text(sql_file.read_text(encoding="utf-8")))
            applied.append(sql_file.name)

    # WHAT: Report which files were applied.
    # HOW:  Printed after the transaction block, so it only runs if
    #       everything committed.
    # WHY:  If a file fails, the error stops the script before reaching
    #       here, so we never print "Applied" for work that was rolled
    #       back.
    for name in applied:
        print(f"Applied {name}")

    return applied