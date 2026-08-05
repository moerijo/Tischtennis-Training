"""
Tests for ExerciseLoader service.
"""

import json
import pytest
from pathlib import Path
from unittest.mock import Mock, patch, mock_open

from app.services.exercise_loader import ExerciseLoader


# Mock data for testing
MOCK_INDEX_DATA = {
    "items": [
        {
            "id": "test_exercise_1",
            "title": "Beinarbeit Training",
            "source": "Test Source",
            "tags": ["Beinarbeit", "Aufschlag"],
            "categories": {
                "schwierigkeit": "Anfänger",
                "technik": ["Beinarbeit"]
            },
            "duration_minutes": 10
        },
        {
            "id": "test_exercise_2",
            "title": "Taktik Workshop",
            "source": "Test Source",
            "tags": ["Taktik", "Strategie"],
            "categories": {
                "schwierigkeit": "Fortgeschrittene",
                "technik": ["Taktik"]
            },
            "duration_minutes": 20
        },
        {
            "id": "test_exercise_3",
            "title": "Toppin Technique",
            "source": "Test Source",
            "tags": ["Toppin", "Allgemein"],
            "categories": {
                "schwierigkeit": "Profi",
                "technik": ["Toppin", "Allgemein"]
            },
            "duration_minutes": 15
        },
        {
            "id": "test_exercise_4",
            "title": "Koordination Basics",
            "source": "Test Source",
            "tags": ["Allgemein"],
            "categories": {
                "schwierigkeit": "Anfänger",
                "technik": ["Allgemein"]
            },
            "duration_minutes": 5
        }
    ]
}


@pytest.fixture
def mock_archive_path(tmp_path):
    """Create a temporary archive directory with mock index.json"""
    archive_dir = tmp_path / "data" / "archive"
    archive_dir.mkdir(parents=True)

    index_file = archive_dir / "index.json"
    with open(index_file, 'w', encoding='utf-8') as f:
        json.dump(MOCK_INDEX_DATA, f)

    return str(archive_dir)


@pytest.fixture
def exercise_loader(mock_archive_path):
    """Create ExerciseLoader with mock archive"""
    return ExerciseLoader(archive_path=mock_archive_path)


class TestLoadAll:
    """Tests for load_all() method"""

    def test_load_all_returns_all_exercises(self, exercise_loader):
        """Test that load_all returns all exercises from index.json"""
        exercises = exercise_loader.load_all()

        assert len(exercises) == 4
        assert exercises[0]["id"] == "test_exercise_1"
        assert exercises[1]["id"] == "test_exercise_2"

    def test_load_all_caches_results(self, exercise_loader):
        """Test that load_all caches results on second call"""
        exercises1 = exercise_loader.load_all()
        exercises2 = exercise_loader.load_all()

        # Should return same list reference (cached)
        assert exercises1 is exercises2

    def test_load_all_missing_archive_returns_empty(self):
        """Test that load_all returns empty list for missing archive"""
        loader = ExerciseLoader(archive_path="/nonexistent/path")
        exercises = loader.load_all()

        assert exercises == []

    def test_load_all_no_exception_on_missing_archive(self):
        """Test that missing archive doesn't raise exception"""
        loader = ExerciseLoader(archive_path="/nonexistent/path")

        # Should not raise any exception
        try:
            loader.load_all()
        except Exception:
            pytest.fail("load_all() should not raise exception for missing archive")


class TestLoadById:
    """Tests for load_by_id() method"""

    def test_load_by_id_returns_exercise(self, exercise_loader):
        """Test that load_by_id returns correct exercise"""
        exercise = exercise_loader.load_by_id("test_exercise_1")

        assert exercise is not None
        assert exercise["id"] == "test_exercise_1"
        assert exercise["title"] == "Beinarbeit Training"

    def test_load_by_id_returns_none_for_nonexistent(self, exercise_loader):
        """Test that load_by_id returns None for non-existent ID"""
        exercise = exercise_loader.load_by_id("nonexistent_id")

        assert exercise is None

    def test_load_by_id_different_exercises(self, exercise_loader):
        """Test load_by_id with different exercise IDs"""
        ex1 = exercise_loader.load_by_id("test_exercise_2")
        ex2 = exercise_loader.load_by_id("test_exercise_3")

        assert ex1["title"] == "Taktik Workshop"
        assert ex2["title"] == "Toppin Technique"


class TestSearch:
    """Tests for search() method"""

    def test_search_by_title(self, exercise_loader):
        """Test search by exercise title (case-insensitive)"""
        results = exercise_loader.search("Beinarbeit")

        assert len(results) == 1
        assert results[0]["id"] == "test_exercise_1"

    def test_search_case_insensitive(self, exercise_loader):
        """Test search is case-insensitive"""
        results1 = exercise_loader.search("beinarbeit")
        results2 = exercise_loader.search("BEINARBEIT")

        assert len(results1) == 1
        assert len(results2) == 1
        assert results1[0]["id"] == results2[0]["id"]

    def test_search_by_tag(self, exercise_loader):
        """Test search by tag"""
        results = exercise_loader.search("taktik")

        assert len(results) == 1
        assert results[0]["id"] == "test_exercise_2"

    def test_search_with_limit(self, exercise_loader):
        """Test search respects limit parameter"""
        # Search for "a" which appears in multiple titles/tags
        results = exercise_loader.search("a", limit=2)

        assert len(results) <= 2

    def test_search_empty_query_returns_all(self, exercise_loader):
        """Test that empty query returns all exercises"""
        results = exercise_loader.search("", limit=10)

        assert len(results) == 4

    def test_search_no_matches(self, exercise_loader):
        """Test search with no matches returns empty list"""
        results = exercise_loader.search("nonexistent_keyword")

        assert len(results) == 0


class TestFilterByLevel:
    """Tests for filter_by_level() method"""

    def test_filter_by_level_beginner(self, exercise_loader):
        """Test filter by beginner level"""
        results = exercise_loader.filter_by_level("beginner")

        assert len(results) == 2
        assert results[0]["id"] == "test_exercise_1"
        assert results[1]["id"] == "test_exercise_4"

    def test_filter_by_level_advanced(self, exercise_loader):
        """Test filter by advanced level"""
        results = exercise_loader.filter_by_level("advanced")

        assert len(results) == 2
        # Should include both Fortgeschrittene and Profi levels
        ids = [ex["id"] for ex in results]
        assert "test_exercise_2" in ids  # Fortgeschrittene
        assert "test_exercise_3" in ids  # Profi

    def test_filter_by_level_case_insensitive(self, exercise_loader):
        """Test filter by level is case-insensitive"""
        results1 = exercise_loader.filter_by_level("BEGINNER")
        results2 = exercise_loader.filter_by_level("Beginner")

        assert len(results1) == 2
        assert len(results2) == 2

    def test_filter_by_level_invalid_level(self, exercise_loader):
        """Test filter with invalid level returns empty list"""
        results = exercise_loader.filter_by_level("invalid_level")

        assert results == []


class TestFilterByTechnique:
    """Tests for filter_by_technique() method"""

    def test_filter_by_technique_beinarbeit(self, exercise_loader):
        """Test filter by Beinarbeit technique"""
        results = exercise_loader.filter_by_technique("Beinarbeit")

        assert len(results) == 1
        assert results[0]["id"] == "test_exercise_1"

    def test_filter_by_technique_allgemein(self, exercise_loader):
        """Test filter by Allgemein technique"""
        results = exercise_loader.filter_by_technique("Allgemein")

        assert len(results) == 2
        ids = [ex["id"] for ex in results]
        assert "test_exercise_3" in ids
        assert "test_exercise_4" in ids

    def test_filter_by_technique_case_insensitive(self, exercise_loader):
        """Test filter by technique is case-insensitive"""
        results1 = exercise_loader.filter_by_technique("taktik")
        results2 = exercise_loader.filter_by_technique("TAKTIK")

        assert len(results1) == 1
        assert len(results2) == 1
        assert results1[0]["id"] == results2[0]["id"]

    def test_filter_by_technique_partial_match(self, exercise_loader):
        """Test filter by partial technique name"""
        results = exercise_loader.filter_by_technique("arbeit")

        # Should find Beinarbeit
        assert len(results) == 1
        assert results[0]["id"] == "test_exercise_1"

    def test_filter_by_technique_nonexistent(self, exercise_loader):
        """Test filter with non-existent technique returns empty list"""
        results = exercise_loader.filter_by_technique("nonexistent_technique")

        assert results == []

    def test_filter_by_technique_empty_query(self, exercise_loader):
        """Test filter with empty query returns empty list"""
        results = exercise_loader.filter_by_technique("")

        assert results == []
