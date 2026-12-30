import requests

URL = "https://api.openligadb.de/getmatchdata/bl1/2026/1"
response = requests.get(URL, timeout=10)
response.raise_for_status()

matches = response.json()
matches.sort(key=lambda m: m["matchDateTime"])
for match in matches:
    home = match["team1"]["teamName"]
    away = match["team2"]["teamName"]
    results = match.get("matchResults", [])
    score = (
        f"{results[-1]['pointsTeam1']}:{results[-1]['pointsTeam2']}"
        if results
        else "-:-"
    )
    print(f"{home} vs {away} ({score})")
