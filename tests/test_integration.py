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
    assert processed.categories["technik"]  # Should have technik now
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
