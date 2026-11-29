#import pandas as pd

import json

from quant_fc.data.api.client import APIFootballClient


# Create the API client
client = APIFootballClient()

try:
    # Request Southampton's team information
    response = client.get(
        "teams",
        params={
            "search": "Southampton"
        }
    )

    # Print the returned JSON in a readable format
    print(json.dumps(response, indent=4))

finally:
    # Close the API session
    client.close()
