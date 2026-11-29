
import os
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

API_KEY = os.getenv("API_FOOTBALL_KEY")
BASE_URL = os.getenv("API_FOOTBALL_BASE_URL")


def test_api_connection():

    # Check credentials
    if not API_KEY:
        raise ValueError("API key missing from .env file")

    if not BASE_URL:
        raise ValueError("API base URL missing from .env file")

    # API endpoint
    url = f"{BASE_URL}/status"

    # Authentication header
    headers = {
        "x-apisports-key": API_KEY
    }

    try:
        response = requests.get(
            url,
            headers=headers,
            timeout=30
        )

        response.raise_for_status()

        result = response.json()

        print("\nSuccessfully connected to API-Football!")
        print("\nAPI response:")
        print(result)

    except requests.exceptions.RequestException as error:
        print(f"\nAPI connection failed: {error}")


if __name__ == "__main__":
    test_api_connection()
