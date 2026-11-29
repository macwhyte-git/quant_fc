
import requests

from quant_fc.data.api.config import load_api_config
from quant_fc.data.api.authentication import APIFootballAuthentication


class APIFootballClient:

    def __init__(self):

        self.config = load_api_config()

        self.base_url = self.config.base_url
        self.api_key = self.config.api_key
        self.timeout = self.config.timeout

        self.authentication = APIFootballAuthentication(self.api_key)

        self.session = requests.Session()

        self.session.headers.update(
            self.authentication.get_headers()
        )

    def get(self, endpoint, params=None):

        url = f"{self.base_url}/{endpoint.lstrip('/')}"

        try:
            response = self.session.get(
                url,
                params=params,
                timeout=self.timeout
            )

            response.raise_for_status()

            return response.json()

        except requests.exceptions.Timeout:
            raise RuntimeError("API request timed out.")

        except requests.exceptions.HTTPError as error:
            raise RuntimeError(
                f"API returned an HTTP error: {error}"
            ) from error

        except requests.exceptions.RequestException as error:
            raise RuntimeError(
                f"API request failed: {error}"
            ) from error

        except ValueError as error:
            raise RuntimeError(
                "API returned an invalid JSON response."
            ) from error

    def close(self):
        self.session.close()
