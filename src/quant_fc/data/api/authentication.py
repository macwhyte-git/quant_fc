"""
API-Football authentication module

WHAT:
    A tiny helper class that takes the API key and produces the HTTP header
    that proves to API-Football who we are.

HOW:
    The class stores the key when it is created (and refuses to be created
    without one). Its get_headers() method returns a dictionary with the key
    under the header name that API-Football expects, "x-apisports-key".

WHY:
    To keep "how we authenticate" separate from "how we make requests". The
    client doesn't need to know what the header is called or how the key is
    sent, it just asks for the headers. If the provider changes its
    authentication method, or we add another provider, only this file needs
    to change.

DEPENDENCIES:
    Third-party (installed with pip):
        - none
    Built into Python (nothing to install):
        - classes, dictionaries, ValueError
    Our own modules:
        - none (this file imports nothing from the project)
"""


class APIFootballAuthentication:
    # WHAT: Holds the API key and knows how to turn it into request headers.
    # HOW:  Created with the key (APIFootballAuthentication(api_key)). The
    #       client calls get_headers() once and attaches the result to its
    #       session.
    # WHY:  Wrapping this in a class gives authentication its own home, and
    #       means a different provider could get its own class with the same
    #       get_headers() method without the client changing.
    # USES: Python's built-in class feature (no dependency).

    def __init__(self, api_key):

        # WHAT: Refuse to create the object if there is no API key.
        # HOW:  "not api_key" is True when the value is None or an empty
        #       string, and we raise a ValueError with a clear message.
        # WHY:  A missing key would cause every request to be rejected by
        #       the API. Failing here, at the source, gives a clearer
        #       message than a rejected request later. (config.py also
        #       checks for a key, so this is a second safety net in case
        #       this class is ever used on its own.)
        # USES: ValueError (Python built-in).
        if not api_key:
            raise ValueError("API key is missing.")

        # WHAT: Store the key on the object.
        # HOW:  Plain attribute assignment, so get_headers() can read it
        #       later through self.
        # WHY:  The key is needed each time headers are built, and storing
        #       it on the object means it doesn't have to be passed in again.
        # USES: nothing external, just a Python attribute.
        self.api_key = api_key

    def get_headers(self):
        # WHAT: Return the HTTP headers that authenticate a request.
        # HOW:  Builds and returns a dictionary with one entry: the header
        #       name "x-apisports-key" mapped to our key. The requests
        #       library (used in client.py) sends every entry of this
        #       dictionary as a header on each call.
        # WHY:  "x-apisports-key" is the header name API-Football looks for
        #       when you connect to it directly. Keeping the name here in
        #       one place means we never type it anywhere else.
        # USES: a plain Python dictionary (no dependency). The dictionary is
        #       consumed by client.py, where session.headers.update() hands
        #       it to the requests library.
        return {
            "x-apisports-key": self.api_key
        }