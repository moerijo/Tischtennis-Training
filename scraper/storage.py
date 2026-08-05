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
