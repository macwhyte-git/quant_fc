
from src.quant_fc.data.api.config import load_api_config


def test_api_config():

    config = load_api_config()

    print("Provider:", config.provider)
    print("Base URL:", config.base_url)
    print("Timeout:", config.timeout)
    print("Daily limit:", config.daily_limit)

    assert config.provider == "api_football"
    assert config.base_url
    assert config.api_key
    assert config.timeout == 30
    assert config.daily_limit == 100

    print("\nConfiguration loaded successfully!")


if __name__ == "__main__":
    test_api_config()
