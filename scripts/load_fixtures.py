import json
import os
from pathlib import Path

import pandas as pd
import psycopg2
from dotenv import load_dotenv
from psycopg2.extras import execute_values

# Project root = one folder up from /scripts, so paths work from anywhere
PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

DATABASE_URL = os.environ.get("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL not found. Check your .env file.")

PROVIDER = "API-Football"
JSON_PATH = PROJECT_ROOT / "data" / "raw" / "fixtures" / "league_40_season_2024_FT.json"

# Columns from the API that we are not storing
DROP_COLS = [
    "league.logo", "league.flag",
    "teams.home.logo", "teams.away.logo",
    "score.extratime.home", "score.extratime.away",
    "score.penalty.home", "score.penalty.away",
]

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS fixtures (
    provider                TEXT        NOT NULL DEFAULT 'API-Football',
    fixture_id              INTEGER     NOT NULL,
    fixture_referee         TEXT,
    fixture_timezone        TEXT,
    fixture_date            TIMESTAMPTZ NOT NULL,
    fixture_timestamp       BIGINT,
    fixture_periods_first   BIGINT,
    fixture_periods_second  BIGINT,
    fixture_venue_id        INTEGER,
    fixture_venue_name      TEXT,
    fixture_venue_city      TEXT,
    fixture_status_long     TEXT,
    fixture_status_short    TEXT,
    fixture_status_elapsed  SMALLINT,
    fixture_status_extra    SMALLINT,
    league_id               INTEGER,
    league_name             TEXT,
    league_country          TEXT,
    league_season           SMALLINT,
    league_round            TEXT,
    league_standings        BOOLEAN,
    teams_home_id           INTEGER,
    teams_home_name         TEXT,
    teams_home_winner       BOOLEAN,
    teams_away_id           INTEGER,
    teams_away_name         TEXT,
    teams_away_winner       BOOLEAN,
    goals_home              SMALLINT,
    goals_away              SMALLINT,
    score_halftime_home     SMALLINT,
    score_halftime_away     SMALLINT,
    score_fulltime_home     SMALLINT,
    score_fulltime_away     SMALLINT,
    ingested_at             TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (provider, fixture_id)
);
"""

# 1. Load and flatten the JSON
with open(JSON_PATH, encoding="utf-8") as f:
    raw = json.load(f)

df = pd.json_normalize(raw["response"])
df = df.drop(columns=DROP_COLS)
df.columns = df.columns.str.replace(".", "_", regex=False)

# 2. Tidy types and add the custom column
df["fixture_date"] = pd.to_datetime(df["fixture_date"], utc=True)
df["provider"] = PROVIDER

# 3. Turn NaN/NA into None so Postgres stores them as NULL
df = df.astype(object).where(df.notna(), None)

cols = list(df.columns)
rows = list(df.itertuples(index=False, name=None))

# 4. Insert (upsert, so re-running won't create duplicates)
update_cols = [c for c in cols if c not in ("provider", "fixture_id")]
insert_sql = f"""
    INSERT INTO fixtures ({", ".join(cols)})
    VALUES %s
    ON CONFLICT (provider, fixture_id) DO UPDATE SET
    {", ".join(f"{c} = EXCLUDED.{c}" for c in update_cols)}
"""

# conn = psycopg2.connect(DATABASE_URL)
conn = psycopg2.connect(DATABASE_URL.replace("postgresql+psycopg2://", "postgresql://"))

try:
    with conn, conn.cursor() as cur:
        cur.execute(CREATE_TABLE_SQL)
        execute_values(cur, insert_sql, rows)
    print(f"Loaded {len(rows)} rows into fixtures")
finally:
    conn.close()