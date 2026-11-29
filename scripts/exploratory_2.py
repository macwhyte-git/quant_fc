import json
from pathlib import Path

from quant_fc.data.api.client import APIFootballClient

CHAMPIONSHIP_ID = 40   # API-Football's league ID for the EFL Championship
SEASON = 2024          # API-Football labels a season by its start year: 2025 = 2025/26

RAW_DIR = Path("data/raw/fixtures")
RAW_DIR.mkdir(parents=True, exist_ok=True)

client = APIFootballClient()

try:
    response = client.get(
        "fixtures",
        params={
            "league": CHAMPIONSHIP_ID,
            "season": SEASON,
            "status": "FT",   # finished matches only
        },
    )

    # API-Football often returns HTTP 200 even when the request failed,
    # so check the "errors" field (empty list/dict means OK)
    if response.get("errors"):
        raise RuntimeError(f"API returned errors: {response['errors']}")

    out_path = RAW_DIR / f"league_{CHAMPIONSHIP_ID}_season_{SEASON}_FT.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(response, f, indent=2)

    print(f"Saved {response['results']} fixtures to {out_path}")

finally:
    client.close()