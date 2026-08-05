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
