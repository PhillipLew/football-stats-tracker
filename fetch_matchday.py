import argparse

import requests

import db


def main() -> None:
    """lädt einen Spieltag von OpenLigaDB, gibt ihn aus und speichert ihn in SQLite"""
    # CLI-Parameter definieren, damit Liga, Saison und Spieltag flexibel wählbar sind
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
    # OpenLigaDB-Endpunkt aufbauen und den Request mit Timeout absichern
    url = f"https://api.openligadb.de/getmatchdata/{args.league}/{args.season}/{args.matchday}"
    response = requests.get(url, timeout=10)
    response.raise_for_status()  # Wirft bei HTTP-Fehlern (z. B. 404/500) sofort eine Exception

    matches = response.json()
    # Chronologisch sortieren, damit die Ausgabe unabhängig von der API-Reihenfolge passt
    matches.sort(key=lambda m: m["matchDateTime"])

    for match in matches:
        home = match["team1"]["teamName"]
        away = match["team2"]["teamName"]
        results = match.get("matchResults", [])
        # Falls bereits Ergebnisse vorliegen, den letzten (aktuellsten) Stand verwenden
        score = (
            f"{results[-1]['pointsTeam1']}:{results[-1]['pointsTeam2']}"
            if results
            else "-:-"
        )
        print(f"{home} vs {away} ({score})")

    # Standardmäßig wird football.db im aktuellen Arbeitsverzeichnis geöffnet/angelegt
    conn = db.get_connection()
    try:
        db.init_db(conn)
        saved = db.save_matches(conn, matches, args.league, args.season, args.matchday)
    finally:
        # Verbindung sauber schließen, auch wenn beim Speichern ein Fehler auftritt
        conn.close()

    print(f"saved {saved} matches to football.db")


if __name__ == "__main__":
    main()
