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
