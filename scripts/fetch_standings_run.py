from quant_fc.data.api.client import APIFootballClient
from quant_fc.data.ingestion.standings import fetch_and_save_standings

LEAGUE_ID = 40
SEASONS = [2022, 2023, 2024]

requests_made = 0

with APIFootballClient() as client:
    for season in SEASONS:
        path, used = fetch_and_save_standings(client, LEAGUE_ID, season)
        requests_made += used
        print(f"Season {season}: {'fetched' if used else 'already on disk'} -> {path.name}")

print(f"Requests used this run: {requests_made}")