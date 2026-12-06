from quant_fc.data.ingestion.fixtures import raw_fixtures_path
from quant_fc.data.ingestion.fixtures_loader import load_fixtures_file

LEAGUE_ID = 40
SEASONS = [2022, 2023, 2024]

for season in SEASONS:
    path = raw_fixtures_path(LEAGUE_ID, season)
    n = load_fixtures_file(path)
    print(f"Season {season}: {n} rows written from {path.name}")