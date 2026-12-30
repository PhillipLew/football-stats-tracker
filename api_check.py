import requests

url = "https://api.openligadb.de/getmatchdata/bl1/2026/1"
response = requests.get(url, timeout=10)

print("Status: ", response.status_code)
data = response.json()
print("Anzahl Spiele: ", len(data))
if data:
    print(data[7]["team1"]["teamName"], "vs", data[7]["team2"]["teamName"])
