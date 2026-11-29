import json
from pathlib import Path

import pandas as pd

LEAGUE_ID = 40
SEASON = 2024

path = Path(f"data/raw/fixtures/league_{LEAGUE_ID}_season_{SEASON}_FT.json")

with open(path, encoding="utf-8") as f:
    raw = json.load(f)

# Flatten nested JSON: one row per match, columns named like "teams.home.name"
df_raw = pd.json_normalize(raw["response"])

print("Shape:", df_raw.shape)
print("\nAll columns:")
for col in df_raw.columns:
    print(" ", col)

# Narrow to the columns relevant to a Poisson model
cols = {
    "fixture.id": "fixture_id",
    "fixture.date": "date",
    "fixture.status.short": "status",
    "league.round": "round",
    "teams.home.id": "home_id",
    "teams.home.name": "home_team",
    "teams.away.id": "away_id",
    "teams.away.name": "away_team",
    "goals.home": "home_goals",
    "goals.away": "away_goals",
    "score.halftime.home": "ht_home_goals",
    "score.halftime.away": "ht_away_goals",
}
df = df_raw[list(cols)].rename(columns=cols)
df["date"] = pd.to_datetime(df["date"], utc=True)
df = df.sort_values("date").reset_index(drop=True)

print("\nFirst rows:")
print(df.head(10).to_string())

print("\nDtypes and missing values:")
print(pd.concat([df.dtypes.rename("dtype"), df.isna().sum().rename("n_missing")], axis=1))

print("\nSanity checks:")
print("Matches:", len(df))
print("Unique fixture IDs:", df["fixture_id"].nunique())
print("Teams:", df["home_team"].nunique())
print("Statuses:", df["status"].unique())
print("Date range:", df["date"].min().date(), "to", df["date"].max().date())

print("\nGoal summary:")
print(df[["home_goals", "away_goals"]].agg(["mean", "var"]))
print("\nHome goals distribution:")
print(df["home_goals"].value_counts().sort_index())
print("\nAway goals distribution:")
print(df["away_goals"].value_counts().sort_index())