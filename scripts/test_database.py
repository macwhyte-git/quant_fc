import os

import pandas as pd
import psycopg2
from dotenv import load_dotenv

load_dotenv()
conn = psycopg2.connect(os.environ["DATABASE_URL"])

df = pd.read_sql("SELECT * FROM fixtures LIMIT 5;", conn)
print(df)

conn.close()