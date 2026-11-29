Build these for client.py to import as modules

API client modules
Module	Responsibility	Status
config.py	Load and validate API configuration	Complete
authentication.py	Handle API authentication headers	Complete
client.py	Main API client; coordinates the other modules	Working
transport.py	Handle HTTP communication, responses and network errors	To create
exceptions.py	Define custom API exceptions	To create
rate_limiter.py	Control request frequency and enforce limits	To create
usage.py	Track API request usage and remaining daily quota	To create
tests/	Unit and integration tests for the modules	In progress