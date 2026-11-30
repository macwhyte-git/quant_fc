import pandas as pd
from sqlalchemy import text

from quant_fc.data.reader import get_engine

engine = get_engine()
df = pd.read_sql(text("SELECT * FROM fixtures"), engine)
print(df.head)