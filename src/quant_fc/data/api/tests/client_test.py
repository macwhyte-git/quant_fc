
from src.quant_fc.data.api.client import APIFootballClient


def test_api_status():

    client = APIFootballClient()

    try:
        result = client.get("status")

        assert "response" in result
        assert "errors" in result

#        print("API client working successfully!")
        print(result)

    finally:
        client.close()


if __name__ == "__main__":
    test_api_status()
