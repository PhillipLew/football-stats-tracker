import sqlite3
from typing import Any

# deckt Verbindungsaufbau, Tabellenerstellung und speichern/aktualisieren ab


def get_connection(db_path: str = "football.db") -> sqlite3.Connection:
    """öffnet Verbindung zur lokalen SQLite-Datenbank"""
    return sqlite3.connect(db_path)


def init_db(conn: sqlite3.Connection) -> None:
    """legt Tabelle matches an, falls sie noch nicht existiert"""
    # match_id als PRIMARY KEY verhindert Dublikate
    # scores dürfen NULL sein, weil noch nicht gestartete Spiele kein Ergebnis haben
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS matches (
            match_id INTEGER PRIMARY KEY,
            league TEXT NOT NULL,
            season INTEGER NOT NULL,
            matchday INTEGER NOT NULL,
            kickoff TEXT NOT NULL,
            home_team TEXT NOT NULL,
            away_team TEXT NOT NULL,
            home_score INTEGER,
            away_score INTEGER
        )
        """
    )
    conn.commit()


# übersetzt JSON-Struktur von OpenLigaDB in flache Tabellenzeilen
def save_matches(
    conn: sqlite3.Connection,
    matches: list[dict[str, Any]],
    league: str,
    season: int,
    matchday: int,
) -> int:
    """speichert Spiele in Datenbank oder aktualisiert bestehende Einträge"""
    rows = []
    for match in matches:
        results = match.get("matchResults", [])
        if results:
            # OpenLigaDB liefert Zwischen- und Endstände in einer Liste; letzter Eintrag ist der Aktuellste
            home_score = results[-1]["pointsTeam1"]
            away_score = results[-1]["pointsTeam2"]
        else:
            home_score = None
            away_score = None

        rows.append(
            (
                match["matchID"],
                league,
                season,
                matchday,
                match["matchDateTime"],
                match["team1"]["teamName"],
                match["team2"]["teamName"],
                home_score,
                away_score,
            )
        )

    # Platzhalter (?) statt f-Strings schützen vor SQL-Injektion und Sonderzeichen in Vereinsnamen
    conn.executemany(
        """
        INSERT INTO matches (
            match_id, league, season, matchday, kickoff,
            home_team, away_team, home_score, away_score
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(match_id) DO UPDATE SET
            league = excluded.league,
            season = excluded.season,
            matchday = excluded.matchday,
            kickoff = excluded.kickoff,
            home_team = excluded.home_team,
            away_team = excluded.away_team,
            home_score = excluded.home_score,
            away_score = excluded.away_score
        """,
        rows,
    )
    conn.commit()
    return len(rows)


def get_matches(
    conn: sqlite3.Connection,
    league: str,
    season: int,
    matchday: int | None = None,
) -> list[dict[str, Any]]:
    """Liest gespeicherte Spiele aus der lokalen SQLite-Datenbank."""
    # Grundfilter nach Liga und Saison; Spieltag ist optional
    query = """
        SELECT
            match_id,
            league,
            season,
            matchday,
            kickoff,
            home_team,
            away_team,
            home_score,
            away_score
        FROM matches
        WHERE league = ? AND season = ?
    """
    params: list[Any] = [league, season]

    if matchday is not None:
        query += " AND matchday = ?"
        params.append(matchday)

    query += " ORDER BY kickoff ASC, match_id ASC"

    # row_factory sorgt dafür, dass jede Zeile wie ein Dict per Spaltenname lesbar ist
    previous_row_factory = conn.row_factory
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.row_factory = previous_row_factory
