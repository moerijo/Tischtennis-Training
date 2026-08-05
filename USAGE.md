# Tischtennis-Scraper Benutzerhandbuch

Detaillierte Anleitung für alltägliche Aufgaben.

## Installation

1. Python 3.11+ installieren
2. uv installieren: `pip install uv`
3. Im Projekt-Verzeichnis: `uv sync`

## Erste Schritte

### Schritt 1: Quellen konfigurieren

Überprüfe `quellen.json` — darin sind bereits 3 Web-Portale und 3 YouTube-Kanäle definiert.

### Schritt 2: Erste Scrape ausführen

```bash
uv run python cli.py scrape --all
```

Dies wird:
- Alle Quellen in `quellen.json` durchlaufen
- Inhalte extrahieren
- Duplikate prüfen
- In `data/archive/` speichern
- Einen JSON-Index aufbauen

### Schritt 3: Archiv durchsuchen

```bash
# Nach Keyword suchen
uv run python cli.py search --query "Aufschlag"

# Nach Technik filtern
uv run python cli.py search --technik "Rückschlag"

# Statistiken anzeigen
uv run python cli.py stats
```

## Häufige Aufgaben

### Eine einzelne Quelle scrapen

```bash
uv run python cli.py scrape --source "myTischtennis.de"
```

### YouTube-Transkripte deaktivieren

In `config.yaml`:
```yaml
scraper:
  youtube:
    download_transcripts: false
```

### Scraping verlangsamen (weniger IP-Blockierungen)

In `config.yaml`:
```yaml
scraper:
  delay_between_requests: 5      # Von 3 auf 5 Sekunden
  request_jitter: 2              # Von 1 auf 2 Sekunden
```

### Debug-Modus aktivieren

```bash
uv run python cli.py scrape --all --verbose
```

Logs gehen in `logs/scraper_YYYY-MM-DD.log`

### Archiv-Struktur verstehen

```
data/archive/
├── exercises/          # Einzelne Übungen + Videos
├── training-plans/     # Komplette Trainingspläne
├── techniques/         # Technische Guides
├── index.json          # Durchsuchbarer Index
└── duplicates.json     # Tracking-Info (nicht editieren!)
```

Jede Übung wird als `.md` Datei mit YAML-Metadaten gespeichert.

## Fehlerbehandlung

### "config.yaml not found"

→ `config.yaml` muss im Projekt-Root sein (im selben Verzeichnis wie `cli.py`)

### "No transcripts found for video"

→ Manche Videos haben keine verfügbaren Transkripte (YouTube-Einstellung). Das ist normal.

### "IP-Blockierung" / Timeout-Fehler

→ Erhöhe `delay_between_requests` in `config.yaml` (von 3 auf 5-10 Sekunden)

### Duplikate werden nicht erkannt

→ `data/archive/duplicates.json` kann manuell gelöscht werden, um neu zu starten:
```bash
rm data/archive/duplicates.json
uv run python cli.py scrape --all
```

## Tipps & Best Practices

1. **Regelmäßiges Updaten**: `uv run python cli.py update` wöchentlich
2. **Logs checken**: Bei Fehlern → `cat logs/scraper_*.log`
3. **Quellen validieren**: Beim Hinzufügen neuer Quellen in `quellen.json` auf korrekte URLs prüfen
4. **Duplikate anzeigen**: `uv run python cli.py check-duplicates`

## Nächste Schritte

Das Archive wird in Phase 2 für ein Web-Interface genutzt — die Markdown + JSON Struktur ist dafür optimiert.
