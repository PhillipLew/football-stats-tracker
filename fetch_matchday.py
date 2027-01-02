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
    parser.add_argument(
        "--from-db",
        action="store_true",
        help="Read matches from local football.db instead of querying OpenLigaDB",
    )
    parser.add_argument(
        "--team",
        default=None,
        help="Filter matches by home or away team (case-insensitive substring)",
    )

    args = parser.parse_args()

    if args.from_db:
        # Offline-Pfad: direkt aus der lokalen SQLite-Datenbank lesen
        conn = db.get_connection()
        try:
            db.init_db(conn)
            stored_matches = db.get_matches(
                conn, args.league, args.season, args.matchday
            )
        finally:
            conn.close()

        if args.team:
            needle = args.team.strip().lower()
            stored_matches = [
                match
                for match in stored_matches
                if needle in match["home_team"].lower()
                or needle in match["away_team"].lower()
            ]

        if not stored_matches:
            if args.team:
                print(
                    f"No matches found in football.db for {args.league} {args.season} "
                    f"matchday {args.matchday} matching '{args.team}'."
                )
            else:
                print(
                    f"No matches found in football.db for {args.league} {args.season} "
                    f"matchday {args.matchday}. Fetch it from OpenLigaDB with: "
                    f"python fetch_matchday.py --league {args.league} "
                    f"--season {args.season} --matchday {args.matchday}"
                )
            return

        for match in stored_matches:
            home = match["home_team"]
            away = match["away_team"]
            home_score = match["home_score"]
            away_score = match["away_score"]
            score = (
                f"{home_score}:{away_score}"
                if home_score is not None and away_score is not None
                else "-:-"
            )
            print(f"{home} vs {away} ({score})")

        print(f"Loaded {len(stored_matches)} matches from football.db")
        return
    # Standard-Pfad: von OpenLigaDB laden, ausgeben und per Upsert speichern
    url = f"https://api.openligadb.de/getmatchdata/{args.league}/{args.season}/{args.matchday}"
    response = requests.get(url, timeout=10)
    response.raise_for_status()  # Wirft bei HTTP-Fehlern (z. B. 404/500) sofort eine Exception

    matches = response.json()
    # Chronologisch sortieren, damit die Ausgabe unabhängig von der API-Reihenfolge passt
    matches.sort(key=lambda m: m["matchDateTime"])

    conn = db.get_connection()
    try:
        db.init_db(conn)
        saved = db.save_matches(conn, matches, args.league, args.season, args.matchday)
    finally:
        # Verbindung sauber schließen, auch wenn beim Speichern ein Fehler auftritt
        conn.close()

    if args.team:
        needle = args.team.strip().lower()
        matches = [
            match
            for match in matches
            if needle in match["team1"]["teamName"].lower()
            or needle in match["team2"]["teamName"].lower()
        ]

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

    print(f"saved {saved} matches to football.db")


if __name__ == "__main__":
    main()
