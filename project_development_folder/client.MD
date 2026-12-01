# client.py: future improvements

## Supporting modules we might add

### 1. Rate limiter / request counter (high value) | STATUS: NOT STARTED
- WHAT: Counts requests made and stops us before we exceed the daily limit.
- WHY: config.py has `daily_limit = 100` but nothing uses it. A loop in the
  ingestion module could burn through the free allowance without warning.
- NOTE: API-Football may also report remaining requests in its response
  headers. Worth checking the real header names before building this.

### 2. Retry with backoff | STATUS: NOT STARTED
- WHAT: Automatically retries a failed call after a short, growing wait.
- WHY: Temporary failures (timeouts, 429 too many requests, 5xx server
  errors) often succeed on a second try. Right now one blip kills the run.
- CAUTION: Retries cost requests, so it should work together with the
  request counter, and should never retry errors that won't fix themselves
  (e.g. bad key, blocked season).

### 3. Logging | STATUS: NOT STARTED
- WHAT: Writes a record of each call (endpoint, params, status, time)
  using Python's built-in `logging` module.
- WHY: Lets us see what the project did and when, instead of relying on
  print statements. Never log the API key.

### 4. Custom exceptions (exceptions.py) | STATUS: NOT STARTED
- WHAT: Our own error types, e.g. `APIPlanError`, `APIRateLimitError`.
- WHY: Right now everything is a plain RuntimeError, so calling code can't
  tell "blocked season" from "no internet" without reading the message.

### 5. Endpoint wrappers (endpoints.py) | STATUS: NOT STARTED
- WHAT: Small functions like `fetch_fixtures(client, league_id, season)`
  that sit on top of the client.
- WHY: The client stays generic ("make a call"), and the endpoint-specific
  knowledge (which params, which checks) lives in one place. This is
  likely part of the ingestion module.

### 6. Raw response saving | STATUS: NOT STARTED
- WHAT: Saves each raw JSON response to data/raw/ with a consistent name.
- WHY: Keeps the original record so everything downstream can be rebuilt
  without spending API calls. Likely part of ingestion, not the client.

### 7. Tests with a fake client | STATUS: NOT STARTED
- WHAT: A stand-in client that returns canned responses.
- WHY: Lets us test ingestion and parsing logic without using real
  requests. Works best if functions take the client as an argument.

## Improvements to client.py itself 

### A. Context manager support (`with` statement) | STATUS: DONE
Add two small methods to the class:

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()

Then scripts can do:

    with APIFootballClient() as client:
        response = client.get("fixtures", params={...})

- WHY: Closing happens automatically, even if the code crashes, so we no
  longer need to write try/finally in every script.

### B. Check the API's own `errors` field inside get() | STATUS: NOT STARTED
- WHAT: After `response.json()`, raise an error if `errors` is non-empty.
- WHY: API-Football often returns HTTP 200 even when a request failed
  (e.g. the free-plan season block), so raise_for_status() lets it
  through. Doing the check once in the client means every script gets it
  for free instead of repeating `if response.get("errors")`.

### C. Fix the invalid-JSON except block | STATUS: NOT STARTED
- WHAT: In recent versions of requests, a JSON parse error is also a
  RequestException, so the earlier except block may catch it first and the
  ValueError block may rarely run.
- FIX: Move the ValueError handling above the RequestException catch-all,
  or check the behaviour with a deliberate bad response.

### D. Make timeout and daily limit configurable from .env | STATUS: NOT STARTED
- WHAT: Read `timeout` and `daily_limit` in config.py from environment
  variables, with the current values as defaults.
- WHY: Upgrading to a paid plan (7,500/day) shouldn't require editing code.

### E. Hide the API key when printing | STATUS: NOT STARTED
- WHAT: Stop the key showing up if the config or auth object is printed.
- HOW: In the dataclass, mark the field with `field(repr=False)`, and
  define a safe `__repr__` in the authentication class.
- WHY: Prevents the key leaking into logs or pasted output.

## Suggested order | STATUS: NOT STARTED
1. B (errors check) and A (`with`): small, immediate payoff
2. Request counter (1)
3. Endpoint wrappers (5) and raw saving (6), built as part of ingestion
4. Retry (2), logging (3), custom exceptions (4)
5. C, D, E and tests when we lock the module in