"""
Database reader module

WHAT:
    Provides one function, get_engine(), that returns a ready-to-use
    connection to our PostgreSQL database. Any script can import it and pass
    the engine to pandas to read tables like "fixtures".

HOW:
    It loads the .env file, reads the DATABASE_URL setting, switches the
    URL to use the psycopg (v3) driver, and builds a SQLAlchemy engine from
    it. The result is cached, so the engine is built once and every later
    call returns the same one.

WHY:
    So no script ever has to deal with passwords, connection strings or
    drivers. They just call get_engine(). Keeping this in one place means
    that if the database, the driver or the credentials change, we fix it
    here and every script keeps working.

DEPENDENCIES:
    Third-party (installed with pip):
        - sqlalchemy: builds the engine, which manages connections to the
          database. Provides create_engine, Engine and make_url.
        - python-dotenv: reads the .env file. Provides load_dotenv and
          find_dotenv. (Installed as "python-dotenv", imported as "dotenv".)
        - psycopg (v3): the driver that actually talks to PostgreSQL.
          Installed with: pip install "psycopg[binary]". We never import it
          here, SQLAlchemy loads it for us because of the driver name we
          set below, but it must be installed or the first connection
          will fail.
    Built into Python (nothing to install):
        - os: reads environment variables
        - functools: provides lru_cache for caching
    Our own modules:
        - none (this file imports nothing from the project)
"""

# USES: os (Python built-in) for reading environment variables.
import os

# USES: functools (Python built-in) for the lru_cache caching decorator.
from functools import lru_cache

# USES: python-dotenv (third-party, pip install python-dotenv).
from dotenv import find_dotenv, load_dotenv

# USES: sqlalchemy (third-party, pip install sqlalchemy). create_engine
#       builds the engine that manages database connections.
from sqlalchemy import create_engine

# USES: sqlalchemy (third-party). Engine is the type of object
#       create_engine returns (used here for the type hint), and make_url
#       turns a connection string into an object we can safely modify.
from sqlalchemy.engine import Engine, make_url


# WHAT: Load the .env file into the environment when this module is imported.
# HOW:  find_dotenv() searches upward from this file's folder until it finds
#       a file called .env, and load_dotenv() copies each KEY=value line
#       into the environment. override=True means the .env file wins over
#       any variable already set in your terminal session.
# WHY:  Keeps the database password out of the code. override=True was added
#       because an old DATABASE_URL left in a PowerShell session would
#       otherwise silently beat the .env file, which caused confusing
#       connection errors earlier in this project.
# USES: find_dotenv and load_dotenv (python-dotenv library).
# override=True means the .env file wins over any stale variable
# left over in your PowerShell session
load_dotenv(find_dotenv(), override=True)


# WHAT: Cache the result of get_engine() so it is only built once.
# HOW:  lru_cache remembers the return value of the function. The first call
#       runs the function body, and every later call skips it and returns
#       the saved engine. maxsize=1 is enough because the function takes no
#       arguments, so there is only ever one result to remember.
# WHY:  An engine manages a pool of database connections, so it's meant to
#       be created once and shared. Building a new one in every script call
#       would waste time and throw away that pool.
# USES: lru_cache (functools, Python built-in).
@lru_cache(maxsize=1)
def get_engine() -> Engine:
    # WHAT: Return the shared database engine, creating it on first use.
    # HOW:  Reads DATABASE_URL, checks it exists, forces the driver name,
    #       and builds the engine. The "-> Engine" is a type hint telling
    #       readers (and editors) what the function returns.
    # WHY:  This is the single place the project connects to the database.
    # USES: Python built-ins for the function itself; the engine comes from
    #       sqlalchemy.
    """Create the database engine once and reuse it everywhere."""

    # WHAT: Read the connection string from the environment.
    # HOW:  os.environ.get("DATABASE_URL") returns the value, or None if it
    #       isn't set. The value was placed there by load_dotenv() above.
    # WHY:  The URL contains the username, password, host, port and database
    #       name, so it belongs in .env and not in the code.
    # USES: os.environ (Python built-in).
    database_url = os.environ.get("DATABASE_URL")

    # WHAT: Stop immediately if DATABASE_URL is missing.
    # HOW:  "not database_url" is True for None or an empty string, and we
    #       raise a RuntimeError with a message that says what to check.
    # WHY:  A clear message here is much easier to debug than a confusing
    #       connection error from deeper inside SQLAlchemy.
    # USES: RuntimeError (Python built-in).
    if not database_url:
        raise RuntimeError("DATABASE_URL not found. Check your .env file.")

    # WHAT: Make sure SQLAlchemy uses the psycopg (v3) driver.
    # HOW:  make_url() parses the connection string into a URL object, and
    #       .set(drivername="postgresql+psycopg") swaps the driver part
    #       (the bit before "://") without touching the user, password,
    #       host, port or database name.
    # WHY:  A plain "postgresql://" URL made SQLAlchemy pick a driver we
    #       hadn't installed. Setting it here means the code works whether
    #       .env says "postgresql://" or "postgresql+psycopg://". Note that
    #       load_fixtures.py talks to psycopg2 directly and needs the plain
    #       "postgresql://" form, which is why we fix the driver here
    #       rather than in .env.
    # USES: make_url (sqlalchemy). The driver named here, psycopg, is a
    #       separate third-party package that SQLAlchemy loads behind the
    #       scenes.
    # Force the psycopg (v3) driver, whatever the URL in .env says
    url = make_url(database_url).set(drivername="postgresql+psycopg")

    # WHAT: Build and return the engine.
    # HOW:  create_engine() takes the URL and returns an Engine. It does not
    #       connect straight away: it connects the first time a query is run
    #       and then keeps connections in a pool for reuse.
    # WHY:  The engine is the object pandas needs, e.g.
    #       pd.read_sql(text("SELECT ..."), engine). pandas opens and closes
    #       connections from the pool for you, so scripts have nothing to
    #       close.
    # USES: create_engine (sqlalchemy).
    return create_engine(url)