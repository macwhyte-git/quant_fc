"""
Fixtures ingestion: fetch from API-Football and save the raw JSON

WHAT:
    Fetches finished fixtures for one league and season from API-Football
    and saves the untouched response as a JSON file under data/raw/. If the
    file already exists, it skips the API call and reuses the file.

HOW:
    Three small functions, each with one job:
        - raw_fixtures_path(): works out where the file should live
        - fetch_fixtures():    makes the API call and checks for errors
        - fetch_and_save_fixtures(): ties them together, with the
          skip-if-exists and refresh logic
    The client is passed in from outside, so this module never opens or
    closes the connection itself.

WHY:
    Requests are the scarcest resource on the free plan (100 a day). Saving
    the raw response means we can reload or re-process the data any number
    of times without spending another request, and the file's existence
    doubles as the record of "we've already fetched this".

DEPENDENCIES:
    Third-party (installed with pip):
        - none
    Our own modules:
        - none imported here. We receive an APIFootballClient from the
          caller and only call its get() method.
    Built into Python (nothing to install):
        - json: writing the response to a file
        - pathlib: building file paths
"""

# USES: json (Python built-in) for writing the response to disk.
import json

# USES: pathlib (Python built-in) for building and checking file paths.
from pathlib import Path


# WHAT: Find the project root folder, so the data/raw path is always the
#       same wherever a script is run from.
# HOW:  __file__ is this file's location. .resolve() makes it a full path,
#       and .parents[4] climbs four folders up:
#       ingestion -> data -> quant_fc -> src -> project root.
# WHY:  Relative paths depend on where you run Python from. Anchoring to
#       this file avoids that. If this file ever moves to a different depth,
#       the number 4 must change.
# USES: pathlib (Python built-in).
PROJECT_ROOT = Path(__file__).resolve().parents[4]

# WHAT: The folder where raw fixtures files are kept.
# HOW:  Follows the agreed convention data/raw/<dataset>/<provider>/.
# WHY:  The provider folder means a second data source later can't collide
#       with API-Football's files.
RAW_FIXTURES_DIR = PROJECT_ROOT / "data" / "raw" / "fixtures" / "api_football"


def raw_fixtures_path(league_id, season, status="FT"):
    # WHAT: Work out the file path for one fixtures download.
    # HOW:  Builds a name from the three things that identify the download
    #       (league, season, status), e.g. league_40_season_2024_FT.json.
    # WHY:  The name alone tells you what is inside, and the same inputs
    #       always give the same path, which is what makes "does the file
    #       exist?" a reliable way to know we have already fetched it.
    # USES: pathlib (Python built-in).
    return RAW_FIXTURES_DIR / f"league_{league_id}_season_{season}_{status}.json"


def fetch_fixtures(client, league_id, season, status="FT"):
    # WHAT: Ask the API for fixtures and return the response unchanged.
    # HOW:  Calls client.get() with the league, season and status. The API
    #       often replies with HTTP 200 even when the request failed (for
    #       example a season your plan can't access), so we check the
    #       response's own "errors" field and raise if it isn't empty.
    # WHY:  Stops a failed response from being saved as if it were data.
    #       The response is returned untouched, because flattening and
    #       renaming belong to the loader, not here.
    # USES: client.get() from our own client.py (which uses requests).
    response = client.get(
        "fixtures",
        params={"league": league_id, "season": season, "status": status},
    )

    if response.get("errors"):
        raise RuntimeError(
            f"League {league_id}, season {season}: "
            f"API returned errors: {response['errors']}"
        )

    return response


def fetch_and_save_fixtures(client, league_id, season, status="FT", refresh=False):
    # WHAT: Make sure the raw file for this league and season exists on
    #       disk, fetching it only if needed. Returns (path, requests_made).
    # HOW:  If the file exists and refresh is False, do nothing and report
    #       0 requests. Otherwise fetch, then write to a temporary file and
    #       rename it into place.
    # WHY:  Skipping saves requests. Writing to a temporary file first means
    #       a crash halfway through can never leave a half-written file
    #       behind that a later run would mistake for a complete download.
    # USES: json and pathlib (Python built-ins).
    path = raw_fixtures_path(league_id, season, status)

    if path.exists() and not refresh:
        return path, 0

    response = fetch_fixtures(client, league_id, season, status)

    path.parent.mkdir(parents=True, exist_ok=True)

    temp_path = path.with_suffix(".json.tmp")
    with open(temp_path, "w", encoding="utf-8") as f:
        json.dump(response, f, indent=2)
    temp_path.replace(path)

    return path, 1