# Football Stats Tracker

Ein Python-CLI-Tool, das Fußball-Spieltagsdaten von der [OpenLigaDB API](https://www.openligadb.de/) abruft, lokal in einer SQLite-Datenbank (`football.db`) speichert und offline wieder auslesen kann.

## Projektstruktur

* `fetch_matchday.py` – CLI-Schnittstelle zum Abrufen (OpenLigaDB), Anzeigen und Speichern von Spieltagen sowie für den Offline-Abruf aus der Datenbank.
* `db.py` – SQLite-Datenbankmodul (Verbindung, Schema-Erstellung, Upsert-Speicherung per `INSERT ... ON CONFLICT` und Abfrage gespeicherter Spiele).
* `football.db` – Lokale SQLite-Datenbank (wird beim ersten Abruf automatisch erstellt und über `.gitignore` nicht versioniert).

## Voraussetzungen & Installation

* Python 3.10+
* `requests`

```bash
pip install requests
```

## Nutzung

Online abrufen und in `football.db` speichern (Standardwerte: `--league bl1 --season 2026 --matchday 1`):

```bash
python fetch_matchday.py --matchday 1
```

Offline aus `football.db` lesen (ohne Anfrage an OpenLigaDB):

```bash
python fetch_matchday.py --matchday 1 --from-db
```
