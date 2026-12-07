# quant_fc: ingestion pipeline architecture

Status: fixtures and standings pipelines are BUILT and VERIFIED in their
current (duplicated) form. The shared core (common.py) is DESIGNED but NOT
YET ADOPTED. Work was paused here to move on to modelling.

## Project context

- Home learning project: a football Poisson model, using the free
  API-Football plan (100 requests/day, seasons 2022-2024 only).
- Stack: Python, requests, pandas, SQLAlchemy, psycopg (v3), PostgreSQL.
- Layout: src/quant_fc/... (editable install), scripts/ for run scripts,
  data/raw/ for raw JSON. Credentials in .env (DATABASE_URL, API settings).
- Code style: every module has a header and every chunk has
  what / how / why comments, with dependencies called out
  (third-party vs our own vs built-in).

## The three base stages

1. API client and calls
2. Ingestion and storage
3. Read back

### 1. Client (done, commented, locked in)

src/quant_fc/data/api/
- client.py: APIFootballClient. A requests.Session with auth headers;
  get(endpoint, params) returns parsed JSON. Supports `with`:
      with APIFootballClient() as client:
          response = client.get("fixtures", params={...})
- config.py: load_api_config() -> frozen APIConfig dataclass
  (provider, base_url, api_key, timeout=30, daily_limit=100).
- authentication.py: builds the "x-apisports-key" header.
- Known gap: client does not check the API's own "errors" field (the API
  returns HTTP 200 on failures such as a blocked season). The ingestion
  layer does that check instead.

### 3. Read back (done, commented)

src/quant_fc/data/reader.py
- get_engine(): cached SQLAlchemy engine built from DATABASE_URL, with the
  driver forced to postgresql+psycopg. Usage:
      df = pd.read_sql(text("SELECT ..."), get_engine())
- Reading only. No query helpers by design.

### 2. Ingestion and storage (built; shared core proposed)

Pipeline per dataset:

    API  ->  raw JSON file  ->  flatten  ->  upsert into Postgres table
    (fetch)    (save raw)       (loader)      (replace on duplicate key)

Why keep raw files: requests are the scarcest resource. Files let us
re-process for free, and "file exists" is the skip-if-fetched check.

## Conventions (agreed)

- Raw files: data/raw/<dataset>/<provider>/<descriptive name>.json
  e.g. data/raw/fixtures/api_football/league_40_season_2024_FT.json
  Name encodes what identifies the download (league, season, status).
- Re-run behaviour: skip the API call if the file exists; a refresh flag
  re-fetches and overwrites. Finished seasons never need refreshing;
  anything in progress does.
- Fetch returns the raw response UNCHANGED after the "errors" check.
  Flattening/renaming belongs to the loader.
- Files are written to a .tmp file then renamed, so a crash never leaves a
  half-written file that a later run would trust.
- Load always UPSERTS: a row with an existing key is replaced, not
  duplicated. Whole batch in one transaction (all or nothing).
- Every table has a provider column ('API-Football') as part of the key,
  so another data source can't collide.
- ingested_at = when the row was FIRST loaded (database default, never
  updated). An updated_at column was discussed and deliberately deferred.
- Each run prints how many requests it used (fetch returns 0 or 1).
- Column names avoid SQL reserved words (group -> group_name,
  update -> api_updated_at, all -> overall).

## Current files (built and working)

src/quant_fc/data/ingestion/
- fixtures.py: raw_fixtures_path, fetch_fixtures, fetch_and_save_fixtures
- fixtures_loader.py: fixtures_table (defined in Python), flatten_fixtures
  (pandas json_normalize), upsert_fixtures, load_fixtures_file
- standings.py: same shape as fixtures.py
- standings_loader.py: standings_table, hand-written flatten (league and
  season copied from the league block onto every team row; loops over all
  groups), upsert_standings, load_standings_file
scripts/
- fetch_fixtures_run.py, load_fixtures_run.py
- fetch_standings_run.py, load_standings_run.py
(scripts/load_fixtures.py is the old one-off loader: redundant, delete it,
which also removes the only use of psycopg2-binary.)

Tables:
- fixtures: PK (provider, fixture_id); ~34 columns from the API response
  (logos and empty extra-time/penalty columns dropped).
- standings: PK (provider, league_id, season, team_id, group_name);
  overall_/home_/away_ x played, win, draw, lose, goals_for, goals_against.

## Proposed shared core (NOT YET ADOPTED)

Observation: fixtures and standings contain identical plumbing, copied.
Plan: write it once in src/quant_fc/data/ingestion/common.py.

common.py would hold:
- PROJECT_ROOT (parents[4] from this file), PROVIDER, PROVIDER_FOLDER,
  RAW_DIR, and one shared MetaData
- raw_path(dataset, name) -> data/raw/<dataset>/api_football/<name>.json
- fetch_and_save(client, endpoint, params, path, refresh=False)
    skip-if-exists, client.get, "errors" check, atomic save;
    returns (path, requests_made). Pagination loop to be added here when
    the players dataset is built.
- read_raw(path): load JSON, fail clearly if "response" is empty
- ensure_tables(engine): metadata.create_all (creates missing tables only;
  never alters an existing one; only knows tables whose modules are imported)
- upsert(engine, table, records, key_columns): duplicate-key check on the
  batch, INSERT ... ON CONFLICT DO UPDATE on all non-key columns taken from
  the records themselves, one transaction

Stays dataset-specific (each dataset's own files):
- endpoint, params, file naming
- table definition and key columns
- the flatten step
- dataset-specific validation

Resulting shape:

    ingestion/
      common.py             shared plumbing
      fixtures.py           params + file name, calls common
      standings.py          params + file name, calls common
      fixtures_loader.py    table + flatten, calls common
      standings_loader.py   table + flatten, calls common

Public function names and signatures stay the same, so run scripts do not
change.

## Migration plan and verification

Move one file at a time. After each, re-run and check:

1. Fetch scripts report "already on disk" and
   "Requests used this run: 0" (files exist, skip logic unchanged).
2. Load scripts run without error.
3. Row counts in pgAdmin are exactly:
   - fixtures by league_season: 2022 = 556, 2023 = 557, 2024 = 556
   - standings by season: 24 / 24 / 24
4. Run each load twice: counts must not change (proves no duplicates).
5. Cross-check query (fixtures regular season vs standings: played, goals
   for, goals against per team) returns ZERO rows.

## Known quirks and decisions

- status=FT means "finished in normal time", not "every finished match".
  Playoff games decided in extra time or on penalties (AET/PEN) are missing
  (2022 Final missing; 2024 has 3 of 4 semi-final matches). All 552
  regular-season matches per season are present (confirmed by the
  standings cross-check). Fetch with status=FT-AET-PEN if ever needed.
- Fixtures count 556/557 per season = 552 regular + playoff matches.
  Exclude playoffs (league_round not like 'Regular Season%') when modelling.
- Free plan blocks seasons 2025 and 2026 (error appears in the response's
  "errors" field with HTTP 200). Last available season is 2024.
- create_all never alters existing tables: schema changes need ALTER TABLE
  (or a migration tool such as Alembic, later).
- Upsert row counts printed are "rows sent", not "rows changed".
- Fixtures duplicates policy: replace (upsert). Chosen deliberately.

## Next datasets and open improvements

- Players: paginated, so pagination goes inside fetch_and_save; will test
  whether the shared core is general enough.
- Per-fixture endpoints (match statistics) cost one request per match:
  needs a fan-out loop reading IDs from Postgres and a real request counter.
- Deferred: updated_at with change detection, request counter / rate
  limiter, retry with backoff, logging, custom exceptions, errors check
  inside client.get(), configurable timeout/daily_limit from .env, hiding
  the API key in repr. (See the client improvements markdown.)