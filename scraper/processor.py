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
