from quant_fc.data.api.client import APIFootballClient

with APIFootballClient() as client:
    response = client.get("leagues", params={"id": 40})
    print(response["results"])

print("with block finished")