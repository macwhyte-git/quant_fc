"""
Standings ingestion: fetch from API-Football and save the raw JSON

WHAT:
    Fetches the league table for one league and season from API-Football
    and saves the untouched response as a JSON file under data/raw/. If the
    file already exists, it skips the API call and reuses the file.

HOW:
    The same three-function shape as fixtures.py:
        - raw_standings_path(): works out where the file should live
        - fetch_standings():    makes the API call and checks for errors
        - fetch_and_save_standings(): skip-if-exists, fetch, atomic save
    The client is passed in from outside.

WHY:
    Standings are the second dataset in the pipeline. Writing this as a
    near copy of fixtures.py is deliberate: once both exist, the parts that
    are identical show us what belongs in a shared core.

DEPENDENCIES:
    Third-party (installed with pip):
        - none
    Our own modules:
        - none imported here (the caller passes in an APIFootballClient)
    Built into Python (nothing to install):
        - json, pathlib
"""

# USES: json and pathlib (Python built-ins).
import json
from pathlib import Path

# WHAT: Project root, found by climbing four folders up from this file.
# WHY:  Same trick as fixtures.py. This duplication is one of the things the
#       later shared core should remove.
PROJECT_ROOT = Path(__file__).resolve().parents[4]
RAW_STANDINGS_DIR = PROJECT_ROOT / "data" / "raw" / "standings" / "api_football"


def raw_standings_path(league_id, season):
    # WHAT: Work out the file path for one standings download.
    # HOW:  The league and season identify it. There is no status filter for
    #       standings, so the name is shorter than the fixtures one.
    # WHY:  Same inputs always give the same path, so "does the file exist?"
    #       reliably means "have we already fetched this?".
    return RAW_STANDINGS_DIR / f"league_{league_id}_season_{season}.json"


def fetch_standings(client, league_id, season):
    # WHAT: Ask the API for the league table and return it unchanged.
    # HOW:  client.get() with the league and season, then check the
    #       response's own "errors" field (the API can return HTTP 200 for a
    #       failed request, such as a season your plan can't access).
    # WHY:  Stops a failed response being saved as if it were data.
    # USES: client.get() from our own client.py.
    response = client.get(
        "standings",
        params={"league": league_id, "season": season},
    )

    if response.get("errors"):
        raise RuntimeError(
            f"League {league_id}, season {season}: "
            f"API returned errors: {response['errors']}"
        )

    return response


def fetch_and_save_standings(client, league_id, season, refresh=False):
    # WHAT: Make sure the raw standings file exists, fetching only if needed.
    #       Returns (path, requests_made).
    # HOW:  Skip if the file exists and refresh is False. Otherwise fetch,
    #       write to a temporary file, then rename it into place.
    # WHY:  Skipping saves requests, and the temporary file means a crash
    #       can't leave a half-written file that a later run would trust.
    path = raw_standings_path(league_id, season)

    if path.exists() and not refresh:
        return path, 0

    response = fetch_standings(client, league_id, season)

    path.parent.mkdir(parents=True, exist_ok=True)

    temp_path = path.with_suffix(".json.tmp")
    with open(temp_path, "w", encoding="utf-8") as f:
        json.dump(response, f, indent=2)
    temp_path.replace(path)

    return path, 1