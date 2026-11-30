# f-strings and triple quotes

## f-strings: put Python values inside a string

The `f` before the quotes lets you use `{}` to insert variables:

    team = "Southampton"
    goals = 2
    print(f"{team} scored {goals} goals")
    # Southampton scored 2 goals

Without the `f`, the curly braces print literally.

## Triple quotes: strings over multiple lines

Normal quotes must stay on one line. Triple quotes `"""` can span many,
which is handy for SQL:

    query = """
        SELECT teams_home_name, goals_home
        FROM fixtures
        WHERE league_season = 2024
    """

## Together: f"""..."""

A multi-line string with values slotted in. In load_fixtures.py we used it
to build the column list automatically:

    insert_sql = f"""
        INSERT INTO fixtures ({", ".join(cols)})
        VALUES %s
    """

## Safety rule for SQL

Use f-strings for things you control (column names from your own code).
Do NOT use them to insert values, especially anything from outside your code.

    # Risky
    query = f"SELECT * FROM fixtures WHERE league_season = {season}"

    # Safer: use a :placeholder and pass the value separately
    pd.read_sql(
        text("SELECT * FROM fixtures WHERE league_season = :season"),
        engine,
        params={"season": season},
    )

This prevents SQL injection (someone sneaking their own SQL into your query).