import json

from quant_fc.data.api.client import APIFootballClient

client = APIFootballClient()

try:
    response = client.get(
        "leagues",
        params={"id": 40}
    )

    if response.get("errors"):
        raise RuntimeError(f"API returned errors: {response['errors']}")

    print(json.dumps(response, indent=4))

finally:
    client.close()