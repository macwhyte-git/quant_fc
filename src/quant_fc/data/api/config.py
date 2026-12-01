"""
API configuration module

WHAT:
    Reads the API settings (provider name, base URL, API key) from the
    environment and packages them into one read-only configuration object,
    along with two defaults (timeout and daily request limit).

HOW:
    load_dotenv() copies the values from the project's .env file into the
    process's environment variables. load_api_config() then reads them with
    os.getenv(), checks that the essential ones exist, and returns an
    APIConfig dataclass holding everything.

WHY:
    So secrets like the API key live in the .env file instead of the code
    (and stay out of git), and so every other module gets its settings from
    one place. client.py never reads the environment itself, it just asks
    this module for a config object. If a setting is missing, we fail early
    with a clear message instead of getting a confusing error later.

DEPENDENCIES:
    Third-party (installed with pip):
        - python-dotenv: provides load_dotenv(), which reads the .env file.
          (Installed as "python-dotenv", imported as "dotenv".)
    Built into Python (nothing to install):
        - os: reads environment variables (os.getenv)
        - dataclasses: provides the @dataclass decorator
    Our own modules:
        - none (this file is a leaf: other modules import it, it imports
          nothing from the project)
"""

# USES: os (Python built-in) for reading environment variables.
import os

# USES: dataclasses (Python built-in) for the @dataclass decorator.
from dataclasses import dataclass

# USES: python-dotenv (third-party, pip install python-dotenv).
from dotenv import load_dotenv


# WHAT: Load the .env file into the environment when this module is imported.
# HOW:  load_dotenv() searches upward from this file's folder for a file
#       called .env and copies each KEY=value line into the environment,
#       where os.getenv() can find it. By default it does not overwrite a
#       variable that is already set in your terminal session.
# WHY:  Keeps secrets out of the code. Running it at import time means any
#       script that imports this module gets the settings loaded without
#       having to remember to call it.
# USES: load_dotenv() (python-dotenv library).
load_dotenv()


# WHAT: A simple container that holds all the API settings together.
# HOW:  @dataclass automatically writes the __init__ method for us from the
#       fields listed below. frozen=True makes the object read-only after it
#       is created. timeout and daily_limit have default values, so they
#       don't have to be supplied when creating one.
# WHY:  One tidy object is easier to pass around than loose variables, and
#       freezing it stops any part of the project from changing a setting
#       by accident halfway through a run. Typed fields also document what
#       each setting is.
# USES: @dataclass (Python built-in, dataclasses module).
@dataclass(frozen=True)
class APIConfig:
    # Which data provider we are using (a label, e.g. "api_football").
    provider: str
    # The root web address every endpoint is added onto.
    base_url: str
    # The secret key that identifies us to the API.
    api_key: str
    # Seconds to wait for a reply before giving up (default: 30).
    timeout: int = 30
    # How many requests the free plan allows per day (default: 100).
    daily_limit: int = 100


def load_api_config() -> APIConfig:
    # WHAT: Build and return a validated APIConfig from the environment.
    # HOW:  Reads three environment variables, checks the two that are
    #       essential, and passes everything into APIConfig.
    # WHY:  This is the single place where the project's API settings are
    #       assembled and checked. The "-> APIConfig" part is a type hint
    #       that tells readers (and editors) what the function returns.
    # USES: Python built-ins only (the type hint is plain Python).

    # WHAT: Read the three settings from the environment.
    # HOW:  os.getenv("NAME") returns the value of that variable, or None if
    #       it isn't set. For API_PROVIDER we pass a second argument,
    #       "api_football", which is used as the default when it's missing.
    # WHY:  The provider has a sensible default so it's optional, whereas
    #       the URL and key have no safe default and must be supplied.
    # USES: os.getenv (Python built-in). The values were put there earlier
    #       by load_dotenv() (python-dotenv).
    provider = os.getenv("API_PROVIDER", "api_football")
    base_url = os.getenv("API_FOOTBALL_BASE_URL")
    api_key = os.getenv("API_FOOTBALL_KEY")

    # WHAT: Stop immediately if the base URL is missing.
    # HOW:  "not base_url" is True when the value is None or an empty
    #       string, and we raise a ValueError with a clear message.
    # WHY:  Failing here, with a message naming the problem, is far easier
    #       to debug than a confusing network error later on.
    # USES: ValueError (Python built-in).
    if not base_url:
        raise ValueError("API base URL is missing.")

    # WHAT: Stop immediately if the API key is missing.
    # HOW:  Same check as above, applied to the key.
    # WHY:  Without a key every request would be rejected, so it's better
    #       to catch it before sending anything.
    # USES: ValueError (Python built-in).
    if not api_key:
        raise ValueError("API key is missing.")

    # WHAT: Create and return the finished configuration object.
    # HOW:  Passes the values into APIConfig by name. base_url.rstrip("/")
    #       removes any trailing slash. timeout and daily_limit are not
    #       passed, so they take the defaults from the class (30 and 100).
    # WHY:  Stripping the trailing slash means it doesn't matter whether
    #       the .env value ends in "/" or not. client.py adds its own "/"
    #       between the base URL and the endpoint, so this prevents a
    #       double slash in the final URL.
    # USES: APIConfig (defined above in this file); str.rstrip() is a
    #       Python built-in.
    return APIConfig(
        provider=provider,
        base_url=base_url.rstrip("/"),
        api_key=api_key,
    )