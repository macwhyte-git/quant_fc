import os
from functools import lru_cache

from dotenv import find_dotenv, load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine, make_url

# override=True means the .env file wins over any stale variable
# left over in your PowerShell session
load_dotenv(find_dotenv(), override=True)


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    """Create the database engine once and reuse it everywhere."""
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL not found. Check your .env file.")

    # Force the psycopg (v3) driver, whatever the URL in .env says
    url = make_url(database_url).set(drivername="postgresql+psycopg")
    return create_engine(url)