"""
Guide: how to use reader.py to read from PostgreSQL

WHAT:
    A short guide script that shows how to read from our PostgreSQL database
    using the reader module, and three different ways of writing the same
    kind of SQL in Python: a single string, a string split across lines,
    and a triple-quoted string.

HOW:
    get_engine() from reader.py gives us the shared database connection.
    Each query is written as SQL text, wrapped in text(), and passed to
    pandas' read_sql() together with the engine. pandas runs the query and
    returns the result as a DataFrame.

WHY:
    To show the pattern every script follows when it needs data: get the
    engine, write SQL, call read_sql. Showing the three ways to write the
    SQL string makes it clear which one to reach for as queries get longer.
    The first reads the whole table to confirm the data landed, and the
    other two count the rows as a quick sanity check (we expect 556).

DEPENDENCIES:
    Third-party (installed with pip):
        - pandas: provides read_sql(), which runs a query and returns a
          DataFrame.
        - sqlalchemy: provides text(), which marks a string as raw SQL.
    Our own modules:
        - quant_fc.data.reader: provides get_engine(), the shared database
          connection. Behind the scenes it also relies on python-dotenv
          (to read DATABASE_URL from .env) and psycopg (the driver that
          talks to PostgreSQL), but this script doesn't import them.
    Built into Python (nothing to install):
        - string literals, triple-quoted strings, variables, print()
"""

# USES: pandas (third-party, pip install pandas).
import pandas as pd

# USES: sqlalchemy (third-party, pip install sqlalchemy).
from sqlalchemy import text

# USES: our own module reader.py (not a library, part of this project).
from quant_fc.data.reader import get_engine

# A single SQL string

# WHAT: Get the shared database connection, then read the whole fixtures
#       table into a DataFrame using a one-line SQL string.
# HOW:  get_engine() reads DATABASE_URL from .env and builds the engine on
#       first call (every later call returns the same cached one). text()
#       marks the string as SQL, and pd.read_sql() sends it through the
#       engine and turns the returned rows into a table called df. pandas
#       opens and closes the connection from the engine's pool itself, so
#       there is nothing to close. The engine doesn't actually connect
#       until the query runs.
# WHY:  This is the simplest pattern and the one to use for short queries.
#       Reading the full table also confirms the data is in the database.
# USES: our own reader.py, text (sqlalchemy) and read_sql (pandas).
engine = get_engine()
df = pd.read_sql(text("SELECT * FROM fixtures"), engine)

# WHAT: Look at the first five rows.
# HOW:  df.head() returns the first five rows, and print() shows them.
# WHY:  A quick check that the columns and values look right.
# USES: pandas DataFrame method and print() (Python built-in).
print(df.head())

# Method 2 - across multiple lines

# WHAT: Count the rows in the table, with the SQL split across two lines.
# HOW:  Two string literals sit next to each other, and Python joins
#       adjacent strings into one. The backslash at the end of the first
#       line is a line continuation, though it isn't actually needed here,
#       because the brackets already let the code run onto the next line.
#       Note that there is no space between the two parts, so the SQL that
#       reaches the database is "SELECT COUNT(*)FROM fixtures". PostgreSQL
#       accepts it because the closing bracket acts as a separator, but it
#       is easy to get wrong with other queries. Ending the first string
#       with a space ("SELECT COUNT(*) ") is the safe habit.
# WHY:  Shows how to break a long query up across lines. It works, but the
#       risk of a missing space is why method 3 is usually nicer.
# USES: text (sqlalchemy) and read_sql (pandas). The adjacent-string
#       joining is Python built-in.
df2 = pd.read_sql(
    text(
        "SELECT COUNT(*)" \
        "FROM fixtures"
        )
    ,engine      
    )

# WHAT: Print the count result.
# HOW:  The result is a one-row, one-column DataFrame, so print() shows a
#       small table with a column labelled "count" and the number below.
# WHY:  To see the answer: 556 if the load worked.
# USES: print() (Python built-in).
print(df2)

# Method 3 - triple quotation marks

# WHAT: Run the same count, with the SQL written inside triple quotes.
# HOW:  Triple quotes let a string run across as many lines as you like,
#       and the line breaks and indentation are kept as part of the string.
#       Postgres treats the line breaks as ordinary whitespace, so the
#       query runs as written.
# WHY:  This is the method to prefer for anything longer than a line or
#       two. The SQL reads like SQL, there are no backslashes or joined
#       strings to get wrong, and spaces between keywords come for free.
# USES: text (sqlalchemy) and read_sql (pandas). The triple-quoted string
#       is Python built-in.
df3 = pd.read_sql(
    text(
        """
        SELECT COUNT(*)
        FROM fixtures
        """
    )
,engine
)

# WHAT: Print the second count result.
# HOW:  Same as before: a one-cell DataFrame holding the row count.
# WHY:  Both counts should print the same number, which shows that all
#       three ways of writing the SQL do the same job.
# USES: print() (Python built-in).
print(df3)