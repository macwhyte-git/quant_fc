from quant_fc.data.ingestion.standings import raw_standings_path
from quant_fc.data.ingestion.standings_loader import load_standings_file

LEAGUE_ID = 40
SEASONS = [2022, 2023, 2024]

for season in SEASONS:
    path = raw_standings_path(LEAGUE_ID, season)
    n = load_standings_file(path)
    print(f"Season {season}: {n} rows written from {path.name}")