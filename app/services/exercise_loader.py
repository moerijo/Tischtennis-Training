"""
Exercise Loader Service

Loads and provides access to exercises from the archive index.json file.
Handles gracefully missing archives and provides search/filtering capabilities.
"""

import json
from pathlib import Path
from typing import List, Dict, Optional

from app.config import Config


class ExerciseLoader:
    """
    Service to load exercises from archive index.json.

    Provides methods to:
    - Load all exercises or single exercises by ID
    - Search exercises by keyword
    - Filter exercises by level (difficulty) or technique

    Handles missing archives gracefully without raising exceptions.
    """

    def __init__(self, archive_path: Optional[str] = None):
        """
        Initialize ExerciseLoader.

        Args:
            archive_path: Path to archive directory. Defaults to Config.ARCHIVE_PATH
        """
        self.archive_path = Path(archive_path or Config.ARCHIVE_PATH)
        self._index_file = self.archive_path / "index.json"
        self._exercises_cache = None

    def load_all(self) -> List[Dict]:
        """
        Load all exercises from index.json.

        Returns:
            List of exercise dictionaries, or empty list if archive not found
        """
        if self._exercises_cache is not None:
            return self._exercises_cache

        try:
            if not self._index_file.exists():
                return []

            with open(self._index_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            exercises = data.get('items', [])
            self._exercises_cache = exercises
            return exercises

        except (FileNotFoundError, json.JSONDecodeError, IOError):
            return []

    def load_by_id(self, exercise_id: str) -> Optional[Dict]:
        """
        Load a single exercise by ID.

        Args:
            exercise_id: The exercise ID to load

        Returns:
            Exercise dictionary if found, None otherwise
        """
        exercises = self.load_all()

        for exercise in exercises:
            if exercise.get('id') == exercise_id:
                return exercise

        return None

    def search(self, query: str, limit: int = 20) -> List[Dict]:
        """
        Search exercises by keyword.

        Performs case-insensitive search in title and tags.

        Args:
            query: Search query (case-insensitive)
            limit: Maximum number of results to return (default: 20)

        Returns:
            List of matching exercise dictionaries
        """
        exercises = self.load_all()
        query_lower = query.lower().strip()

        if not query_lower:
            return exercises[:limit]

        results = []

        for exercise in exercises:
            # Search in title
            title = exercise.get('title', '').lower()
            if query_lower in title:
                results.append(exercise)
                continue

            # Search in tags
            tags = exercise.get('tags', [])
            for tag in tags:
                if query_lower in tag.lower():
                    results.append(exercise)
                    break

        return results[:limit]

    def filter_by_level(self, level: str) -> List[Dict]:
        """
        Filter exercises by difficulty level.

        Args:
            level: Level to filter by ('beginner' or 'advanced')
                  Maps to: 'beginner' -> 'Anfänger', 'advanced' -> 'Fortgeschrittene' or 'Profi'

        Returns:
            List of exercises matching the level
        """
        exercises = self.load_all()
        level_lower = level.lower().strip()

        # Map provided level to archive schema levels
        if level_lower == 'beginner':
            archive_levels = ['Anfänger']
        elif level_lower == 'advanced':
            archive_levels = ['Fortgeschrittene', 'Profi']
        else:
            return []

        results = []

        for exercise in exercises:
            categories = exercise.get('categories', {})
            exercise_level = categories.get('schwierigkeit', '')

            if exercise_level in archive_levels:
                results.append(exercise)

        return results

    def filter_by_technique(self, technique: str) -> List[Dict]:
        """
        Filter exercises by technique.

        Args:
            technique: Technique to filter by (e.g., 'Beinarbeit', 'Taktik', 'Toppin', 'Allgemein')

        Returns:
            List of exercises with the specified technique
        """
        exercises = self.load_all()
        technique_lower = technique.lower().strip()

        if not technique_lower:
            return []

        results = []

        for exercise in exercises:
            categories = exercise.get('categories', {})
            techniques = categories.get('technik', [])

            # techniques can be a single string or a list of strings
            if isinstance(techniques, str):
                techniques = [techniques]

            for tech in techniques:
                if technique_lower in tech.lower():
                    results.append(exercise)
                    break

        return results
