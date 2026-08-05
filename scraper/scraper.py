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
