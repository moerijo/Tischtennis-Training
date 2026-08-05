"""
Session Generator Service

Generates training sessions based on difficulty level and optional technique focus.
Uses rule-based algorithm to select and distribute exercises across 4 phases.
"""

import random
import uuid
from typing import List, Dict, Optional
from datetime import datetime, timezone

from app.services.exercise_loader import ExerciseLoader


class SessionGenerator:
    """
    Session Generator Service

    Generates 60-minute training sessions using a rule-based algorithm.

    Phases:
    - warmup: 10 minutes (Aufwärmen, Kondition)
    - technique: 25 minutes (Technik, Aufschlag)
    - systems: 20 minutes (Systemübungen)
    - cooldown: 5 minutes (Abwärmen)

    Features:
    - Filter exercises by difficulty level (beginner/advanced)
    - Optional focus on specific techniques
    - Balanced exercise selection per phase
    - Time distribution across exercises
    """

    # Phase definitions: (name, duration_minutes, keywords)
    PHASES = [
        ("warmup", 10, ["Aufwärmen", "Kondition", "Warm-up"]),
        ("technique", 25, ["Technik", "Aufschlag", "Ballkontrolle"]),
        ("systems", 20, ["Systemübungen", "Spiel"]),
        ("cooldown", 5, ["Abwärmen", "Cool-down"]),
    ]

    def __init__(self, exercise_loader: ExerciseLoader):
        """
        Initialize SessionGenerator with ExerciseLoader.

        Args:
            exercise_loader: ExerciseLoader instance for loading exercises
        """
        self.exercise_loader = exercise_loader

    def generate_session(
        self,
        level: str,
        focus_techniques: Optional[List[str]] = None
    ) -> Dict:
        """
        Generate a 60-minute training session.

        Args:
            level: Difficulty level ('beginner' or 'advanced')
            focus_techniques: Optional list of techniques to focus on

        Returns:
            Dictionary containing:
            - session_id: Unique session identifier
            - level: Difficulty level
            - total_minutes: Total duration (60)
            - created_at: Creation timestamp
            - phases: List of phase dictionaries with exercises
        """
        # Validate level
        level_lower = level.lower().strip()
        if level_lower not in ['beginner', 'advanced']:
            raise ValueError(f"Invalid level: {level}. Must be 'beginner' or 'advanced'")

        # Load exercises for this level
        exercises = self.exercise_loader.filter_by_level(level_lower)

        if not exercises:
            raise ValueError(f"No exercises found for level: {level}")

        # Generate phases
        phases = []
        for phase_name, duration, keywords in self.PHASES:
            phase_exercises = self._select_exercises_for_phase(
                exercises,
                keywords,
                focus_techniques
            )

            # Distribute time across exercises
            phase_data = self._create_phase(
                phase_name,
                duration,
                phase_exercises
            )
            phases.append(phase_data)

        # Validate total duration
        total_minutes = sum(phase['duration_minutes'] for phase in phases)
        if total_minutes != 60:
            raise ValueError(f"Session duration must be 60 minutes, got {total_minutes}")

        return {
            "session_id": str(uuid.uuid4()),
            "level": level_lower,
            "total_minutes": 60,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "phases": phases
        }

    def _select_exercises_for_phase(
        self,
        exercises: List[Dict],
        keywords: List[str],
        focus_techniques: Optional[List[str]] = None
    ) -> List[Dict]:
        """
        Select 1-3 exercises for a phase based on keywords and optional technique focus.

        Args:
            exercises: List of all exercises for the level
            keywords: Keywords to match for this phase
            focus_techniques: Optional list of techniques to prioritize

        Returns:
            List of selected exercises
        """
        # Filter exercises by phase keywords
        phase_exercises = []
        for exercise in exercises:
            title = exercise.get('title', '').lower()
            tags = [tag.lower() for tag in exercise.get('tags', [])]

            # Check if any keyword matches
            for keyword in keywords:
                if keyword.lower() in title or keyword.lower() in tags:
                    phase_exercises.append(exercise)
                    break

        # Apply technique filter if provided
        if focus_techniques:
            filtered = []
            for exercise in phase_exercises:
                categories = exercise.get('categories', {})
                techniques = categories.get('technik', [])

                # Normalize techniques to list
                if isinstance(techniques, str):
                    techniques = [techniques]

                # Check if any focus technique matches
                for focus_tech in focus_techniques:
                    if any(focus_tech.lower() in tech.lower() for tech in techniques):
                        filtered.append(exercise)
                        break

            # Fall back to all phase exercises if filter was too restrictive
            if filtered:
                phase_exercises = filtered

        # If no matching exercises found, use any exercises from the level
        if not phase_exercises:
            phase_exercises = exercises

        # Select 1-3 exercises randomly
        num_exercises = min(random.randint(1, 3), len(phase_exercises))
        selected = random.sample(phase_exercises, num_exercises)

        return selected

    def _create_phase(
        self,
        phase_name: str,
        duration: int,
        exercises: List[Dict]
    ) -> Dict:
        """
        Create a phase dictionary with time-distributed exercises.

        Args:
            phase_name: Name of the phase
            duration: Duration in minutes for this phase
            exercises: List of exercises for this phase

        Returns:
            Phase dictionary with exercises and duration
        """
        if not exercises:
            raise ValueError(f"No exercises for phase: {phase_name}")

        # Distribute time equally across exercises
        num_exercises = len(exercises)
        time_per_exercise = duration // num_exercises
        remainder = duration % num_exercises

        phase_exercises = []
        for idx, exercise in enumerate(exercises):
            # Add extra minute to first exercise(s) if there's remainder
            extra_minute = 1 if idx < remainder else 0
            exercise_duration = time_per_exercise + extra_minute

            phase_exercises.append({
                "id": exercise.get('id'),
                "title": exercise.get('title'),
                "source": exercise.get('source'),
                "duration_minutes": exercise_duration,
                "original_duration_minutes": exercise.get('duration_minutes')
            })

        return {
            "name": phase_name,
            "duration_minutes": duration,
            "exercises": phase_exercises
        }
