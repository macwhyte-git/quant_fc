
from src.quant_fc.data.api.config import load_api_config
from src.quant_fc.data.api.authentication import APIFootballAuthentication


def test_authentication():

    config = load_api_config()

    authentication = APIFootballAuthentication(config.api_key)

    headers = authentication.get_headers()

    assert "x-apisports-key" in headers
    assert headers["x-apisports-key"] == config.api_key

    print("Authentication headers generated successfully!")
    print("Header name:", "x-apisports-key")
    print("API key present:", bool(headers["x-apisports-key"]))


if __name__ == "__main__":
    test_authentication()
