# Tischtennis-Training Scraper

Ein modulares Python-Skript zum Sammeln von Tischtennis-Trainingsinhalten aus Web-Portalen, YouTube-Kanälen und PDFs in ein strukturiertes, durchsuchbares Wissensarchiv.

## Features

- **Multi-Source Scraping**: Web-Portale, YouTube (inkl. Transkripte), PDFs
- **Intelligente Deduplication**: URL + Content-Hash basiert
- **Auto-Kategorisierung**: Trainingsphasen, Techniken, Schwierigkeitsgrad
- **Hybrid Storage**: Markdown (lesbar) + JSON (strukturiert)
- **Incremental Updates**: Nur neue Inhalte hinzufügen
- **CLI Interface**: Scrape, Search, Stats, Export
- **Error Resilience**: Fehler in einer Quelle stoppen nicht den ganzen Prozess

## Installation

### Voraussetzungen
- Python 3.11+
- [uv](https://astral.sh/blog/uv) Package Manager

### Setup

```bash
# Clone/navigate to project
cd Tischtennis-Training

# Install dependencies mit uv
uv sync

# Verify installation
uv run python cli.py --help
```

## Quick Start

### 1. Scrape aller Quellen

```bash
uv run python cli.py scrape --all
```

Dies wird:
- Alle Quellen in `quellen.json` durchlaufen
- Inhalte extrahieren
- Duplikate prüfen
- In `data/archive/` speichern
- Einen JSON-Index aufbauen

### 2. Archiv durchsuchen

```bash
# Nach Keyword suchen
uv run python cli.py search --query "Aufschlag"

# Nach Technik filtern
uv run python cli.py search --technik "Aufschlag"

# Statistiken anzeigen
uv run python cli.py stats
```

## Architektur

```
Input (quellen.json)
    ↓
Extractors (web, youtube, pdf)
    ↓
Processor (kategorisierung, anreicherung)
    ↓
Deduplicator (url + content hash)
    ↓
Storage (markdown + json index)
    ↓
Output (data/archive/)
```

## Konfiguration

Bearbeite `config.yaml`:

```yaml
scraper:
  delay_between_requests: 3       # Sekunden zwischen Requests
  request_jitter: 1               # Zufälliger Jitter
  youtube:
    download_transcripts: true    # YouTube Transkripte holen?

logging:
  level: "INFO"                   # DEBUG, INFO, WARNING, ERROR
  console_output: true
```

## Datenformat

### Markdown + YAML Frontmatter

Jeder Inhalt wird als Markdown-Datei mit strukturiertem YAML-Frontmatter gespeichert:

```markdown
---
id: "aufschlag_rot_001"
title: "Aufschlag mit Rotation"
source: "Tischtennis Helden"
categories:
  trainingsphase: "Grundlagentraining"
  technik: ["Aufschlag", "Rotation"]
  schwierigkeit: "Anfänger"
  trainingsart: "Video-Tutorial"
tags: ["Spin", "Kontrolle"]
---

# Aufschlag mit Rotation

Detaillierter Inhalt...
```

### JSON Index

Zentral indexierter Zugriff in `data/archive/index.json`:

```json
{
  "metadata": {
    "total_items": 247,
    "categories": {...}
  },
  "items": [
    {
      "id": "aufschlag_rot_001",
      "title": "Aufschlag mit Rotation",
      "categories": {...},
      ...
    }
  ]
}
```

## Befehle

```bash
# Scraping
uv run python cli.py scrape --all                    # Alle Quellen
uv run python cli.py scrape --source "myTischtennis" # Einzelne Quelle
uv run python cli.py update                          # Inkrementelles Update

# Suche
uv run python cli.py search --query "Aufschlag"
uv run python cli.py search --technik "Aufschlag"

# Info
uv run python cli.py stats
uv run python cli.py check-duplicates

# Optionen
uv run python cli.py scrape --all --verbose         # Debug-Ausgabe
uv run python cli.py scrape --all --dry-run         # Nicht speichern
```

## Projektstruktur

```
scraper/
├── scraper.py          # Orchestrator
├── processor.py        # Kategorisierung + Anreicherung
├── deduplicator.py     # Duplikat-Erkennung
├── storage.py          # Markdown + JSON Speicherung
└── extractors/         # Quelle-spezifische Parser
    ├── base_extractor.py
    ├── web_portal.py   # HTML Parser
    ├── youtube.py      # Video + Transkripte
    └── pdf_handler.py  # PDF Extraktion

utils/
├── logger.py           # Centralized Logging
├── config.py           # Config Loader
└── helpers.py          # Utility-Funktionen

data/
├── sources/            # Transient Cache
└── archive/            # Finales Wissensarchiv
    ├── exercises/
    ├── training-plans/
    ├── index.json
    └── duplicates.json

cli.py                  # CLI Entry Point
config.yaml             # Benutzerkonfiguration
pyproject.toml          # Projekt Metadata + Dependencies
```

## Entwicklung

### Tests laufen

```bash
uv run pytest tests/ -v
```

### Logs

Logs werden in `logs/scraper_YYYY-MM-DD.log` geschrieben.

### Neue Quelle hinzufügen

1. Quelle zu `quellen.json` hinzufügen
2. Neuen Extractor schreiben (erbt von `BaseExtractor`)
3. In `scraper.py` registrieren

## Zukünftige Features

- Web-Interface zum Durchsuchen
- RAG-Integration für KI-Trainingsempfehlungen
- Change-Detection (nur geänderte Artikel re-scrapen)
- SQLite-Indexierung für große Archive (>1000 Items)

## Lizenz

MIT
