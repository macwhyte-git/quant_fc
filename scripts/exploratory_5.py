import json
from pathlib import Path

import pandas as pd

path = Path("data/raw/fixtures/league_40_season_2024_FT.json")

with open(path, encoding="utf-8") as f:
    raw = json.load(f)

df = pd.json_normalize(raw["response"])

# prints all columns

#print(df.columns.tolist())

# prints columns as single list
#for col in df.columns:
#    print(col)

# Understand the first few rows
# print(df.head())

# investigate a single event
#print(df.iloc[0])

# SHows the data types of the columns

df.info()