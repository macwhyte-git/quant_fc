import os
from functools import lru_cache

from dotenv import find_dotenv, load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

load_dotenv(find_dotenv())


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    """Create the database engine once and reuse it everywhere."""
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL not found. Check your .env file.")
    return create_engine(database_url)