# Tischtennis-Training Scraper: Design-Spezifikation

**Datum:** 2026-08-05  
**Status:** Design-Phase  
**Autor:** Claude Code  

---

## 1. Übersicht & Zweck

**Ziel:** Ein Python-basiertes, modulares Scraping-System zum Sammeln von Tischtennis-Trainingsinhalten aus mehreren Quellen (Web-Portale, YouTube-Kanäle, PDFs) in ein strukturiertes, durchsuchbares Wissensarchiv.

**Primäre Anwendungsfälle:**
1. Zentrales Wissensarchiv mit durchsuchbaren Trainingsinhalten
2. Systematische Sammlung von Trainingsplänen und Einzelübungen
3. Inkrementelle Updates ohne Duplikate
4. Strukturierte Daten für zukünftige Trainingsplanung

**Nicht im Scope (Phase 1):**
- Web-Interface zum Durchsuchen (nur CLI)
- KI-gestützte Trainingsempfehlungen
- Real-time Quellen-Monitoring
- Benutzerdefinierte Trainingspläne (nur Datensammlung)

---

## 2. Anforderungen

### Funktionale Anforderungen

| Anforderung | Beschreibung | Priorität |
|---|---|---|
| **FR1: Web-Scraping** | Parser für HTML-basierte Portale (myTischtennis.de, TT-Test.de, Tischtennis-Guru.de) | MUST |
| **FR2: YouTube-Integration** | Extrahiere Video-Metadaten UND Transkripte von YouTube-Kanälen | MUST |
| **FR3: PDF-Verarbeitung** | Extrahiere Text aus PDF-Trainingsplänen | MUST |
| **FR4: Duplikat-Erkennung** | Verhindere doppelte Speicherung (URL-Level + Content-Hash) | MUST |
| **FR5: Inkrementelles Updating** | Nur neue Inhalte hinzufügen, bereits gescrapte überspringen | MUST |
| **FR6: Automatische Kategorisierung** | Ordne Inhalte zu: trainingsphase, technik, schwierigkeit, trainingsart | SHOULD |
| **FR7: Metadaten-Anreicherung** | Schätze Dauer, Schwierigkeit, erkenne Equipment-Anforderungen | SHOULD |
| **FR8: Suche & Filter** | CLI-basierte Suche nach Kategorien, Tags, Technik | SHOULD |
| **FR9: Logging & Fehlerbehandlung** | Ausführliches Logging, Fehler in einer Quelle = continue | MUST |
| **FR10: Archiv-Export** | Export zu JSON, Markdown | SHOULD |

### Nichtfunktionale Anforderungen

| Anforderung | Beschreibung | Priorität |
|---|---|---|
| **NFR1: Modularität** | Jede Quelle = separater Extractor-Modul | MUST |
| **NFR2: Erweiterbarkeit** | Neue Quellen/Extractors ohne Code-Änderungen in Core-Modulen | MUST |
| **NFR3: Robustheit** | Fehler in einer Quelle stoppen nicht das gesamte Scraping | MUST |
| **NFR4: Performance** | Scraping von 50+ Artikeln in < 5 Minuten (ohne YouTube-DL) | SHOULD |
| **NFR5: Datenintegrität** | Atomare Storage-Operationen (alles oder nichts) | MUST |
| **NFR6: Versionskontrolle** | Markdown-Dateien + JSON-Index in Git | MUST |

---

## 3. Architektur & Projektstruktur

### 3.1 Verzeichnisstruktur

```
Tischtennis-Training/
├── scraper/                           # Scraping-Module
│   ├── __init__.py
│   ├── scraper.py                    # Hauptorchestrator
│   ├── extractors/
│   │   ├── __init__.py
│   │   ├── base_extractor.py         # Basis-Klasse für alle Extractors
│   │   ├── web_portal.py             # HTML-Parser (BeautifulSoup)
│   │   ├── youtube.py                # YouTube (yt-dlp + Transkripte)
│   │   └── pdf_handler.py            # PDF-Text-Extraktion
│   ├── processor.py                   # Content-Strukturierung & Kategorisierung
│   ├── deduplicator.py               # Duplikat-Erkennung (URL + Hash)
│   └── storage.py                     # Markdown + JSON speichern
│
├── utils/
│   ├── __init__.py
│   ├── logger.py                     # Logging-Setup
│   ├── config.py                     # Config-Loader (YAML/JSON)
│   └── helpers.py                    # Utility-Funktionen (slugify, hash_content)
│
├── data/
│   ├── sources/                      # Temporäre Rohdaten (Cache)
│   │   ├── web/
│   │   ├── youtube/
│   │   └── pdf/
│   └── archive/                      # Finales Wissensarchiv
│       ├── training-plans/           # Trainingspläne (Markdown)
│       ├── exercises/                # Einzelne Übungen
│       ├── techniques/               # Techniken/Skills
│       ├── index.json                # Zentraler Index mit Metadaten
│       └── duplicates.json           # Tracking gescrapter Inhalte
│
├── logs/                             # Logging-Output
│   └── scraper_YYYY-MM-DD.log
│
├── cli.py                            # Command-Line Interface
├── quellen.json                      # Scraping-Quellen (Deine Datei)
├── config.yaml                       # App-Konfiguration
├── pyproject.toml                    # UV Projekt-Config
├── uv.lock                           # Locked Dependencies
├── .python-version                   # Python-Version
└── docs/
    └── superpowers/
        └── specs/
            └── 2026-08-05-tischtennis-scraper-design.md  # Diese Datei
```

### 3.2 Datenfluss

```
quellen.json (Quellen-Definitionen)
    ↓
scraper.py (Koordinator)
    ├─→ web_portal.py (HTML → ContentItem)
    ├─→ youtube.py (Video-Metadaten + Transkript → ContentItem)
    └─→ pdf_handler.py (PDF-Text → ContentItem)
    ↓
deduplicator.py (Duplikat-Prüfung)
    ├─ URL-Hash vorhanden? → Skip
    └─ Content-Hash bekannt? → Skip/Warn
    ↓
processor.py (Strukturierung & Kategorisierung)
    ├─ Auto-Kategorisierung (trainingsphase, technik, etc.)
    ├─ Metadaten-Anreicherung
    └─ Verknüpfung verwandter Inhalte
    ↓
storage.py (Speicherung)
    ├─ Markdown-Datei schreiben (data/archive/exercises/*.md)
    ├─ index.json aktualisieren
    └─ duplicates.json aktualisieren
    ↓
data/archive/ (Finales Wissensarchiv)
    ├─ exercises/*.md
    ├─ training-plans/*.md
    ├─ techniques/*.md
    ├─ index.json
    └─ duplicates.json
```

---

## 4. Datenformate

### 4.1 Markdown-Dateien mit YAML-Frontmatter

**Dateiname-Konvention:** `<kategorie>_<slug>.md`  
**Beispiel:** `exercises/aufschlag_mit_rotation.md`

**Struktur:**
```yaml
---
id: "aufschlag_rot_001"
title: "Aufschlag mit Rotation"
source: "Tischtennis Helden"
source_url: "https://youtube.com/watch?v=xyz123"
scrape_date: "2026-08-05T14:30:00"
content_hash: "abc123def456"

categories:
  trainingsphase: "Grundlagentraining"
  technik: ["Aufschlag", "Rotation"]
  schwierigkeit: "Anfänger"
  trainingsart: "Video-Tutorial"

tags: ["Spin", "Kontrolle", "Top-Spin"]
duration_minutes: 12
equipment: ["Schläger", "Ball", "Tisch"]
related_content: ["id_002", "id_003"]
---

# Aufschlag mit Rotation

Hier beginnt der Markdown-Content...

## Abschnitt 1
...
```

### 4.2 JSON Index (`data/archive/index.json`)

```json
{
  "metadata": {
    "last_update": "2026-08-05T14:30:00",
    "total_items": 247,
    "schema_version": "1.0",
    "categories": {
      "trainingsphase": ["Vorbereitung", "Grundlagen", "Wettkampf"],
      "technik": ["Aufschlag", "Rückschlag", "Beinarbeit", "Taktik"],
      "schwierigkeit": ["Anfänger", "Fortgeschrittene", "Profi"],
      "trainingsart": ["Einzelübung", "Balleimertraining", "Systemübung", "Video-Tutorial"]
    }
  },
  "items": [
    {
      "id": "aufschlag_rot_001",
      "title": "Aufschlag mit Rotation",
      "file_path": "exercises/aufschlag_mit_rotation.md",
      "source": "Tischtennis Helden",
      "source_url": "https://youtube.com/watch?v=xyz123",
      "scrape_date": "2026-08-05T14:30:00",
      "content_hash": "abc123def456",
      "categories": {
        "trainingsphase": "Grundlagentraining",
        "technik": ["Aufschlag", "Rotation"],
        "schwierigkeit": "Anfänger",
        "trainingsart": "Video-Tutorial"
      },
      "tags": ["Spin", "Kontrolle"],
      "duration_minutes": 12,
      "equipment": ["Schläger", "Ball"],
      "related_ids": ["id_002", "id_003"]
    }
  ]
}
```

### 4.3 Duplikat-Tracking (`data/archive/duplicates.json`)

```json
{
  "url_hashes": {
    "https://www.mytischtennis.de/article/123": {
      "hash": "abc123",
      "id": "aufschlag_bash_001",
      "last_seen": "2026-08-05T14:30:00"
    }
  },
  "content_hashes": {
    "abc123def456": {
      "id": "aufschlag_rot_001",
      "sources": ["Tischtennis Helden"],
      "first_seen": "2026-08-05T14:30:00",
      "count": 1
    }
  }
}
```

---

## 5. Module & Verantwortlichkeiten

### 5.1 `extractors/base_extractor.py`

**Basis-Klasse für alle Extractors:**

```python
class BaseExtractor(ABC):
    def __init__(self, source: Source, logger, config):
        self.source = source
        self.logger = logger
        self.config = config  # Rate-Limiting Konfiguration
    
    @abstractmethod
    def extract(self) -> List[ContentItem]:
        """Extrahiere Inhalte von Quelle → List[ContentItem]"""
        pass
    
    def _rate_limited_request(self, url: str, **kwargs):
        """Macht HTTP-Request mit Rate-Limiting"""
        delay = self.config.get('delay_between_requests', 3)
        jitter = self.config.get('request_jitter', 1)
        # Schlafe mit Zufalls-Jitter
        time.sleep(delay + random.uniform(-jitter, jitter))
        return requests.get(url, **kwargs)
```

**Gemeinsame Verantwortung:**
- Fehlerbehandlung (Log + Return empty list)
- **Rate-Limiting respektieren:**
  - Globale Konfiguration: `delay_between_requests` (Standard: 3 Sekunden)
  - Zufälliger Jitter ±1 Sekunde (verhindert Detection)
  - Alle Requests durch `_rate_limited_request()` machen
- User-Agent setzen (kein Bot-Ban: `Mozilla/5.0 ... Chrome/...`)

---

### 5.2 `extractors/web_portal.py`

**HTML-Parser für Web-Portale (myTischtennis.de, TT-Test.de, Tischtennis-Guru.de)**

**Funktionalität:**
- BeautifulSoup zum Parsen von HTML
- CSS-Selektoren zum Extrahieren von Artikeln
- Kategorisierung basierend auf URL-Struktur:
  - `.../aufschlag/...` → `technik: "Aufschlag"`
  - `.../grundlagen/...` → `trainingsphase: "Grundlagen"`
- Text-Bereinigung (HTML-Entities, Extra-Whitespace)

**Output:** List[ContentItem] mit:
- title, content (Markdown)
- source, source_url
- Kategorien (best-effort)
- Tags aus Link-Struktur

---

### 5.3 `extractors/youtube.py`

**YouTube Kanal-Scraper + Transkript-Extraktion**

**Funktionalität:**
- **Metadaten:** yt-dlp zum Holen von Video-Infos (Titel, Dauer, Beschreibung, Upload-Datum)
- **Transkripte:** `youtube-transcript-api` zum Extrahieren von auto-generierten/manuellen Transkripten
- **Transkript-Verarbeitung:**
  - Teile nach Timestamps in logische Abschnitte
  - NLP-Heuristiken zur Extraktion von Tipps/Schritten:
    - "zeige dir..." / "Schritt 1:" → Anleitung
    - "wichtig ist..." / "achten Sie auf..." → Hinweise
    - "Fehler..." / "nicht..." → häufige Fehler
- **Fallback:** Wenn Transkript nicht verfügbar → nur Metadaten + Beschreibung
- **Kategorisierung:** Text-Analyse von Titel + Transkript um technik/schwierigkeit zu erkennen

**Output:** List[ContentItem] mit:
- title, content (Transkript + strukturierte Abschnitte)
- source_url (YouTube Video-Link)
- duration_minutes (Video-Länge)
- video_id, video_type ("transcript_extracted" oder "metadata_only")

---

### 5.4 `extractors/pdf_handler.py`

**PDF-Text-Extraktion**

**Funktionalität:**
- PyPDF zum Extrahieren von Text
- Erkennung von Struktur:
  - Überschriften → Abschnitte
  - Numbered/bulleted lists → Übungen-Schritte
- Seiten-Beziehungen (mehrseitige Dokumente)
- Bild-Text-Ignorierung (nur Text)

**Output:** List[ContentItem] (oft ein Item pro PDF oder pro Sektion)

---

### 5.5 `processor.py`

**Content-Strukturierung & Kategorisierung**

**Verantwortung:**
1. **Kategorisierung (Auto-Heuristiken):**
   - `trainingsphase`: Parse Keywords ("Vorbereitung", "Grundlagen", "Wettkampf")
   - `technik`: Erkenne Tischtennis-Techniken ("Aufschlag", "Rückschlag", etc.)
   - `schwierigkeit`: "Anfänger"-Keywords vs. "Profi"-Keywords
   - `trainingsart`: "Video", "Übung", "Trainingsplan" etc.

2. **Metadaten-Anreicherung:**
   - Schätze `duration_minutes` (Word-Count → Zeit, Video-Dauer bereits vorhanden)
   - Erkenne `equipment` (Schläger, Ball, Tisch, etc.)
   - Generiere `tags` aus Text-Analyse

3. **Verknüpfung:**
   - Finde verwandte Inhalte (ähnliche Keywords, Techniken)
   - Setze `related_ids`

4. **Markdown-Formatierung:**
   - Cleane HTML-Artefakte
   - Normalisiere Überschriften-Struktur
   - Erstelle einheitliche Formatierung

---

### 5.6 `deduplicator.py`

**Duplikat-Erkennung in 3 Ebenen**

1. **URL-Level (schnell):**
   - Checke `duplicates.json` → url_hashes
   - Exakte Match → Skip mit Log "Already scraped: URL"

2. **Content-Hash (MD5 des normalisiert-bereinigten Texts):**
   - Berechne Hash des Inhalts (nach Processor)
   - Vergleiche gegen `content_hashes` in duplicates.json
   - Match → Log "Duplicate content detected"

3. **Similarity (optional, nicht Phase 1):**
   - Cosine-Similarity zwischen Texten
   - Threshold 95%+ → Warn (nicht Skip, da evtl. legitimiert unterschiedliche Versionen)

**Output:** `DuplicateCheckResult` mit:
- `is_duplicate: bool`
- `existing_id: str | None`
- `reason: str`

---

### 5.7 `storage.py`

**Speicherung in Markdown + JSON-Index**

**Verantwortung:**
1. **Markdown-Dateien:**
   - Erstelle `data/archive/exercises/<slug>.md` (oder training-plans/, techniques/)
   - YAML-Frontmatter schreiben
   - Atomare Operationen (Temp-Datei → Rename)

2. **Index-Aktualisierung:**
   - Lese `index.json`
   - Füge neuen Item hinzu (oder Update wenn `id` existiert)
   - Schreibe zurück (atomare Operation)

3. **Duplikat-Tracking:**
   - Update `duplicates.json` mit URL-Hash + Content-Hash
   - Atomare Operationen

4. **Fehlerbehandlung:**
   - Datei-Schreib-Fehler → Exception mit aussagekräftiger Meldung
   - Rollback bei Fehler (temp-Datei löschen)

---

### 5.8 `scraper.py` (Orchestrator)

**Koordination des gesamten Scraping-Flows**

**Pseudocode:**
```python
def scrape_all(sources: List[Source], update_only: bool = False):
    for source in sources:
        try:
            extractor = get_extractor_for_source(source)
            items = extractor.extract()
            
            for item in items:
                # Duplikat-Check
                dup_result = deduplicator.check(item)
                if dup_result.is_duplicate:
                    logger.info(f"Skip duplicate: {item.id}")
                    continue
                
                # Verarbeite
                processed = processor.process(item)
                
                # Speichere
                storage.save(processed)
                storage.update_duplicates(processed)
            
            update_source_metadata(source)
            
        except Exception as e:
            logger.error(f"Error scraping {source.name}: {e}")
            continue  # Nicht abbrechen
    
    # Final: Update Index
    storage.build_index()
```

---

### 5.9 `cli.py`

**Command-Line Interface**

**Hauptbefehle:**

| Befehl | Funktion |
|---|---|
| `uv run cli.py scrape --all` | Scrape alle Quellen |
| `uv run cli.py scrape --source <name>` | Scrape einzelne Quelle |
| `uv run cli.py update` | Inkrementelles Update (neue Inhalte) |
| `uv run cli.py check-duplicates` | Zeige potenzielle Duplikate |
| `uv run cli.py search --query "Aufschlag"` | Suche im Archiv |
| `uv run cli.py search --technik "Aufschlag"` | Suche nach Kategorie |
| `uv run cli.py stats` | Zeige Archiv-Statistiken |
| `uv run cli.py export --format json` | Export Archive |

**Flags:**
- `--verbose` / `-v`: Detailed logging
- `--dry-run`: Simuliere ohne Änderungen
- `--no-transcript` (YouTube): Nur Metadaten, kein Transkript

---

## 6. Konfiguration (config.yaml)

**Rate-Limiting & Scraping-Parameter:**

```yaml
scraper:
  # HTTP Request Timing
  delay_between_requests: 3        # Sekunden zwischen Requests (verhindert IP-Ban)
  request_jitter: 1                # Zufälliger ±Jitter zum Delay
  request_timeout: 30              # Timeout pro Request
  
  # User-Agent (erscheine als normaler Browser)
  user_agent: "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
  
  # YouTube-spezifisch
  youtube:
    download_transcripts: true     # Transkripte extrahieren?
    max_videos_per_channel: null   # null = alle, sonst Limit

# Logging
logging:
  level: "INFO"                    # DEBUG, INFO, WARNING, ERROR
  file: "logs/scraper_{date}.log"
  console_output: true

# Archive
archive:
  base_path: "data/archive"
  auto_categorize: true            # Auto-Kategorisierung aktivieren?
```

---

## 7. Dependencies (pyproject.toml)

```toml
[project]
name = "tischtennis-scraper"
version = "0.1.0"
description = "Modular web scraper for Tischtennis training content"
requires-python = ">=3.11"

dependencies = [
    "beautifulsoup4>=4.12",        # HTML-Parsing
    "requests>=2.31",               # HTTP-Requests
    "yt-dlp>=2024.01",              # YouTube Video-Info
    "youtube-transcript-api>=0.6",  # YouTube Transkripte
    "pypdf>=4.0",                   # PDF-Extraktion
    "pyyaml>=6.0",                  # YAML-Config
]

[tool.uv]
python-version = "3.11"
```

---

## 7. Fehlerbehandlung & Logging

**Logging-Level:**
- `DEBUG`: Einzelne Content-Items, Kategorisierungs-Details
- `INFO`: Quellen-Progress ("Found 24 articles")
- `WARNING`: Duplikate, fehlende Transkripte, Kategorisierungs-Unsicherheit
- `ERROR`: Scraping-Fehler, Speicher-Fehler (+ continue)

**Log-Datei:** `logs/scraper_YYYY-MM-DD.log` (rollt täglich über)

**Fehlerbehandlung-Strategie:**
- Fehler bei einzelner Quelle → Log + Continue
- Fehler bei Item-Verarbeitung → Log + Skip Item + Continue
- Kritische Fehler (Datei-Schreib-Fehler) → Log + Exit mit Exitcode 1

---

## 8. Workflow-Beispiel: Kompletter Scrape-Zyklus

**User-Input:** `uv run cli.py update`

**Ablauf:**
1. Load quellen.json + duplicates.json
2. Für jede Quelle:
   - Starte passenden Extractor
   - Parse Inhalte → ContentItems
   - Duplikat-Check (skip wenn schon vorhanden)
   - Processor: Auto-Kategorisierung
   - Storage: Schreibe Markdown + Index
3. Update index.json mit Gesamtstatistiken
4. Output Summary:
   ```
   ✓ myTischtennis.de: 18 new, 6 duplicates
   ✓ Tischtennis Helden: 11 new (transcripts), 1 duplicate
   ✓ Total: 35 new items added
   ```

---

## 9. Zukunftserweiterungen (nicht Phase 1)

- Web-Interface zum Durchsuchen (Django/Flask)
- RAG-Integration für KI-Trainingsempfehlungen
- Automatische Trainingspläne generieren
- Change-Detection (nur geänderte Artikel re-scrapen)
- SQLite-Indexierung für schnellere Suche (>1000 Items)
- Benutzer-Feedback-System (Kategorisierung korrigieren)

---

## 10. Definition of Done

- [ ] Alle 5 Kern-Module implementiert (base_extractor, web_portal, youtube, processor, storage)
- [ ] CLI mit Hauptbefehlen funktioniert
- [ ] Mindestens 100 Items aus realen Quellen gescraped
- [ ] Duplikat-Erkennung getestet
- [ ] Log-Output vorhanden und aussagekräftig
- [ ] Python 3.11+ kompatibel
- [ ] README mit Setup-Anleitung
- [ ] Alle Module dokumentiert (Docstrings)

---

**Ende der Spezifikation**
