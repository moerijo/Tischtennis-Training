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
