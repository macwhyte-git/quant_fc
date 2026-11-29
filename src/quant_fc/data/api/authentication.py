
class APIFootballAuthentication:

    def __init__(self, api_key):

        if not api_key:
            raise ValueError("API key is missing.")

        self.api_key = api_key

    def get_headers(self):

        return {
            "x-apisports-key": self.api_key
        }
