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
