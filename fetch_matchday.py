import argparse

import requests


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Fetch matchday results from openLigaDB."
    )
    parser.add_argument(
        "--league", default="bl1", help="League shortcut (default: bl1)"
    )
    parser.add_argument(
        "--season", type=int, default=2026, help="Season year (default: 2026)"
    )
    parser.add_argument(
        "--matchday", type=int, default=1, help="Matchday number (default: 1)"
    )

    args = parser.parse_args()
    url = f"https://api.openligadb.de/getmatchdata/{args.league}/{args.season}/{args.matchday}"
    response = requests.get(url, timeout=10)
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


if __name__ == "__main__":
    main()
