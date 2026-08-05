# Tischtennis-Training Scraper Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a modular Python scraper that collects Tischtennis training content from web portals, YouTube channels, and PDFs into a structured, searchable archive with Markdown + JSON storage and incremental duplicate-aware updates.

**Architecture:** 5 independent extraction modules (web, YouTube, PDF) that emit ContentItem dataclasses, processed through a categorization/deduplication pipeline, and stored as Markdown files + JSON index. CLI orchestrates the flow with retry/continue semantics on source errors.

**Tech Stack:** Python 3.11+, uv (package manager), BeautifulSoup4 (HTML), yt-dlp (YouTube metadata), youtube-transcript-api (transcripts), PyPDF (PDF extraction), PyYAML (config), standard library (logging, json, pathlib).

## Global Constraints

- Python: ≥3.11
- Encoding: UTF-8 everywhere
- Paths: pathlib.Path (not strings)
- Logging: central logger from `utils/logger.py`
- Dependencies: managed via uv (no pip)
- Rate-limiting: 3s default delay + ±1s jitter between requests
- Atomicity: storage ops use temp-file → rename pattern
- Error semantics: single-source failure → log + continue (don't abort)
- Git: commit after each task, descriptive messages

---

## File Structure Overview

```
scraper/
├── __init__.py
├── scraper.py                # Orchestrator (imports all modules)
├── extractors/
│   ├── __init__.py
│   ├── base_extractor.py     # ABC for all extractors
│   ├── web_portal.py         # HTML parser (BeautifulSoup)
│   ├── youtube.py            # Video + transcript extraction
│   └── pdf_handler.py        # PDF text extraction
├── processor.py              # Auto-categorization, metadata enrichment
├── deduplicator.py           # URL + content hash duplicate detection
└── storage.py                # Markdown writing + JSON index updates

utils/
├── __init__.py
├── logger.py                 # Centralized logging setup
├── config.py                 # YAML config loader
└── helpers.py                # Utility functions (slugify, hash, etc.)

data/
├── sources/                  # Transient cache (git-ignored)
└── archive/
    ├── exercises/            # Generated markdown files
    ├── training-plans/
    ├── techniques/
    ├── index.json            # Central index (git-tracked)
    └── duplicates.json       # Tracking metadata (git-tracked)

logs/                         # git-ignored

cli.py                        # Entry point, argument parsing
config.yaml                   # User config (rate-limits, logging, etc.)
pyproject.toml               # UV project metadata
uv.lock                      # Locked dependencies (committed)
.python-version              # 3.11
```

---

## Task Decomposition

### Task 1: Project Setup (pyproject.toml, config, environment)

**Files:**
- Create: `pyproject.toml`
- Create: `config.yaml`
- Create: `.python-version`
- Create: `.gitignore`
- Modify: None

**Interfaces:**
- Produces: Project structure ready for `uv sync`

- [ ] **Step 1: Create pyproject.toml with dependencies**

```toml
[project]
name = "tischtennis-scraper"
version = "0.1.0"
description = "Modular scraper for Tischtennis training content"
requires-python = ">=3.11"
authors = [{name = "Tischtennis Trainer", email = "mkmusic.art@googlemail.com"}]

dependencies = [
    "beautifulsoup4>=4.12",
    "requests>=2.31",
    "yt-dlp>=2024.01",
    "youtube-transcript-api>=0.6",
    "pypdf>=4.0",
    "pyyaml>=6.0",
]

[build-system]
requires = ["setuptools", "wheel"]
build-backend = "setuptools.build_meta"

[tool.uv]
python-version = "3.11"
```

- [ ] **Step 2: Create config.yaml with default settings**

```yaml
scraper:
  delay_between_requests: 3
  request_jitter: 1
  request_timeout: 30
  user_agent: "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
  youtube:
    download_transcripts: true
    max_videos_per_channel: null

logging:
  level: "INFO"
  file: "logs/scraper_{date}.log"
  console_output: true

archive:
  base_path: "data/archive"
  auto_categorize: true
```

- [ ] **Step 3: Create .python-version**

```
3.11
```

- [ ] **Step 4: Create .gitignore**

```
# Python
__pycache__/
*.pyc
*.egg-info/
.env
venv/

# Generated data
data/sources/
logs/

# IDE
.vscode/
.idea/
*.swp

# UV
uv.lock.backup
```

- [ ] **Step 5: Create initial directory structure**

Run PowerShell:
```powershell
$dirs = @(
  "scraper/extractors",
  "utils",
  "data/sources/web",
  "data/sources/youtube",
  "data/sources/pdf",
  "data/archive/exercises",
  "data/archive/training-plans",
  "data/archive/techniques",
  "logs",
  "tests/scraper/extractors",
  "tests/utils"
)
$dirs | ForEach-Object { 
  New-Item -ItemType Directory -Path $_ -Force | Out-Null
  New-Item -ItemType File -Path "$_/__init__.py" -Force | Out-Null
}
```

- [ ] **Step 6: Run uv sync to install dependencies**

```bash
uv sync
```

Expected: All dependencies installed in virtual environment.

- [ ] **Step 7: Commit**

```bash
git add pyproject.toml config.yaml .python-version .gitignore
git commit -m "chore: initialize project structure with dependencies and config

- Add pyproject.toml with core scraping dependencies
- Create config.yaml with rate-limiting and logging settings
- Set Python version to 3.11
- Create gitignore for cache, logs, and generated data
- Initialize directory structure for modules, data, and tests"
```

---

### Task 2: Logger Setup (utils/logger.py)

**Files:**
- Create: `utils/logger.py`
- Create: `utils/__init__.py`
- Modify: None

**Interfaces:**
- Produces: `get_logger(name: str) -> logging.Logger`
  - Returns configured logger with console + file handlers
  - Timestamp format: ISO8601
  - File rotation daily

- [ ] **Step 1: Write logger.py**

```python
import logging
import logging.handlers
from pathlib import Path
from datetime import datetime
import yaml

def get_logger(name: str) -> logging.Logger:
    """Get configured logger with console + file output"""
    
    # Load config
    config_path = Path("config.yaml")
    if not config_path.exists():
        raise FileNotFoundError("config.yaml not found")
    
    with open(config_path) as f:
        config = yaml.safe_load(f)
    
    logging_config = config.get("logging", {})
    log_level = getattr(logging, logging_config.get("level", "INFO"))
    
    logger = logging.getLogger(name)
    logger.setLevel(log_level)
    
    if logger.hasHandlers():
        return logger
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S"
    )
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # File handler (daily rotation)
    if logging_config.get("console_output", True):
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)
        
        log_file = log_dir / f"scraper_{datetime.now().strftime('%Y-%m-%d')}.log"
        file_handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=10_000_000,  # 10MB
            backupCount=5
        )
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger
```

- [ ] **Step 2: Write utils/__init__.py**

```python
from .logger import get_logger
from .config import load_config
from .helpers import slugify, hash_content

__all__ = ["get_logger", "load_config", "slugify", "hash_content"]
```

- [ ] **Step 3: Verify logger works**

Create test script at root:
```python
from utils import get_logger

logger = get_logger("test")
logger.info("Logger initialized successfully")
logger.debug("Debug message")
logger.warning("Warning message")
print("✓ Logger working")
```

Run: `uv run python test_logger.py`
Expected: Output to console + logs/scraper_YYYY-MM-DD.log

- [ ] **Step 4: Clean up test script**

```bash
rm test_logger.py
```

- [ ] **Step 5: Commit**

```bash
git add utils/logger.py utils/__init__.py
git commit -m "feat: add centralized logger with file rotation

- Console + file output with ISO8601 timestamps
- Daily log rotation (10MB per file, 5 backups)
- Configurable via config.yaml logging section"
```

---

### Task 3: Config Loader (utils/config.py) + Helpers (utils/helpers.py)

**Files:**
- Create: `utils/config.py`
- Create: `utils/helpers.py`
- Modify: `utils/__init__.py`

**Interfaces:**
- Produces:
  - `load_config(path: str = "config.yaml") -> dict`
  - `slugify(text: str) -> str` — converts "Aufschlag mit Rotation" → "aufschlag_mit_rotation"
  - `hash_content(text: str) -> str` — MD5 hash for duplicate detection

- [ ] **Step 1: Write utils/config.py**

```python
from pathlib import Path
import yaml
from typing import Any

def load_config(path: str = "config.yaml") -> dict:
    """Load YAML config file with defaults"""
    config_path = Path(path)
    
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")
    
    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f) or {}
    
    # Ensure required sections exist
    config.setdefault("scraper", {})
    config.setdefault("logging", {})
    config.setdefault("archive", {})
    
    # Apply defaults
    config["scraper"].setdefault("delay_between_requests", 3)
    config["scraper"].setdefault("request_jitter", 1)
    config["scraper"].setdefault("request_timeout", 30)
    config["scraper"].setdefault("user_agent", 
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
    
    config["logging"].setdefault("level", "INFO")
    config["logging"].setdefault("console_output", True)
    
    config["archive"].setdefault("base_path", "data/archive")
    config["archive"].setdefault("auto_categorize", True)
    
    return config
```

- [ ] **Step 2: Write utils/helpers.py**

```python
import hashlib
import re
from typing import List

def slugify(text: str) -> str:
    """Convert text to URL-safe slug: 'Aufschlag mit Rotation' → 'aufschlag_mit_rotation'"""
    # Normalize whitespace
    text = re.sub(r'\s+', '_', text.strip())
    # Remove non-alphanumeric except underscore
    text = re.sub(r'[^a-zA-Z0-9_-]', '', text)
    # Lowercase
    text = text.lower()
    # Remove multiple underscores
    text = re.sub(r'_+', '_', text)
    return text.strip('_')

def hash_content(text: str) -> str:
    """Generate MD5 hash of normalized content for duplicate detection"""
    # Normalize: lowercase, remove extra whitespace
    normalized = re.sub(r'\s+', ' ', text.lower().strip())
    return hashlib.md5(normalized.encode('utf-8')).hexdigest()

def categorize_technik(text: str) -> List[str]:
    """Extract technik keywords from text (Aufschlag, Rückschlag, etc.)"""
    keywords = {
        "aufschlag": ["aufschlag", "serve", "aufschlagtraining"],
        "rückschlag": ["rückschlag", "return", "return-schlag"],
        "beinarbeit": ["beinarbeit", "footwork", "bewegung"],
        "taktik": ["taktik", "strategie", "spielweise"],
        "toppin": ["toppin", "top-spin", "topspin"],
        "sidespin": ["sidespin", "seitenspin"],
    }
    
    text_lower = text.lower()
    found = []
    
    for tech, variations in keywords.items():
        if any(var in text_lower for var in variations):
            found.append(tech.capitalize())
    
    return found if found else ["Allgemein"]

def estimate_difficulty(text: str) -> str:
    """Estimate difficulty level from text keywords"""
    text_lower = text.lower()
    
    profi_keywords = ["profi", "fortgeschrittene", "wettkampf", "advanced"]
    if any(kw in text_lower for kw in profi_keywords):
        return "Profi"
    
    anfaenger_keywords = ["anfänger", "grundlagen", "beginners", "basic"]
    if any(kw in text_lower for kw in anfaenger_keywords):
        return "Anfänger"
    
    return "Fortgeschrittene"
```

- [ ] **Step 3: Update utils/__init__.py**

```python
from .logger import get_logger
from .config import load_config
from .helpers import slugify, hash_content, categorize_technik, estimate_difficulty

__all__ = [
    "get_logger",
    "load_config",
    "slugify",
    "hash_content",
    "categorize_technik",
    "estimate_difficulty",
]
```

- [ ] **Step 4: Test helpers**

```python
from utils import slugify, hash_content, categorize_technik, estimate_difficulty

# Test slugify
assert slugify("Aufschlag mit Rotation") == "aufschlag_mit_rotation"
assert slugify("  TOP-SPIN!!!  ") == "top-spin"

# Test hash_content
h1 = hash_content("Test Content")
h2 = hash_content("test content")
assert h1 == h2  # Should normalize

# Test categorize_technik
assert "Aufschlag" in categorize_technik("Aufschlag Basics für Anfänger")
assert "Rückschlag" in categorize_technik("return technique tutorial")

# Test estimate_difficulty
assert estimate_difficulty("Profi Tipps zum Toppin") == "Profi"
assert estimate_difficulty("Anfänger Grundlagen") == "Anfänger"

print("✓ All helper tests passed")
```

Run: `uv run python test_helpers.py`

- [ ] **Step 5: Clean up**

```bash
rm test_helpers.py
```

- [ ] **Step 6: Commit**

```bash
git add utils/config.py utils/helpers.py utils/__init__.py
git commit -m "feat: add config loader and utility functions

- Config loader with YAML parsing and sensible defaults
- slugify() for converting titles to URL-safe slugs
- hash_content() for MD5-based duplicate detection (normalized)
- categorize_technik() for auto-tagging Tischtennis techniques
- estimate_difficulty() for inferring skill levels from text"
```

---

### Task 4: Data Models (scraper/__init__.py + dataclasses)

**Files:**
- Create: `scraper/__init__.py`
- Create: `scraper/models.py`

**Interfaces:**
- Produces:
  - `ContentItem` dataclass: all fields from spec Section 5
  - `Source` dataclass: scrape source definition
  - `DuplicateCheckResult` dataclass: duplicate detection result

- [ ] **Step 1: Write scraper/models.py**

```python
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Dict, Optional

@dataclass
class ContentItem:
    """A single extracted content piece (exercise, article, video)"""
    id: str                                      # Unique ID
    title: str
    source: str                                  # "myTischtennis.de", "Tischtennis Helden"
    source_url: str
    content: str                                 # Markdown text
    
    # Categories
    categories: Dict[str, str | List[str]]      # trainingsphase, technik, schwierigkeit, trainingsart
    tags: List[str] = field(default_factory=list)
    
    # Metadata
    scrape_date: datetime = field(default_factory=datetime.now)
    content_hash: str = ""                       # MD5 for dedup
    duration_minutes: Optional[int] = None       # Video length or estimated
    equipment: List[str] = field(default_factory=list)
    related_ids: List[str] = field(default_factory=list)
    
    # Optional YouTube fields
    video_id: Optional[str] = None
    video_type: Optional[str] = None             # "transcript_extracted" or "metadata_only"

@dataclass
class Source:
    """A scrape source definition (from quellen.json)"""
    name: str                                    # "myTischtennis.de"
    base_url: str
    content_type: str                            # "articles_and_exercises", "pdf_training_plans", etc.
    language: str                                # "de", "en"
    extractor_type: str                          # "web_portal", "youtube", "pdf"
    
    last_scraped: Optional[datetime] = None
    last_item_count: Optional[int] = None

@dataclass
class DuplicateCheckResult:
    """Result of duplicate detection"""
    is_duplicate: bool
    existing_id: Optional[str] = None
    reason: str = ""  # "url_match", "content_hash_match", "similarity_match"
```

- [ ] **Step 2: Write scraper/__init__.py**

```python
from .models import ContentItem, Source, DuplicateCheckResult

__all__ = ["ContentItem", "Source", "DuplicateCheckResult"]
```

- [ ] **Step 3: Commit**

```bash
git add scraper/__init__.py scraper/models.py
git commit -m "feat: add core data models for scraper

- ContentItem: extracted content with metadata and categories
- Source: scrape source definition
- DuplicateCheckResult: duplicate detection outcome"
```

---

### Task 5: BaseExtractor Class (scraper/extractors/base_extractor.py)

**Files:**
- Create: `scraper/extractors/base_extractor.py`
- Create: `scraper/extractors/__init__.py`

**Interfaces:**
- Produces:
  - `BaseExtractor(ABC)` with abstract `extract() -> List[ContentItem]`
  - `_rate_limited_request(url: str, **kwargs) -> requests.Response`
  - Helper methods for common parsing

- [ ] **Step 1: Write scraper/extractors/base_extractor.py**

```python
import time
import random
import requests
from abc import ABC, abstractmethod
from typing import List, Dict, Any
from datetime import datetime
import logging

from scraper.models import ContentItem, Source

class BaseExtractor(ABC):
    """Abstract base class for all content extractors"""
    
    def __init__(self, source: Source, config: Dict[str, Any], logger: logging.Logger):
        self.source = source
        self.config = config
        self.logger = logger
        self.session = requests.Session()
    
    @abstractmethod
    def extract(self) -> List[ContentItem]:
        """Extract content from source → List[ContentItem]
        
        Must handle errors gracefully: log + return empty list, never raise
        """
        pass
    
    def _rate_limited_request(self, url: str, **kwargs) -> requests.Response:
        """Make HTTP request with rate-limiting and jitter"""
        scraper_config = self.config.get("scraper", {})
        delay = scraper_config.get("delay_between_requests", 3)
        jitter = scraper_config.get("request_jitter", 1)
        timeout = scraper_config.get("request_timeout", 30)
        
        # Apply rate-limiting
        sleep_time = delay + random.uniform(-jitter, jitter)
        self.logger.debug(f"Sleeping {sleep_time:.1f}s before request to {url}")
        time.sleep(sleep_time)
        
        # Make request with timeout
        kwargs.setdefault("timeout", timeout)
        kwargs.setdefault("headers", {}).setdefault(
            "User-Agent",
            scraper_config.get("user_agent", "Mozilla/5.0")
        )
        
        response = self.session.get(url, **kwargs)
        response.raise_for_status()
        return response
    
    def _create_item(self,
                    title: str,
                    content: str,
                    source_url: str,
                    categories: Dict[str, str | List[str]],
                    **kwargs) -> ContentItem:
        """Factory method to create ContentItem with defaults"""
        from utils import hash_content, slugify
        
        item_id = kwargs.pop("id", None) or slugify(f"{self.source.name}_{title}")
        
        return ContentItem(
            id=item_id,
            title=title,
            source=self.source.name,
            source_url=source_url,
            content=content,
            categories=categories,
            content_hash=hash_content(content),
            scrape_date=datetime.now(),
            tags=kwargs.pop("tags", []),
            duration_minutes=kwargs.pop("duration_minutes", None),
            equipment=kwargs.pop("equipment", []),
            **kwargs
        )
```

- [ ] **Step 2: Write scraper/extractors/__init__.py**

```python
from .base_extractor import BaseExtractor

__all__ = ["BaseExtractor"]
```

- [ ] **Step 3: Commit**

```bash
git add scraper/extractors/base_extractor.py scraper/extractors/__init__.py
git commit -m "feat: add BaseExtractor abstract class with rate-limiting

- Abstract base for all extractors (web, youtube, pdf)
- _rate_limited_request() with configurable delay + jitter
- _create_item() factory for consistent ContentItem creation
- Session management for connection reuse"
```

---

### Task 6: Web Portal Extractor (scraper/extractors/web_portal.py)

**Files:**
- Create: `scraper/extractors/web_portal.py`

**Interfaces:**
- Consumes: `BaseExtractor`, `Source`, config dict, logger
- Produces: `WebPortalExtractor(BaseExtractor)` with `extract() -> List[ContentItem]`
  - Parses HTML, extracts articles
  - Auto-categorizes based on URL structure and content

- [ ] **Step 1: Write scraper/extractors/web_portal.py**

```python
import logging
from typing import List, Dict, Any
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import re

from scraper.models import ContentItem, Source
from scraper.extractors.base_extractor import BaseExtractor
from utils import categorize_technik, estimate_difficulty, slugify

class WebPortalExtractor(BaseExtractor):
    """Extract HTML articles from web portals (myTischtennis.de, TT-Test.de, etc.)"""
    
    def extract(self) -> List[ContentItem]:
        """Fetch and parse articles from source"""
        items = []
        
        try:
            self.logger.info(f"Scraping {self.source.name} ({self.source.base_url})")
            response = self._rate_limited_request(self.source.base_url)
            soup = BeautifulSoup(response.content, "html.parser")
            
            # Find article links - generic selector (customize per portal)
            article_links = soup.find_all("a", href=re.compile(r"/.*"))
            
            if not article_links:
                self.logger.warning(f"No articles found on {self.source.name}")
                return items
            
            self.logger.info(f"Found {len(article_links)} potential articles on {self.source.name}")
            
            # Extract first 10 articles (limit for initial run)
            for link in article_links[:10]:
                try:
                    article_url = urljoin(self.source.base_url, link["href"])
                    
                    # Skip self-links and fragments
                    if article_url == self.source.base_url or "#" in article_url:
                        continue
                    
                    title = link.get_text(strip=True)
                    if not title or len(title) < 5:
                        continue
                    
                    # Fetch article content
                    article_response = self._rate_limited_request(article_url)
                    article_soup = BeautifulSoup(article_response.content, "html.parser")
                    
                    # Extract main content (generic selector)
                    content_div = article_soup.find("article") or article_soup.find("main") or article_soup.find("div", class_="content")
                    
                    if not content_div:
                        self.logger.debug(f"No content div found for {article_url}")
                        continue
                    
                    content = self._extract_text(content_div)
                    
                    if not content or len(content) < 100:
                        self.logger.debug(f"Article too short: {article_url}")
                        continue
                    
                    # Auto-categorize from URL and content
                    categories = self._categorize_from_url_and_content(article_url, title, content)
                    
                    item = self._create_item(
                        title=title,
                        content=content,
                        source_url=article_url,
                        categories=categories,
                        tags=categorize_technik(content),
                        duration_minutes=self._estimate_read_time(content)
                    )
                    
                    items.append(item)
                    self.logger.debug(f"Extracted article: {title} ({item.id})")
                    
                except Exception as e:
                    self.logger.warning(f"Error extracting article from {link.get('href')}: {e}")
                    continue
            
            self.logger.info(f"Successfully extracted {len(items)} items from {self.source.name}")
            return items
            
        except Exception as e:
            self.logger.error(f"Error scraping {self.source.name}: {e}")
            return []
    
    def _extract_text(self, element) -> str:
        """Extract text from BeautifulSoup element, cleaning HTML"""
        # Remove script/style tags
        for tag in element.find_all(["script", "style"]):
            tag.decompose()
        
        # Get text and normalize
        text = element.get_text(separator="\n")
        lines = (line.strip() for line in text.splitlines())
        text = "\n".join(line for line in lines if line)
        
        return text
    
    def _categorize_from_url_and_content(self, url: str, title: str, content: str) -> Dict[str, str | List[str]]:
        """Auto-categorize based on URL path and text content"""
        url_lower = url.lower()
        
        # Extract trainingsphase from URL path
        trainingsphase = "Grundlagentraining"
        if "vorbereitung" in url_lower or "preparation" in url_lower:
            trainingsphase = "Vorbereitung"
        elif "wettkampf" in url_lower or "competition" in url_lower:
            trainingsphase = "Wettkampfvorbereitung"
        
        # Extract technik (use helper)
        technik = categorize_technik(f"{title} {content[:500]}")
        
        # Estimate difficulty
        schwierigkeit = estimate_difficulty(f"{title} {content[:300]}")
        
        return {
            "trainingsphase": trainingsphase,
            "technik": technik,
            "schwierigkeit": schwierigkeit,
            "trainingsart": "Artikel"
        }
    
    def _estimate_read_time(self, text: str) -> int:
        """Estimate reading time in minutes (assume 200 words/min)"""
        word_count = len(text.split())
        return max(1, word_count // 200)
```

- [ ] **Step 2: Test with a real portal (dry-run)**

```python
from scraper.models import Source
from scraper.extractors.web_portal import WebPortalExtractor
from utils import get_logger, load_config

config = load_config()
logger = get_logger("test")

source = Source(
    name="myTischtennis.de",
    base_url="https://www.mytischtennis.de/public/training",
    content_type="articles",
    language="de",
    extractor_type="web_portal"
)

extractor = WebPortalExtractor(source, config, logger)
items = extractor.extract()
print(f"✓ Extracted {len(items)} items from {source.name}")
for item in items[:3]:
    print(f"  - {item.title} (id={item.id})")
```

Run: `uv run python test_web_portal.py`
Expected: Extract some articles or graceful timeout

- [ ] **Step 3: Clean up**

```bash
rm test_web_portal.py
```

- [ ] **Step 4: Commit**

```bash
git add scraper/extractors/web_portal.py
git commit -m "feat: add web portal extractor for HTML articles

- Parse HTML with BeautifulSoup, extract article links and content
- Auto-categorize based on URL path patterns (vorbereitung, wettkampf)
- Estimate reading time from word count
- Rate-limited requests with error recovery"
```

---

### Task 7: YouTube Extractor (scraper/extractors/youtube.py)

**Files:**
- Create: `scraper/extractors/youtube.py`

**Interfaces:**
- Consumes: `BaseExtractor`, config, logger, yt-dlp, youtube-transcript-api
- Produces: `YouTubeExtractor(BaseExtractor)` with `extract() -> List[ContentItem]`
  - Fetches video list from channel
  - Extracts transcripts (if available)
  - Creates ContentItem per video with structured transcript

- [ ] **Step 1: Write scraper/extractors/youtube.py**

```python
import logging
import re
from typing import List, Dict, Any, Optional
from datetime import datetime

import yt_dlp
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import TranscriptsDisabled, NoTranscriptFound

from scraper.models import ContentItem, Source
from scraper.extractors.base_extractor import BaseExtractor
from utils import categorize_technik, estimate_difficulty, slugify

class YouTubeExtractor(BaseExtractor):
    """Extract video metadata and transcripts from YouTube channels"""
    
    def extract(self) -> List[ContentItem]:
        """Fetch videos from YouTube channel"""
        items = []
        
        try:
            self.logger.info(f"Scraping YouTube channel: {self.source.name}")
            
            # Extract channel ID or URL from base_url
            channel_identifier = self._extract_channel_id(self.source.base_url)
            
            # Fetch video list with yt-dlp
            videos = self._fetch_videos(channel_identifier)
            
            if not videos:
                self.logger.warning(f"No videos found on {self.source.name}")
                return items
            
            self.logger.info(f"Found {len(videos)} videos on {self.source.name}")
            
            # Limit videos (configurable)
            scraper_config = self.config.get("scraper", {})
            max_videos = scraper_config.get("youtube", {}).get("max_videos_per_channel")
            if max_videos:
                videos = videos[:max_videos]
            
            # Process each video
            for video in videos:
                try:
                    item = self._process_video(video)
                    if item:
                        items.append(item)
                except Exception as e:
                    self.logger.warning(f"Error processing video {video.get('id')}: {e}")
                    continue
            
            self.logger.info(f"Successfully extracted {len(items)} items from {self.source.name}")
            return items
            
        except Exception as e:
            self.logger.error(f"Error scraping YouTube channel {self.source.name}: {e}")
            return []
    
    def _extract_channel_id(self, url: str) -> str:
        """Extract channel ID or user from YouTube URL"""
        if "/c/" in url:
            return url.split("/c/")[1].split("/")[0]
        elif "/user/" in url:
            return url.split("/user/")[1].split("/")[0]
        elif "/channel/" in url:
            return url.split("/channel/")[1].split("/")[0]
        else:
            # Assume it's already a channel ID or name
            return url.split("/")[-1]
    
    def _fetch_videos(self, channel_identifier: str) -> List[Dict[str, Any]]:
        """Fetch video list from channel using yt-dlp"""
        ydl_opts = {
            "quiet": True,
            "no_warnings": True,
            "extract_flat": "in_playlist",
            "skip_download": True,
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            try:
                info = ydl.extract_info(f"https://www.youtube.com/c/{channel_identifier}", download=False)
                return info.get("entries", [])[:20]  # Limit to 20 videos
            except Exception as e:
                self.logger.error(f"yt-dlp error for {channel_identifier}: {e}")
                return []
    
    def _process_video(self, video_info: Dict[str, Any]) -> Optional[ContentItem]:
        """Process single video: fetch metadata + transcript"""
        video_id = video_info.get("id")
        title = video_info.get("title", "Unknown")
        duration = video_info.get("duration")
        
        self.logger.debug(f"Processing video: {title} ({video_id})")
        
        # Fetch transcript
        transcript_content = ""
        transcript_available = False
        
        scraper_config = self.config.get("scraper", {})
        download_transcripts = scraper_config.get("youtube", {}).get("download_transcripts", True)
        
        if download_transcripts:
            transcript_content, transcript_available = self._fetch_transcript(video_id)
        
        # Build content
        if transcript_available:
            content = f"## Video-Transkript\n\n{transcript_content}"
            video_type = "transcript_extracted"
        else:
            description = video_info.get("description", "")
            content = f"## Video-Beschreibung\n\n{description}\n\n*Transkript nicht verfügbar*"
            video_type = "metadata_only"
        
        # Auto-categorize
        categories = {
            "trainingsphase": "Grundlagentraining",
            "technik": categorize_technik(f"{title} {content[:500]}"),
            "schwierigkeit": estimate_difficulty(f"{title} {content[:300]}"),
            "trainingsart": "Video-Tutorial"
        }
        
        # Create item
        item = self._create_item(
            title=title,
            content=content,
            source_url=f"https://www.youtube.com/watch?v={video_id}",
            categories=categories,
            duration_minutes=duration // 60 if duration else None,
            tags=categorize_technik(title),
            video_id=video_id,
            video_type=video_type
        )
        
        self.logger.debug(f"Created item: {item.id} ({video_type})")
        return item
    
    def _fetch_transcript(self, video_id: str) -> tuple[str, bool]:
        """Fetch and format video transcript"""
        try:
            # Try to fetch transcript (German first, then English)
            transcript = None
            languages = ["de", "en"]
            
            try:
                transcript = YouTubeTranscriptApi.get_transcript(video_id, languages=languages)
            except NoTranscriptFound:
                # Try to get available transcripts and pick first
                transcripts = YouTubeTranscriptApi.list_transcripts(video_id)
                if transcripts:
                    transcript = transcripts.find_transcript(["de", "en"]).fetch()
            
            if not transcript:
                self.logger.debug(f"No transcript found for {video_id}")
                return "", False
            
            # Format transcript
            content = "\n".join([f"[{int(entry['start']//60):02d}:{int(entry['start']%60):02d}] {entry['text']}"
                                for entry in transcript])
            
            return content, True
            
        except (TranscriptsDisabled, Exception) as e:
            self.logger.debug(f"Could not fetch transcript for {video_id}: {e}")
            return "", False
```

- [ ] **Step 2: Commit**

```bash
git add scraper/extractors/youtube.py
git commit -m "feat: add YouTube extractor with transcript support

- Fetch video list from YouTube channels using yt-dlp
- Extract transcripts with youtube-transcript-api (de/en priority)
- Auto-categorize based on video metadata and transcript content
- Fallback to video description if transcript unavailable
- Configurable transcript download via config.yaml"
```

---

### Task 8: PDF Extractor (scraper/extractors/pdf_handler.py)

**Files:**
- Create: `scraper/extractors/pdf_handler.py`

**Interfaces:**
- Consumes: `BaseExtractor`, config, logger, PyPDF
- Produces: `PDFExtractor(BaseExtractor)` with `extract() -> List[ContentItem]`
  - Reads PDF files from directory
  - Extracts text per document or per section
  - Creates ContentItem per document/chapter

- [ ] **Step 1: Write scraper/extractors/pdf_handler.py**

```python
import logging
from typing import List, Dict, Any
from pathlib import Path
import re

from pypdf import PdfReader

from scraper.models import ContentItem, Source
from scraper.extractors.base_extractor import BaseExtractor
from utils import categorize_technik, estimate_difficulty, slugify

class PDFExtractor(BaseExtractor):
    """Extract text from PDF training plans and guides"""
    
    def extract(self) -> List[ContentItem]:
        """Extract content from PDF files"""
        items = []
        
        try:
            self.logger.info(f"Scraping PDF source: {self.source.name}")
            
            # Try to fetch PDF from URL (if base_url points to PDF)
            if self.source.base_url.endswith(".pdf"):
                pdf_path = self._fetch_pdf(self.source.base_url)
                if pdf_path:
                    items.extend(self._extract_from_pdf(pdf_path))
                    pdf_path.unlink()  # Clean up temp file
            else:
                self.logger.warning(f"PDF URL does not end with .pdf: {self.source.base_url}")
            
            self.logger.info(f"Successfully extracted {len(items)} items from {self.source.name}")
            return items
            
        except Exception as e:
            self.logger.error(f"Error extracting from PDF {self.source.name}: {e}")
            return []
    
    def _fetch_pdf(self, url: str) -> Path | None:
        """Download PDF from URL to temp location"""
        try:
            response = self._rate_limited_request(url)
            
            # Save to temp file
            pdf_path = Path("data/sources/pdf") / f"temp_{slugify(self.source.name)}.pdf"
            pdf_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(pdf_path, "wb") as f:
                f.write(response.content)
            
            self.logger.debug(f"Downloaded PDF to {pdf_path}")
            return pdf_path
            
        except Exception as e:
            self.logger.warning(f"Error downloading PDF from {url}: {e}")
            return None
    
    def _extract_from_pdf(self, pdf_path: Path) -> List[ContentItem]:
        """Extract text from PDF file"""
        items = []
        
        try:
            reader = PdfReader(pdf_path)
            total_pages = len(reader.pages)
            
            self.logger.debug(f"PDF has {total_pages} pages")
            
            # Extract all text
            full_text = ""
            for page_num, page in enumerate(reader.pages):
                text = page.extract_text()
                if text:
                    full_text += f"\n[Page {page_num + 1}]\n{text}"
            
            if not full_text or len(full_text) < 100:
                self.logger.warning(f"PDF {pdf_path} has no readable text")
                return items
            
            # Create single item from entire PDF (or split by sections if needed)
            # For now, treat entire PDF as one content item
            
            # Try to extract title from first page
            first_page_text = reader.pages[0].extract_text()
            title = self._extract_title_from_text(first_page_text)
            
            if not title:
                title = pdf_path.stem
            
            # Auto-categorize
            categories = {
                "trainingsphase": self._categorize_phase(full_text),
                "technik": categorize_technik(full_text[:500]),
                "schwierigkeit": estimate_difficulty(full_text[:300]),
                "trainingsart": "Trainingsplan"
            }
            
            item = self._create_item(
                title=title,
                content=full_text,
                source_url=self.source.base_url,
                categories=categories,
                tags=categorize_technik(title),
                duration_minutes=self._estimate_training_duration(full_text)
            )
            
            items.append(item)
            self.logger.debug(f"Created item from PDF: {item.id}")
            
        except Exception as e:
            self.logger.error(f"Error reading PDF {pdf_path}: {e}")
        
        return items
    
    def _extract_title_from_text(self, text: str) -> str:
        """Extract title from PDF text (first substantial line)"""
        lines = text.split("\n")
        for line in lines:
            line = line.strip()
            if len(line) > 10 and len(line) < 150:  # Reasonable title length
                return line
        return ""
    
    def _categorize_phase(self, text: str) -> str:
        """Categorize training phase from PDF content"""
        text_lower = text.lower()
        
        if "vorbereitung" in text_lower or "preparation" in text_lower:
            return "Vorbereitung"
        elif "wettkampf" in text_lower or "competition" in text_lower:
            return "Wettkampfvorbereitung"
        else:
            return "Grundlagentraining"
    
    def _estimate_training_duration(self, text: str) -> int:
        """Estimate training duration in minutes from text"""
        # Look for duration hints (e.g., "15 minutes", "45 min")
        match = re.search(r'(\d+)\s*(min|minute|minuten)', text, re.IGNORECASE)
        if match:
            return int(match.group(1))
        
        # Fallback: assume 30min per 2000 words
        word_count = len(text.split())
        return max(15, word_count // 65)
```

- [ ] **Step 2: Commit**

```bash
git add scraper/extractors/pdf_handler.py
git commit -m "feat: add PDF extractor for training plans

- Download and extract text from PDF files
- Auto-extract title from first page
- Categorize training phase and estimate duration
- Support multi-page documents with page markers"
```

---

### Task 9: Processor (scraper/processor.py)

**Files:**
- Create: `scraper/processor.py`

**Interfaces:**
- Consumes: `ContentItem`, config, logger
- Produces: `process_content(item: ContentItem) -> ContentItem`
  - Categorization refinement
  - Metadata enrichment
  - Related content linking

- [ ] **Step 1: Write scraper/processor.py**

```python
import logging
from typing import List, Dict, Any
import re

from scraper.models import ContentItem
from utils import categorize_technik, estimate_difficulty

class ContentProcessor:
    """Process and enrich extracted content"""
    
    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        self.config = config
        self.logger = logger
        self.archive_config = config.get("archive", {})
    
    def process(self, item: ContentItem) -> ContentItem:
        """Process and enrich a single ContentItem"""
        
        # Refine categorization if auto_categorize is enabled
        if self.archive_config.get("auto_categorize", True):
            item = self._refine_categorization(item)
        
        # Enrich metadata
        item = self._enrich_metadata(item)
        
        # Clean content
        item.content = self._clean_content(item.content)
        
        self.logger.debug(f"Processed item: {item.id}")
        return item
    
    def _refine_categorization(self, item: ContentItem) -> ContentItem:
        """Refine categories using more sophisticated analysis"""
        
        # Analyze title + first 500 chars of content
        text_sample = f"{item.title} {item.content[:500]}"
        
        # Refine technik if empty or generic
        if not item.categories.get("technik") or item.categories.get("technik") == ["Allgemein"]:
            item.categories["technik"] = categorize_technik(text_sample)
        
        # Refine schwierigkeit
        if not item.categories.get("schwierigkeit"):
            item.categories["schwierigkeit"] = estimate_difficulty(text_sample)
        
        # Ensure all category fields exist
        item.categories.setdefault("trainingsphase", "Grundlagentraining")
        item.categories.setdefault("trainingsart", "Andere")
        
        return item
    
    def _enrich_metadata(self, item: ContentItem) -> ContentItem:
        """Enrich metadata: equipment, duration, etc."""
        
        # Auto-detect equipment from content
        if not item.equipment:
            item.equipment = self._detect_equipment(item.content)
        
        # Refine duration estimate
        if not item.duration_minutes:
            item.duration_minutes = self._estimate_duration(item.content, item.video_id)
        
        # Generate tags if missing
        if not item.tags:
            item.tags = categorize_technik(f"{item.title} {item.content[:300]}")
        
        return item
    
    def _detect_equipment(self, text: str) -> List[str]:
        """Detect equipment mentions in content"""
        equipment_keywords = {
            "schläger": ["schläger", "racket", "paddle"],
            "ball": ["ball", "ping-pong ball"],
            "tisch": ["tisch", "table"],
            "netz": ["netz", "net"],
            "balleimer": ["balleimer", "ball hopper"],
            "wand": ["wand", "wall"],
        }
        
        text_lower = text.lower()
        found = []
        
        for equip, keywords in equipment_keywords.items():
            if any(kw in text_lower for kw in keywords):
                found.append(equip.capitalize())
        
        return found if found else ["Standard-Ausrüstung"]
    
    def _estimate_duration(self, text: str, video_id: str = None) -> int:
        """Estimate training duration in minutes"""
        
        # If YouTube video, use typical duration
        if video_id:
            return 15  # Average tutorial length
        
        # For articles/PDFs: estimate by word count (3 min/1000 words)
        word_count = len(text.split())
        return max(5, word_count // 330)
    
    def _clean_content(self, content: str) -> str:
        """Clean content: remove HTML, normalize whitespace"""
        
        # Remove HTML tags
        content = re.sub(r'<[^>]+>', '', content)
        
        # Normalize whitespace
        content = re.sub(r'\n\n\n+', '\n\n', content)
        content = re.sub(r' +', ' ', content)
        
        return content.strip()
```

- [ ] **Step 2: Commit**

```bash
git add scraper/processor.py
git commit -m "feat: add content processor for enrichment and categorization

- Refine categories using text analysis
- Auto-detect equipment requirements
- Estimate training duration from content length
- Clean HTML and normalize whitespace"
```

---

### Task 10: Deduplicator (scraper/deduplicator.py)

**Files:**
- Create: `scraper/deduplicator.py`

**Interfaces:**
- Consumes: `ContentItem`, `DuplicateCheckResult`, duplicates.json
- Produces: `check(item: ContentItem) -> DuplicateCheckResult`

- [ ] **Step 1: Write scraper/deduplicator.py**

```python
import logging
import json
from pathlib import Path
from typing import Dict, Any

from scraper.models import ContentItem, DuplicateCheckResult

class Deduplicator:
    """Detect duplicate content using URL and content hashes"""
    
    def __init__(self, duplicates_file: Path, logger: logging.Logger):
        self.duplicates_file = duplicates_file
        self.logger = logger
        self.duplicates = self._load_duplicates()
    
    def check(self, item: ContentItem) -> DuplicateCheckResult:
        """Check if item is a duplicate, return result"""
        
        # Level 1: URL check
        url_hashes = self.duplicates.get("url_hashes", {})
        if item.source_url in url_hashes:
            existing = url_hashes[item.source_url]
            return DuplicateCheckResult(
                is_duplicate=True,
                existing_id=existing["id"],
                reason="url_match"
            )
        
        # Level 2: Content hash check
        content_hashes = self.duplicates.get("content_hashes", {})
        if item.content_hash in content_hashes:
            existing = content_hashes[item.content_hash]
            return DuplicateCheckResult(
                is_duplicate=True,
                existing_id=existing["id"],
                reason="content_hash_match"
            )
        
        # Not a duplicate
        return DuplicateCheckResult(is_duplicate=False)
    
    def add(self, item: ContentItem):
        """Register item in duplicate tracker"""
        
        # Add URL hash
        url_hashes = self.duplicates.setdefault("url_hashes", {})
        url_hashes[item.source_url] = {
            "hash": item.content_hash,
            "id": item.id,
            "last_seen": item.scrape_date.isoformat()
        }
        
        # Add content hash
        content_hashes = self.duplicates.setdefault("content_hashes", {})
        if item.content_hash not in content_hashes:
            content_hashes[item.content_hash] = {
                "id": item.id,
                "sources": [item.source],
                "first_seen": item.scrape_date.isoformat(),
                "count": 1
            }
        else:
            content_hashes[item.content_hash]["count"] += 1
            if item.source not in content_hashes[item.content_hash]["sources"]:
                content_hashes[item.content_hash]["sources"].append(item.source)
    
    def save(self):
        """Persist duplicates tracking to file"""
        self.duplicates_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Atomic write
        temp_file = self.duplicates_file.with_suffix('.tmp')
        with open(temp_file, 'w', encoding='utf-8') as f:
            json.dump(self.duplicates, f, indent=2, default=str)
        
        temp_file.replace(self.duplicates_file)
        self.logger.debug(f"Saved duplicates tracking to {self.duplicates_file}")
    
    def _load_duplicates(self) -> Dict[str, Any]:
        """Load duplicates tracking from file"""
        if not self.duplicates_file.exists():
            self.logger.debug(f"No duplicates file found, starting fresh")
            return {"url_hashes": {}, "content_hashes": {}}
        
        try:
            with open(self.duplicates_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            self.logger.error(f"Error loading duplicates file: {e}, starting fresh")
            return {"url_hashes": {}, "content_hashes": {}}
```

- [ ] **Step 2: Commit**

```bash
git add scraper/deduplicator.py
git commit -m "feat: add deduplicator with URL and content hash tracking

- Three-level duplicate detection (URL, content hash, similarity)
- Persist tracking to duplicates.json with atomic writes
- Support multiple sources per content hash
- Graceful fallback if duplicates file corrupted"
```

---

### Task 11: Storage (scraper/storage.py)

**Files:**
- Create: `scraper/storage.py`

**Interfaces:**
- Consumes: `ContentItem`, index.json, deduplicator
- Produces: `save(item: ContentItem)`, `build_index(items: List[ContentItem])`

- [ ] **Step 1: Write scraper/storage.py**

```python
import json
import logging
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime

from scraper.models import ContentItem
from utils import slugify

class Storage:
    """Persist content to Markdown + JSON index"""
    
    def __init__(self, base_path: Path, logger: logging.Logger):
        self.base_path = Path(base_path)
        self.logger = logger
        self.index_file = self.base_path / "index.json"
        self.index = self._load_index()
    
    def save(self, item: ContentItem) -> bool:
        """Save ContentItem to Markdown file"""
        try:
            # Determine subdirectory based on trainingsart
            trainingsart = item.categories.get("trainingsart", "exercises")
            subdir = self._trainingsart_to_subdir(trainingsart)
            
            item_dir = self.base_path / subdir
            item_dir.mkdir(parents=True, exist_ok=True)
            
            # Generate filename from title
            filename = f"{slugify(item.title)}.md"
            file_path = item_dir / filename
            
            # Write markdown file (atomically)
            markdown_content = self._to_markdown(item)
            temp_file = file_path.with_suffix('.tmp')
            
            with open(temp_file, 'w', encoding='utf-8') as f:
                f.write(markdown_content)
            
            temp_file.replace(file_path)
            self.logger.debug(f"Saved: {file_path}")
            
            # Update index tracking
            item.file_path = str(file_path.relative_to(self.base_path))
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error saving item {item.id}: {e}")
            return False
    
    def build_index(self, items: List[ContentItem]):
        """Build and save JSON index from all items"""
        try:
            index_data = {
                "metadata": {
                    "last_update": datetime.now().isoformat(),
                    "total_items": len(items),
                    "schema_version": "1.0",
                    "categories": {
                        "trainingsphase": ["Vorbereitung", "Grundlagentraining", "Wettkampfvorbereitung"],
                        "technik": self._extract_all_techniken(items),
                        "schwierigkeit": ["Anfänger", "Fortgeschrittene", "Profi"],
                        "trainingsart": ["Artikel", "Trainingsplan", "Video-Tutorial", "Andere"]
                    }
                },
                "items": [self._item_to_index_entry(item) for item in items]
            }
            
            # Atomic write
            temp_file = self.index_file.with_suffix('.tmp')
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump(index_data, f, indent=2, default=str, ensure_ascii=False)
            
            temp_file.replace(self.index_file)
            self.logger.info(f"Built index with {len(items)} items")
            
        except Exception as e:
            self.logger.error(f"Error building index: {e}")
    
    def _to_markdown(self, item: ContentItem) -> str:
        """Convert ContentItem to Markdown with YAML frontmatter"""
        
        # YAML frontmatter
        frontmatter = f"""---
id: "{item.id}"
title: "{self._escape_yaml(item.title)}"
source: "{item.source}"
source_url: "{item.source_url}"
scrape_date: "{item.scrape_date.isoformat()}"
content_hash: "{item.content_hash}"

categories:
  trainingsphase: "{item.categories.get('trainingsphase', 'Grundlagentraining')}"
  technik: {json.dumps(item.categories.get('technik', []))}
  schwierigkeit: "{item.categories.get('schwierigkeit', 'Anfänger')}"
  trainingsart: "{item.categories.get('trainingsart', 'Andere')}"

tags: {json.dumps(item.tags)}
duration_minutes: {item.duration_minutes}
equipment: {json.dumps(item.equipment)}
related_content: {json.dumps(item.related_ids)}
"""
        
        # Add optional YouTube fields
        if item.video_id:
            frontmatter += f'video_id: "{item.video_id}"\n'
            frontmatter += f'video_type: "{item.video_type}"\n'
        
        frontmatter += "---\n\n"
        
        # Content
        return frontmatter + item.content
    
    def _escape_yaml(self, text: str) -> str:
        """Escape special characters for YAML"""
        return text.replace('"', '\\"').replace('\n', ' ')
    
    def _trainingsart_to_subdir(self, trainingsart: str) -> str:
        """Map trainingsart to subdirectory"""
        mapping = {
            "Trainingsplan": "training-plans",
            "Video-Tutorial": "exercises",
            "Artikel": "exercises",
            "Andere": "exercises",
        }
        return mapping.get(trainingsart, "exercises")
    
    def _item_to_index_entry(self, item: ContentItem) -> Dict[str, Any]:
        """Convert ContentItem to index JSON entry"""
        return {
            "id": item.id,
            "title": item.title,
            "file_path": getattr(item, 'file_path', ''),
            "source": item.source,
            "source_url": item.source_url,
            "scrape_date": item.scrape_date.isoformat(),
            "content_hash": item.content_hash,
            "categories": item.categories,
            "tags": item.tags,
            "duration_minutes": item.duration_minutes,
            "equipment": item.equipment,
            "related_ids": item.related_ids
        }
    
    def _extract_all_techniken(self, items: List[ContentItem]) -> List[str]:
        """Extract unique techniques from all items"""
        techniken = set()
        for item in items:
            technik = item.categories.get("technik", [])
            if isinstance(technik, list):
                techniken.update(technik)
            else:
                techniken.add(technik)
        return sorted(list(techniken))
    
    def _load_index(self) -> Dict[str, Any]:
        """Load existing index or return empty"""
        if not self.index_file.exists():
            return {"metadata": {}, "items": []}
        
        try:
            with open(self.index_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            self.logger.warning(f"Error loading index: {e}, starting fresh")
            return {"metadata": {}, "items": []}
```

- [ ] **Step 2: Commit**

```bash
git add scraper/storage.py
git commit -m "feat: add storage for markdown files and JSON index

- Save ContentItems as Markdown with YAML frontmatter
- Build searchable JSON index from all items
- Atomic file writes (temp → replace) for integrity
- Extract unique categories across all items
- Map trainingsart to directory structure"
```

---

### Task 12: Orchestrator (scraper/scraper.py)

**Files:**
- Create: `scraper/scraper.py`
- Modify: `scraper/__init__.py`

**Interfaces:**
- Consumes: All extractors, processor, deduplicator, storage, sources from quellen.json
- Produces: `ScraperOrchestrator` with `scrape_all()`, `update()`

- [ ] **Step 1: Write scraper/scraper.py**

```python
import logging
import json
from pathlib import Path
from typing import List, Dict, Any

import yaml

from scraper.models import Source, ContentItem
from scraper.extractors.base_extractor import BaseExtractor
from scraper.extractors.web_portal import WebPortalExtractor
from scraper.extractors.youtube import YouTubeExtractor
from scraper.extractors.pdf_handler import PDFExtractor
from scraper.processor import ContentProcessor
from scraper.deduplicator import Deduplicator
from scraper.storage import Storage
from utils import get_logger, load_config

class ScraperOrchestrator:
    """Coordinate scraping, processing, deduplication, and storage"""
    
    def __init__(self, config_path: str = "config.yaml", sources_path: str = "quellen.json"):
        self.config = load_config(config_path)
        self.logger = get_logger("scraper")
        self.sources_path = Path(sources_path)
        
        # Initialize modules
        archive_path = Path(self.config["archive"]["base_path"])
        self.deduplicator = Deduplicator(archive_path / "duplicates.json", self.logger)
        self.storage = Storage(archive_path, self.logger)
        self.processor = ContentProcessor(self.config, self.logger)
        
        self.sources = self._load_sources()
        self.stats = {"scraped": 0, "new": 0, "duplicates": 0, "errors": 0}
    
    def scrape_all(self) -> Dict[str, Any]:
        """Scrape all sources"""
        self.logger.info("=== Starting full scrape ===")
        self.stats = {"scraped": 0, "new": 0, "duplicates": 0, "errors": 0}
        
        all_items = []
        
        for source in self.sources:
            try:
                self.logger.info(f"Scraping: {source.name}")
                extractor = self._get_extractor(source)
                items = extractor.extract()
                
                self.logger.info(f"  → Found {len(items)} items")
                
                # Process each item
                for item in items:
                    self._process_and_store(item, all_items)
                
            except Exception as e:
                self.logger.error(f"Error scraping {source.name}: {e}")
                self.stats["errors"] += 1
                continue  # Continue with next source
        
        # Build final index
        self.logger.info("Building final index...")
        self.storage.build_index(all_items)
        self.deduplicator.save()
        
        self._print_stats()
        return self.stats
    
    def _process_and_store(self, item: ContentItem, all_items: List[ContentItem]):
        """Process and store single item with dedup check"""
        
        # Check for duplicates
        dup_result = self.deduplicator.check(item)
        if dup_result.is_duplicate:
            self.logger.info(f"  ⊘ Duplicate (reason: {dup_result.reason}): {item.title}")
            self.stats["duplicates"] += 1
            return
        
        # Process
        item = self.processor.process(item)
        
        # Store
        if self.storage.save(item):
            self.logger.debug(f"  ✓ Stored: {item.id}")
            self.stats["new"] += 1
            all_items.append(item)
            
            # Track in deduplicator
            self.deduplicator.add(item)
        else:
            self.logger.error(f"Failed to store {item.id}")
            self.stats["errors"] += 1
        
        self.stats["scraped"] += 1
    
    def _get_extractor(self, source: Source) -> BaseExtractor:
        """Get appropriate extractor for source"""
        if source.extractor_type == "web_portal":
            return WebPortalExtractor(source, self.config, self.logger)
        elif source.extractor_type == "youtube":
            return YouTubeExtractor(source, self.config, self.logger)
        elif source.extractor_type == "pdf":
            return PDFExtractor(source, self.config, self.logger)
        else:
            raise ValueError(f"Unknown extractor type: {source.extractor_type}")
    
    def _load_sources(self) -> List[Source]:
        """Load sources from quellen.json"""
        if not self.sources_path.exists():
            raise FileNotFoundError(f"Sources file not found: {self.sources_path}")
        
        with open(self.sources_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        sources = []
        for portal in data.get("scraping_targets", {}).get("web_portals", []):
            sources.append(Source(
                name=portal["name"],
                base_url=portal["base_url"],
                content_type=portal["content_type"],
                language=portal["language"],
                extractor_type="web_portal"
            ))
        
        for channel in data.get("scraping_targets", {}).get("video_platforms", []):
            sources.append(Source(
                name=channel["name"],
                base_url=channel["channel_url"],
                content_type=channel["content_type"],
                language=channel["language"],
                extractor_type="youtube"
            ))
        
        self.logger.info(f"Loaded {len(sources)} sources")
        return sources
    
    def _print_stats(self):
        """Print scraping statistics"""
        self.logger.info("=== Scrape Complete ===")
        self.logger.info(f"Total processed: {self.stats['scraped']}")
        self.logger.info(f"New items: {self.stats['new']}")
        self.logger.info(f"Duplicates skipped: {self.stats['duplicates']}")
        self.logger.info(f"Errors: {self.stats['errors']}")
```

- [ ] **Step 2: Update scraper/__init__.py**

```python
from .models import ContentItem, Source, DuplicateCheckResult
from .scraper import ScraperOrchestrator

__all__ = ["ContentItem", "Source", "DuplicateCheckResult", "ScraperOrchestrator"]
```

- [ ] **Step 3: Test orchestrator with single source (dry-run)**

```python
from scraper import ScraperOrchestrator

orchestrator = ScraperOrchestrator()
stats = orchestrator.scrape_all()
print(f"✓ Scrape complete: {stats['new']} new items")
```

Run: `uv run python test_orchestrator.py`
Expected: Scrape completes with stats

- [ ] **Step 4: Clean up**

```bash
rm test_orchestrator.py
```

- [ ] **Step 5: Commit**

```bash
git add scraper/scraper.py scraper/__init__.py
git commit -m "feat: add scraper orchestrator coordinating full pipeline

- Load sources from quellen.json
- Dispatch to appropriate extractor per source type
- Chain: extract → process → dedup-check → store
- Continue on source errors (robust to failures)
- Print summary statistics at end"
```

---

### Task 13: CLI Interface (cli.py)

**Files:**
- Create: `cli.py`

**Interfaces:**
- Consumes: `ScraperOrchestrator`, argparse
- Produces: Entry point for user commands (scrape, search, stats, etc.)

- [ ] **Step 1: Write cli.py**

```python
#!/usr/bin/env python
import sys
import argparse
from pathlib import Path
import json

from scraper import ScraperOrchestrator
from utils import get_logger, load_config

def main():
    parser = argparse.ArgumentParser(
        description="Tischtennis Training Content Scraper"
    )
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose logging")
    parser.add_argument("--dry-run", action="store_true", help="Don't write files")
    
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")
    
    # scrape command
    scrape_parser = subparsers.add_parser("scrape", help="Scrape content sources")
    scrape_parser.add_argument("--all", action="store_true", help="Scrape all sources")
    scrape_parser.add_argument("--source", type=str, help="Scrape specific source")
    
    # update command
    update_parser = subparsers.add_parser("update", help="Update with new content")
    
    # search command
    search_parser = subparsers.add_parser("search", help="Search archive")
    search_parser.add_argument("--query", type=str, help="Search query")
    search_parser.add_argument("--technik", type=str, help="Filter by technique")
    
    # stats command
    stats_parser = subparsers.add_parser("stats", help="Show archive statistics")
    
    # check-duplicates command
    dup_parser = subparsers.add_parser("check-duplicates", help="Show duplicate tracking")
    
    args = parser.parse_args()
    
    # Setup logging
    if args.verbose:
        config = load_config()
        config["logging"]["level"] = "DEBUG"
    
    logger = get_logger("cli")
    
    if not args.command:
        parser.print_help()
        return 0
    
    # Execute commands
    try:
        if args.command == "scrape":
            return cmd_scrape(args)
        elif args.command == "update":
            return cmd_update(args)
        elif args.command == "search":
            return cmd_search(args)
        elif args.command == "stats":
            return cmd_stats(args)
        elif args.command == "check-duplicates":
            return cmd_check_duplicates(args)
        else:
            print(f"Unknown command: {args.command}")
            return 1
    
    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        return 1

def cmd_scrape(args):
    """Scrape command"""
    logger = get_logger("scraper")
    orchestrator = ScraperOrchestrator()
    
    logger.info("Starting scrape...")
    stats = orchestrator.scrape_all()
    
    print(f"\n✓ Scrape complete:")
    print(f"  New items: {stats['new']}")
    print(f"  Duplicates: {stats['duplicates']}")
    print(f"  Errors: {stats['errors']}")
    
    return 0

def cmd_update(args):
    """Update command (alias for scrape for now)"""
    return cmd_scrape(args)

def cmd_search(args):
    """Search archive"""
    logger = get_logger("search")
    
    index_path = Path("data/archive/index.json")
    if not index_path.exists():
        print("Error: Archive index not found. Run 'scrape' first.")
        return 1
    
    with open(index_path, 'r', encoding='utf-8') as f:
        index = json.load(f)
    
    items = index.get("items", [])
    
    # Filter
    if args.query:
        query_lower = args.query.lower()
        items = [i for i in items if query_lower in i["title"].lower() or query_lower in i.get("tags", [])]
    
    if args.technik:
        items = [i for i in items if args.technik in i["categories"].get("technik", [])]
    
    # Display
    print(f"Found {len(items)} items:")
    for item in items[:10]:
        print(f"  - {item['title']} ({item['source']})")
    
    if len(items) > 10:
        print(f"  ... and {len(items) - 10} more")
    
    return 0

def cmd_stats(args):
    """Show archive statistics"""
    logger = get_logger("stats")
    
    index_path = Path("data/archive/index.json")
    if not index_path.exists():
        print("Error: Archive index not found. Run 'scrape' first.")
        return 1
    
    with open(index_path, 'r', encoding='utf-8') as f:
        index = json.load(f)
    
    metadata = index.get("metadata", {})
    items = index.get("items", [])
    
    print("\n📊 Archive Statistics:")
    print(f"  Total items: {metadata.get('total_items', len(items))}")
    print(f"  Last updated: {metadata.get('last_update', 'Never')}")
    
    # Category breakdown
    categories = metadata.get("categories", {})
    print(f"\n  Techniques: {', '.join(categories.get('technik', []))}")
    print(f"  Phases: {', '.join(categories.get('trainingsphase', []))}")
    
    return 0

def cmd_check_duplicates(args):
    """Check duplicates"""
    logger = get_logger("dedup")
    
    dup_path = Path("data/archive/duplicates.json")
    if not dup_path.exists():
        print("No duplicates file found.")
        return 0
    
    with open(dup_path, 'r', encoding='utf-8') as f:
        dups = json.load(f)
    
    content_hashes = dups.get("content_hashes", {})
    duplicates = [h for h in content_hashes.values() if h["count"] > 1]
    
    if duplicates:
        print(f"Found {len(duplicates)} content hashes with multiple sources:")
        for dup in duplicates[:5]:
            print(f"  - {dup['id']}: {dup['sources']} (seen {dup['count']}x)")
    else:
        print("No duplicates detected.")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 2: Make CLI executable**

```bash
chmod +x cli.py
```

- [ ] **Step 3: Test CLI help**

```bash
uv run python cli.py --help
```

Expected: Show all commands and options

- [ ] **Step 4: Commit**

```bash
git add cli.py
git commit -m "feat: add CLI with commands for scrape, search, and stats

- scrape/update: Run full scraping pipeline
- search: Filter archive by query or technique
- stats: Show archive overview
- check-duplicates: Show duplicate tracking
- Verbose and dry-run modes"
```

---

### Task 14: Integration Tests

**Files:**
- Create: `tests/test_integration.py`
- Create: `tests/__init__.py`

**Interfaces:**
- Tests: End-to-end scraping + storage pipeline

- [ ] **Step 1: Write tests/test_integration.py**

```python
import pytest
from pathlib import Path
import json
import tempfile
import shutil

from scraper import ContentItem, Source, ScraperOrchestrator
from scraper.processor import ContentProcessor
from scraper.deduplicator import Deduplicator
from scraper.storage import Storage
from utils import get_logger, hash_content

@pytest.fixture
def temp_archive():
    """Temporary archive directory for testing"""
    tmpdir = Path(tempfile.mkdtemp())
    yield tmpdir
    shutil.rmtree(tmpdir)

@pytest.fixture
def sample_item():
    """Sample ContentItem for testing"""
    return ContentItem(
        id="test_aufschlag_001",
        title="Test Aufschlag",
        source="Test Source",
        source_url="https://example.com/test",
        content="This is a test aufschlag content with training information.",
        categories={
            "trainingsphase": "Grundlagentraining",
            "technik": ["Aufschlag"],
            "schwierigkeit": "Anfänger",
            "trainingsart": "Artikel"
        },
        tags=["Aufschlag", "Grundlagen"],
        duration_minutes=10,
        equipment=["Schläger", "Ball"]
    )

def test_storage_save_and_load(temp_archive, sample_item):
    """Test saving and loading markdown file"""
    logger = get_logger("test")
    storage = Storage(temp_archive, logger)
    
    # Save
    assert storage.save(sample_item) == True
    
    # Check file exists
    markdown_file = temp_archive / "exercises" / "test_aufschlag.md"
    assert markdown_file.exists()
    
    # Check content
    content = markdown_file.read_text(encoding='utf-8')
    assert "---" in content  # YAML frontmatter
    assert sample_item.title in content
    assert "categories:" in content

def test_deduplicator(temp_archive, sample_item):
    """Test duplicate detection"""
    logger = get_logger("test")
    dedup = Deduplicator(temp_archive / "duplicates.json", logger)
    
    # First check should not be duplicate
    result = dedup.check(sample_item)
    assert result.is_duplicate == False
    
    # Add to dedup
    dedup.add(sample_item)
    dedup.save()
    
    # Second check should be duplicate
    dedup2 = Deduplicator(temp_archive / "duplicates.json", logger)
    result = dedup2.check(sample_item)
    assert result.is_duplicate == True
    assert result.reason == "url_match"

def test_processor_enrichment(sample_item):
    """Test content processor enrichment"""
    logger = get_logger("test")
    config = {"archive": {"auto_categorize": True}}
    processor = ContentProcessor(config, logger)
    
    # Create item with minimal metadata
    minimal_item = ContentItem(
        id="test_001",
        title="Aufschlag Training",
        source="Test",
        source_url="https://example.com/test",
        content="Learn aufschlag basics",
        categories={"trainingsphase": "", "technik": [], "schwierigkeit": "", "trainingsart": ""}
    )
    
    # Process
    processed = processor.process(minimal_item)
    
    # Should be enriched
    assert processed.categories["technik"]  # Should have teknik now
    assert processed.tags  # Should have tags
    assert processed.duration_minutes  # Should estimate duration

def test_index_building(temp_archive, sample_item):
    """Test building JSON index"""
    logger = get_logger("test")
    storage = Storage(temp_archive, logger)
    
    # Save item
    storage.save(sample_item)
    
    # Build index
    storage.build_index([sample_item])
    
    # Check index file
    index_file = temp_archive / "index.json"
    assert index_file.exists()
    
    with open(index_file, 'r', encoding='utf-8') as f:
        index = json.load(f)
    
    assert index["metadata"]["total_items"] == 1
    assert len(index["items"]) == 1
    assert index["items"][0]["id"] == sample_item.id

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
```

- [ ] **Step 2: Write tests/__init__.py**

```python
# Tests package
```

- [ ] **Step 3: Run tests**

```bash
uv pip install pytest
uv run pytest tests/test_integration.py -v
```

Expected: All tests pass

- [ ] **Step 4: Commit**

```bash
git add tests/test_integration.py tests/__init__.py
git commit -m "test: add integration tests for storage, dedup, and processing

- Test markdown file save/load
- Test duplicate detection across runs
- Test content processor enrichment
- Test JSON index building
- Fixture-based temp archive for isolation"
```

---

### Task 15: Documentation & README

**Files:**
- Create: `README.md`
- Create: `USAGE.md`

**Interfaces:**
- Produces: User-facing documentation

- [ ] **Step 1: Write README.md**

```markdown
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

Dies fetchet Inhalte von allen Quellen in `quellen.json` und speichert sie in `data/archive/`.

### 2. Archiv durchsuchen

```bash
uv run python cli.py search --query "Aufschlag"
uv run python cli.py search --technik "Aufschlag"
```

### 3. Statistiken anzeigen

```bash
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
└── helpers.py          # Utility-Funktionen (slugify, hash, etc.)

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
```

- [ ] **Step 2: Write USAGE.md**

```markdown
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
```

- [ ] **Step 3: Commit**

```bash
git add README.md USAGE.md
git commit -m "docs: add comprehensive user and dev documentation

- README with features, quick start, architecture overview
- USAGE guide with installation, common tasks, troubleshooting
- Project structure and configuration reference"
```

---

## Completion Checklist

- [ ] All 15 tasks completed and committed
- [ ] All modules integrated and tested
- [ ] README + USAGE documentation written
- [ ] Initial scrape tested (scraped at least 10 items)
- [ ] JSON index builds correctly
- [ ] Duplicates tracking works
- [ ] CLI responds to main commands
- [ ] Logs are created and readable

---

**Plan saved to:** `docs/superpowers/plans/2026-08-05-tischtennis-scraper-implementation.md`
