"""
API-Football client module

WHAT:
    A small wrapper class that sends requests to the API-Football service
    and hands back the response as a Python dictionary (parsed JSON).

HOW:
    It loads the API settings (base URL, API key, timeout) from config.py,
    builds the authentication headers using authentication.py, and opens one
    requests.Session that is reused for every call. The get() method builds
    the full URL, sends the request, and converts failures into clear
    RuntimeError messages.

WHY:
    So the rest of the project never has to deal with URLs, keys, headers or
    error handling. Any script can just do client.get("fixtures", params={...}).
    Keeping this in one place means that if the API changes, or we swap
    providers, we only have to fix it here.

DEPENDENCIES:
    Third-party (installed with pip):
        - requests: the library that makes HTTP calls. Provides Session,
          the exception classes, and the response object (.json(),
          .raise_for_status()).
    Our own modules (inside this project):
        - quant_fc.data.api.config: provides load_api_config()
        - quant_fc.data.api.authentication: provides APIFootballAuthentication
    Built into Python (nothing to install):
        - f-strings, classes, try/except, RuntimeError
"""

# USES: requests (third-party, pip install requests)
import requests

# USES: our own module config.py (not a library, part of this project)
from quant_fc.data.api.config import load_api_config

# USES: our own module authentication.py (not a library, part of this project)
from quant_fc.data.api.authentication import APIFootballAuthentication


class APIFootballClient:
    # WHAT: The client object that all API calls go through.
    # HOW:  Creating one (client = APIFootballClient()) runs __init__ below,
    #       which sets up the settings, authentication and connection.
    # WHY:  Wrapping everything in a class means the setup happens once and
    #       the settings stay attached to the client, instead of being
    #       passed around in every call.
    # USES: Python's built-in class feature (no dependency).

    def __init__(self):

        # WHAT: Load the API settings (base URL, API key, timeout).
        # HOW:  load_api_config() lives in config.py and reads the values
        #       from the project's configuration (e.g. the .env file).
        # WHY:  Keeps secrets and settings out of this file, so the key is
        #       never hardcoded and can't be accidentally committed to git.
        # USES: our own config.py module.
        self.config = load_api_config()

        # WHAT: Copy the settings we use most onto the client as attributes.
        # HOW:  Plain attribute assignment from the config object.
        # WHY:  Shorter to use later (self.base_url instead of
        #       self.config.base_url) and makes it clear which settings the
        #       client actually depends on.
        # USES: nothing external, just Python attributes.
        self.base_url = self.config.base_url
        self.api_key = self.config.api_key
        self.timeout = self.config.timeout

        # WHAT: Create the authentication helper for API-Football.
        # HOW:  Pass the API key to APIFootballAuthentication (from
        #       authentication.py), which knows how to turn a key into the
        #       headers the API expects.
        # WHY:  Separates "how we prove who we are" from "how we make
        #       requests". If the authentication method changes, only
        #       authentication.py has to change.
        # USES: our own authentication.py module.
        self.authentication = APIFootballAuthentication(self.api_key)

        # WHAT: Open a requests Session, a reusable connection to the API.
        # HOW:  requests.Session() keeps the underlying connection open and
        #       remembers settings (like headers) between calls.
        # WHY:  Faster than opening a fresh connection for every request,
        #       and lets us set the headers once rather than on every call.
        #       (A bare requests.get() would create and discard a temporary
        #       session on every call.)
        # USES: requests.Session (third-party library: requests).
        self.session = requests.Session()

        # WHAT: Attach the authentication headers to the session.
        # HOW:  get_headers() returns a dictionary of headers (including the
        #       API key), and session.headers.update() merges it into the
        #       session's defaults.
        # WHY:  Every request made through this session is now
        #       authenticated automatically, so get() doesn't have to
        #       think about keys.
        # USES: session.headers (requests library) and get_headers()
        #       (our own authentication.py).
        self.session.headers.update(
            self.authentication.get_headers()
        )

    def get(self, endpoint, params=None):
        # WHAT: Send a GET request to one API endpoint (e.g. "fixtures",
        #       "teams", "leagues") and return the response as a dictionary.
        # HOW:  Takes the endpoint name and an optional dictionary of query
        #       parameters (e.g. {"league": 40, "season": 2024}).
        # WHY:  This is the single door through which every API call passes,
        #       so timeouts, headers and error handling are consistent
        #       everywhere.
        # USES: Python built-ins only for the method itself; the request
        #       inside uses the requests library.

        # WHAT: Build the full URL for the request.
        # HOW:  Joins the base URL and the endpoint with a "/". lstrip("/")
        #       removes any leading slash from the endpoint, so "fixtures"
        #       and "/fixtures" both work and we never end up with "//".
        # WHY:  Prevents hard-to-spot bugs from a stray or missing slash.
        # USES: Python built-ins: an f-string and the str.lstrip() method.
        url = f"{self.base_url}/{endpoint.lstrip('/')}"

        # WHAT: Wrap the request in try/except so failures are caught.
        # HOW:  Any exception raised inside the try block jumps to the
        #       matching except block below.
        # WHY:  Network calls can fail in many ways (no internet, slow
        #       server, bad key). We want clear messages, not raw tracebacks
        #       from deep inside the requests library.
        # USES: Python's built-in try/except.
        try:
            # WHAT: Actually send the request.
            # HOW:  session.get() sends an HTTP GET with our headers.
            #       params becomes the query string (?league=40&season=2024),
            #       and timeout stops us waiting forever for a reply.
            # WHY:  Using the session means authentication is automatic, and
            #       the timeout stops the script hanging if the server
            #       doesn't respond.
            # USES: Session.get() (requests library). Returns a requests
            #       Response object.
            response = self.session.get(
                url,
                params=params,
                timeout=self.timeout
            )

            # WHAT: Turn bad HTTP status codes into exceptions.
            # HOW:  raise_for_status() does nothing for success codes (200),
            #       but raises an HTTPError for 4xx and 5xx codes (e.g. 401
            #       bad key, 429 too many requests, 500 server error).
            # WHY:  Without this, a failed request would quietly return an
            #       error page and we'd only notice when parsing it broke.
            # USES: Response.raise_for_status() (requests library).
            response.raise_for_status()

            # WHAT: Convert the response body into a Python dictionary.
            # HOW:  response.json() parses the JSON text the API sent back.
            # WHY:  Dictionaries are what the rest of the project works
            #       with (saving to file, flattening into pandas).
            # USES: Response.json() (requests library), which uses Python's
            #       built-in json parsing internally.
            return response.json()

        # WHAT: Handle the request taking too long.
        # HOW:  Catches the Timeout exception raised when the server doesn't
        #       reply within self.timeout seconds.
        # WHY:  Gives a plain-English message instead of a long traceback.
        #       This one is listed first because Timeout is a more specific
        #       kind of RequestException, and Python uses the first match.
        # USES: requests.exceptions.Timeout (requests library); RuntimeError
        #       is a Python built-in.
        except requests.exceptions.Timeout:
            raise RuntimeError("API request timed out.")

        # WHAT: Handle the server replying with an error status code.
        # HOW:  Catches the HTTPError raised by raise_for_status() and
        #       includes the original error text in our message.
        #       "from error" keeps the original exception attached.
        # WHY:  The message tells us what went wrong (e.g. 401 or 429), and
        #       the chained error keeps full detail for debugging.
        # USES: requests.exceptions.HTTPError (requests library); RuntimeError
        #       and "raise ... from" are Python built-ins.
        except requests.exceptions.HTTPError as error:
            raise RuntimeError(
                f"API returned an HTTP error: {error}"
            ) from error

        # WHAT: Catch-all for any other network problem (no internet,
        #       DNS failure, connection refused, and so on).
        # HOW:  RequestException is the parent of all requests errors, so it
        #       comes after the specific ones above; otherwise it would
        #       swallow them first.
        # WHY:  Makes sure every network failure ends up as the same type of
        #       error (RuntimeError) that calling code can handle.
        # USES: requests.exceptions.RequestException (requests library).
        except requests.exceptions.RequestException as error:
            raise RuntimeError(
                f"API request failed: {error}"
            ) from error

        # WHAT: Handle a reply that isn't valid JSON.
        # HOW:  response.json() raises a ValueError-type error when the body
        #       can't be parsed. Note: in recent versions of requests that
        #       error is also a RequestException, so the block above may
        #       catch it first and this one may rarely run.
        # WHY:  Gives a clear message when the API sends back something
        #       unexpected (like an HTML error page) instead of data.
        # USES: ValueError (Python built-in).
        except ValueError as error:
            raise RuntimeError(
                "API returned an invalid JSON response."
            ) from error

    def __enter__(self):
        # WHAT: Runs when a "with" block starts, and hands back the client.
        # HOW:  Python calls this automatically at the top of
        #       "with APIFootballClient() as client:". Whatever it returns
        #       is what "client" becomes, so we return the object itself.
        # WHY:  This is the half of the context manager protocol that
        #       makes the "with ... as client" line work.
        # USES: Python's built-in context manager protocol (no dependency).
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        # WHAT: Runs when the "with" block ends, and closes the client.
        # HOW:  Python calls this automatically when the block finishes,
        #       whether it finished normally or crashed. The three
        #       arguments describe the error if there was one (all None if
        #       not). We don't need them, but Python always passes them, so
        #       they have to be listed.
        # WHY:  Guarantees close() runs, so the session is always released.
        #       It replaces the try/finally we currently write in every
        #       script. Returning nothing (None) means any error is not
        #       swallowed: it still reaches you, just after the cleanup.
        # USES: Python's built-in context manager protocol; calls our own
        #       close() method, which uses requests' Session.close().
        self.close()

    def close(self):
        # WHAT: Shut down the session and release its connection.
        # HOW:  Calls session.close(), which closes the open connections.
        # WHY:  Good housekeeping. It's why our scripts call client.close()
        #       in a finally block, so the connection is released even if
        #       something fails halfway through.
        # USES: Session.close() (requests library).
        self.session.close()