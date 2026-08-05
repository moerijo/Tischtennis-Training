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
