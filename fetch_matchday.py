import argparse

import requests

import db


def parse_matchdays(raw: str) -> list[int]:
    """Wandelt z. B. '1-3,5' in [1, 2, 3, 5] um."""
    matchdays: set[int] = set()
    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            start_str, end_str = part.split("-", 1)
            start, end = int(start_str), int(end_str)
            if start > end:
                raise ValueError(f"Invalid matchday range: '{part}'")
            matchdays.update(range(start, end + 1))
        else:
            matchdays.add(int(part))
    return sorted(matchdays)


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
    parser.add_argument(
        "--matchdays",
        default=None,
        help="Multiple matchdays, e.g. '1-5' or '1,3,5'",
    )

    args = parser.parse_args()

    if args.matchdays:
        try:
            target_matchdays = parse_matchdays(args.matchdays)
        except ValueError as exc:
            parser.error(str(exc))
    else:
        target_matchdays = [args.matchday]

    
    if args.from_db:
        # Offline-Pfad: direkt aus der lokalen SQLite-Datenbank lesen
        conn = db.get_connection()
        try:
            db.init_db(conn)
            for matchday in target_matchdays:
                stored_matches = db.get_matches(
                    conn, args.league, args.season, matchday
                )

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
                            f"No matches found in football.db for {args.league} "
                            f"{args.season} matchday {matchday} matching '{args.team}'."
                        )
                    else:
                        print(
                            f"No matches found in football.db for {args.league} "
                            f"{args.season} matchday {matchday}. Fetch it from "
                            f"OpenLigaDB with: python fetch_matchday.py --league "
                            f"{args.league} --season {args.season} --matchday {matchday}"
                        )
                    continue

                print(f"=== Matchday {matchday} ===")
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
        finally:
            conn.close()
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
        for matchday in target_matchdays:
            url = (
                f"https://api.openligadb.de/getmatchdata/"
                f"{args.league}/{args.season}/{matchday}"
            )
            response = requests.get(url, timeout=10)
            response.raise_for_status()

            matches = response.json()
            matches.sort(key=lambda m: m["matchDateTime"])

            # Erst den kompletten Spieltag speichern, danach für die Ausgabe filtern
            saved = db.save_matches(
                conn, matches, args.league, args.season, matchday
            )

            filtered_matches = matches
            if args.team:
                needle = args.team.strip().lower()
                filtered_matches = [
                    match
                    for match in matches
                    if needle in match["team1"]["teamName"].lower()
                    or needle in match["team2"]["teamName"].lower()
                ]

            print(f"=== Matchday {matchday} ===")
            for match in filtered_matches:
                home = match["team1"]["teamName"]
                away = match["team2"]["teamName"]
                results = match.get("matchResults", [])
                score = (
                    # Falls bereits Ergebnisse vorliegen, den letzten (aktuellsten) Stand verwenden
                    f"{results[-1]['pointsTeam1']}:{results[-1]['pointsTeam2']}"
                    if results
                    else "-:-"
                )
                print(f"{home} vs {away} ({score})")

            print(f"saved {saved} matches to football.db")
    finally:
        # Verbindung sauber schließen, auch wenn beim Speichern ein Fehler auftritt
        conn.close()


if __name__ == "__main__":
    main()
