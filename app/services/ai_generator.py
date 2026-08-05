"""
AI Session Generator Service

Generates training sessions using LLMs (Claude, GPT-4, Gemini).
Implements graceful fallback to rule-based generator if AI is unavailable.
"""

import json
import logging
import re
from typing import Dict, List, Optional
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError

from app.services.exercise_loader import ExerciseLoader
from app.services.generator_service import SessionGenerator
from app.services.api_key_manager import APIKeyManager

logger = logging.getLogger(__name__)


class AISessionGenerator:
    """
    AI-powered Session Generator Service.

    Generates 60-minute training sessions using LLMs (Claude, GPT-4, Gemini).
    Falls back gracefully to rule-based generator if:
    - No API key configured for trainer
    - API call timeout/error
    - Invalid response format
    - No exercises available

    Supports 3 providers:
    - 'claude': Anthropic Claude 3.5 Sonnet
    - 'gpt4': OpenAI GPT-4 Turbo
    - 'gemini': Google Gemini 2.0 Flash
    """

    # AI provider mapping
    PROVIDERS = {
        'claude': 'anthropic',
        'gpt4': 'openai',
        'gemini': 'google'
    }

    # Model definitions
    MODELS = {
        'claude': 'claude-haiku-4-5-20251001',
        'gpt4': 'gpt-5.6-luna',
        'gemini': 'gemini-3-flash-preview'
    }

    def __init__(
        self,
        exercise_loader: ExerciseLoader,
        api_key_manager: APIKeyManager,
        session_generator: SessionGenerator
    ):
        """
        Initialize AISessionGenerator with dependencies.

        Args:
            exercise_loader: ExerciseLoader instance
            api_key_manager: APIKeyManager instance for retrieving API keys
            session_generator: SessionGenerator instance for rule-based fallback
        """
        self.exercise_loader = exercise_loader
        self.api_key_manager = api_key_manager
        self.session_generator = session_generator

    def generate_session(
        self,
        trainer_id: str,
        level: str,
        provider: str,
        focus_techniques: Optional[List[str]] = None
    ) -> Dict:
        """
        Generate a training session using AI or fallback to rule-based.

        Args:
            trainer_id: Trainer's unique identifier (UUID string)
            level: Difficulty level ('beginner' or 'advanced')
            provider: AI provider ('claude', 'gpt4', or 'gemini')
            focus_techniques: Optional list of techniques to focus on

        Returns:
            Dictionary containing:
            - session_id: Unique session identifier
            - level: Difficulty level
            - total_minutes: Total duration (60)
            - created_at: Creation timestamp
            - phases: List of phase dictionaries with exercises
            - ai_generated: Boolean indicating if AI or rule-based

        Raises:
            ValueError: If level is invalid
        """
        # Validate level
        level_lower = level.lower().strip()
        if level_lower not in ['beginner', 'advanced']:
            raise ValueError(f"Invalid level: {level}. Must be 'beginner' or 'advanced'")

        # Validate provider
        provider_lower = provider.lower().strip()
        if provider_lower not in self.PROVIDERS:
            raise ValueError(
                f"Invalid provider: {provider}. Must be one of {list(self.PROVIDERS.keys())}"
            )

        # Try to get API key
        api_key = self.api_key_manager.get_key(trainer_id, provider_lower)

        if not api_key:
            logger.info(
                f"No API key found for trainer {trainer_id} / {provider_lower}, "
                "using rule-based generator"
            )
            return self._fallback_to_rule_based(level_lower, focus_techniques)

        # Try AI generation
        try:
            session = self._call_ai_provider(
                api_key,
                provider_lower,
                level_lower,
                focus_techniques
            )

            if session:
                session['ai_generated'] = True
                return session

            # Fallback if AI returned None (parsing failed)
            logger.warning(
                f"AI generation failed for {provider_lower}, "
                "falling back to rule-based generator"
            )
            return self._fallback_to_rule_based(level_lower, focus_techniques)

        except Exception as e:
            logger.error(
                f"AI generation error for {provider_lower}: {type(e).__name__}. "
                "Falling back to rule-based generator."
            )
            return self._fallback_to_rule_based(level_lower, focus_techniques)

    def _call_ai_provider(
        self,
        api_key: str,
        provider: str,
        level: str,
        focus_techniques: Optional[List[str]] = None
    ) -> Optional[Dict]:
        """
        Call the appropriate AI provider.

        Args:
            api_key: Decrypted API key
            provider: Provider identifier ('claude', 'gpt4', 'gemini')
            level: Difficulty level
            focus_techniques: Optional technique focus

        Returns:
            Session dictionary if successful, None if parsing failed
        """
        if provider == 'claude':
            return self._call_claude(api_key, level, focus_techniques)
        elif provider == 'gpt4':
            return self._call_gpt4(api_key, level, focus_techniques)
        elif provider == 'gemini':
            return self._call_gemini(api_key, level, focus_techniques)

        return None

    def _call_claude(
        self,
        api_key: str,
        level: str,
        focus_techniques: Optional[List[str]] = None
    ) -> Optional[Dict]:
        """
        Call Anthropic Claude API.

        Args:
            api_key: Claude API key
            level: Difficulty level
            focus_techniques: Optional technique focus

        Returns:
            Session dictionary if successful, None if parsing failed

        Raises:
            Exception: API errors
        """
        try:
            from anthropic import Anthropic, APIError
        except ImportError:
            logger.error("anthropic package not installed")
            return None

        try:
            client = Anthropic(api_key=api_key, timeout=30.0)

            prompt = self._build_prompt(level, focus_techniques)

            message = client.messages.create(
                model=self.MODELS['claude'],
                max_tokens=2000,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                timeout=30.0
            )

            # Extract response text
            if not message.content or not message.content[0].text:
                logger.error("Claude returned empty response")
                return None

            response_text = message.content[0].text
            return self._parse_response(response_text, level)

        except APIError as e:
            logger.error(f"Claude API error: {type(e).__name__}")
            raise
        except Exception as e:
            logger.error(f"Claude call failed: {type(e).__name__}: {str(e)}")
            raise

    def _call_gpt4(
        self,
        api_key: str,
        level: str,
        focus_techniques: Optional[List[str]] = None
    ) -> Optional[Dict]:
        """
        Call OpenAI GPT-4 API.

        Args:
            api_key: OpenAI API key
            level: Difficulty level
            focus_techniques: Optional technique focus

        Returns:
            Session dictionary if successful, None if parsing failed

        Raises:
            Exception: API errors
        """
        try:
            from openai import OpenAI, APIError
        except ImportError:
            logger.error("openai package not installed")
            return None

        try:
            client = OpenAI(api_key=api_key, timeout=30.0)

            prompt = self._build_prompt(level, focus_techniques)

            response = client.chat.completions.create(
                model=self.MODELS['gpt4'],
                max_tokens=2000,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                timeout=30.0
            )

            # Extract response text
            if not response.choices or not response.choices[0].message.content:
                logger.error("GPT-4 returned empty response")
                return None

            response_text = response.choices[0].message.content
            return self._parse_response(response_text, level)

        except APIError as e:
            logger.error(f"GPT-4 API error: {type(e).__name__}")
            raise
        except Exception as e:
            logger.error(f"GPT-4 call failed: {type(e).__name__}: {str(e)}")
            raise

    def _call_gemini(
        self,
        api_key: str,
        level: str,
        focus_techniques: Optional[List[str]] = None
    ) -> Optional[Dict]:
        """
        Call Google Gemini API.

        Args:
            api_key: Google API key
            level: Difficulty level
            focus_techniques: Optional technique focus

        Returns:
            Session dictionary if successful, None if parsing failed

        Raises:
            Exception: API errors
        """
        try:
            import google.generativeai as genai
        except ImportError:
            logger.error("google-generativeai package not installed")
            return None

        try:
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel(self.MODELS['gemini'])

            prompt = self._build_prompt(level, focus_techniques)

            # Execute with timeout using ThreadPoolExecutor
            with ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(model.generate_content, prompt)
                try:
                    response = future.result(timeout=30)
                except FuturesTimeoutError:
                    logger.error("Gemini API call timed out after 30 seconds")
                    raise TimeoutError("Gemini API call exceeded 30 second timeout")

            # Extract response text
            if not response.text:
                logger.error("Gemini returned empty response")
                return None

            response_text = response.text
            return self._parse_response(response_text, level)

        except Exception as e:
            logger.error(f"Gemini call failed: {type(e).__name__}: {str(e)}")
            raise

    def _build_prompt(
        self,
        level: str,
        focus_techniques: Optional[List[str]] = None
    ) -> str:
        """
        Build AI prompt for session generation.

        Args:
            level: Difficulty level ('beginner' or 'advanced')
            focus_techniques: Optional technique focus

        Returns:
            Formatted prompt string
        """
        # Map level to human-readable
        level_name = "Anfänger" if level == "beginner" else "Fortgeschrittene"

        # Build techniques string
        techniques_str = ""
        if focus_techniques:
            techniques_str = ", ".join(focus_techniques)
        else:
            techniques_str = "Allgemein"

        prompt = f"""Du bist ein erfahrener Tischtennis-Trainer-Assistent. Generiere einen 60-Minuten Trainingsplan für {level_name} Spieler mit Fokus auf {techniques_str}.

Phasenstruktur (MUSS streng eingehalten werden):
- Aufwärmen: 10 Minuten
- Technik: 25 Minuten
- Systemübungen: 20 Minuten
- Abwärmen: 5 Minuten
TOTAL: 60 Minuten

Generiere realistisches und effektives Training. Antworte AUSSCHLIESSLICH im folgenden JSON-Format (keine weiteren Erklärungen):

{{
  "phases": [
    {{
      "phase": "warmup",
      "duration_minutes": 10,
      "exercises": [
        {{
          "title": "Übungs Titel",
          "duration_minutes": 10,
          "instructions": "Kurze Anweisung"
        }}
      ],
      "notes": "Allgemeine Notizen für Phase"
    }},
    {{
      "phase": "technique",
      "duration_minutes": 25,
      "exercises": [
        {{
          "title": "Übungs Titel",
          "duration_minutes": 13,
          "instructions": "Kurze Anweisung"
        }},
        {{
          "title": "Übungs Titel",
          "duration_minutes": 12,
          "instructions": "Kurze Anweisung"
        }}
      ],
      "notes": "Allgemeine Notizen für Phase"
    }},
    {{
      "phase": "systems",
      "duration_minutes": 20,
      "exercises": [
        {{
          "title": "Übungs Titel",
          "duration_minutes": 10,
          "instructions": "Kurze Anweisung"
        }},
        {{
          "title": "Übungs Titel",
          "duration_minutes": 10,
          "instructions": "Kurze Anweisung"
        }}
      ],
      "notes": "Allgemeine Notizen für Phase"
    }},
    {{
      "phase": "cooldown",
      "duration_minutes": 5,
      "exercises": [
        {{
          "title": "Übungs Titel",
          "duration_minutes": 5,
          "instructions": "Kurze Anweisung"
        }}
      ],
      "notes": "Allgemeine Notizen für Phase"
    }}
  ]
}}

WICHTIG: Summe aller exercises pro Phase MUSS der phase duration_minutes entsprechen.
WICHTIG: Antwort MUSS valid JSON sein - keine Code Blöcke, keine zusätzlichen Texte."""

        return prompt

    def _parse_response(
        self,
        response_text: str,
        level: str
    ) -> Optional[Dict]:
        """
        Parse AI response and convert to session format.

        Args:
            response_text: AI response text
            level: Difficulty level

        Returns:
            Session dictionary if valid, None if parsing failed
        """
        try:
            # Extract JSON from response (handle markdown code blocks)
            json_str = response_text.strip()

            # Remove markdown code blocks if present
            if json_str.startswith("```"):
                json_str = json_str.split("```")[1]
                if json_str.startswith("json"):
                    json_str = json_str[4:]
                json_str = json_str.strip()

            # Parse JSON
            data = json.loads(json_str)

            if "phases" not in data or not isinstance(data["phases"], list):
                logger.error("Invalid response structure: missing phases")
                return None

            phases = data["phases"]

            # Validate structure
            if len(phases) != 4:
                logger.error(f"Invalid number of phases: expected 4, got {len(phases)}")
                return None

            # Validate and convert phases
            converted_phases = []
            total_minutes = 0

            expected_phases = ["warmup", "technique", "systems", "cooldown"]
            expected_durations = [10, 25, 20, 5]

            for idx, phase_data in enumerate(phases):
                expected_name = expected_phases[idx]
                expected_duration = expected_durations[idx]

                phase_name = phase_data.get("phase", "").lower()
                phase_duration = phase_data.get("duration_minutes", 0)

                # Validate phase name and duration
                if phase_name != expected_name:
                    logger.error(
                        f"Phase {idx}: expected '{expected_name}', got '{phase_name}'"
                    )
                    return None

                if phase_duration != expected_duration:
                    logger.error(
                        f"Phase '{phase_name}': expected {expected_duration} min, "
                        f"got {phase_duration} min"
                    )
                    return None

                # Parse exercises
                exercises = phase_data.get("exercises", [])

                if not exercises:
                    logger.error(f"Phase '{phase_name}' has no exercises")
                    return None

                # Validate exercise durations sum to phase duration
                exercises_total = sum(
                    ex.get("duration_minutes", 0) for ex in exercises
                )

                if exercises_total != phase_duration:
                    logger.error(
                        f"Phase '{phase_name}': exercises total "
                        f"{exercises_total} min, expected {phase_duration} min"
                    )
                    return None

                # Convert to SessionGenerator format
                converted_exercises = []

                for exercise in exercises:
                    converted_exercises.append({
                        "id": exercise.get("title", "").lower().replace(" ", "_"),
                        "title": exercise.get("title", "Untitled"),
                        "source": "AI Generated",
                        "duration_minutes": exercise.get("duration_minutes", 0),
                        "original_duration_minutes": exercise.get("duration_minutes", 0)
                    })

                converted_phases.append({
                    "name": phase_name,
                    "duration_minutes": phase_duration,
                    "exercises": converted_exercises
                })

                total_minutes += phase_duration

            # Validate total
            if total_minutes != 60:
                logger.error(
                    f"Invalid total duration: expected 60 min, got {total_minutes} min"
                )
                return None

            # Build session
            import uuid
            from datetime import datetime, timezone

            session = {
                "session_id": str(uuid.uuid4()),
                "level": level,
                "total_minutes": 60,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "phases": converted_phases
            }

            logger.info("Successfully parsed AI response into session")
            return session

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON from response: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Response parsing error: {type(e).__name__}: {str(e)}")
            return None

    def _fallback_to_rule_based(
        self,
        level: str,
        focus_techniques: Optional[List[str]] = None
    ) -> Dict:
        """
        Fallback to rule-based session generator.

        This is NOT an error condition - graceful degradation is by design.

        Args:
            level: Difficulty level
            focus_techniques: Optional technique focus

        Returns:
            Session dictionary from rule-based generator
        """
        session = self.session_generator.generate_session(
            level=level,
            focus_techniques=focus_techniques
        )

        # Mark as not AI generated
        session['ai_generated'] = False

        return session
