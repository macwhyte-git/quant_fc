
## Module to abstract the connections

- Uses sqlalchemy
- Uses psycopy
- pulls private details from dotenv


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

## Example use case

import pandas as pd
from sqlalchemy import text

from quant_fc.data.reader import get_engine

engine = get_engine()
df = pd.read_sql(text("SELECT * FROM fixtures"), engine)
print(df.shape)


# Why psycopg2 isn't in reader.py

psycopg2 is the "translator" that actually talks to PostgreSQL.
SQLAlchemy is the "manager" that uses it behind the scenes.

Because our DATABASE_URL starts with `postgresql://`, SQLAlchemy loads
psycopg2 automatically, so we never import it ourselves.

It still has to be installed, or the connection fails with:
`ModuleNotFoundError: No module named 'psycopg2'`

Install: `python -m pip install psycopg2-binary`

Note: "psycopg" (no 2) is a newer driver. We aren't using it.