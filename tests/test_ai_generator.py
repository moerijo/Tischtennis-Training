"""
Tests for AISessionGenerator service.

Tests AI session generation with multiple providers (Claude, GPT-4, Gemini)
and graceful fallback to rule-based generator.
"""

import json
import pytest
import copy
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timezone

from app.services.ai_generator import AISessionGenerator
from app.services.exercise_loader import ExerciseLoader
from app.services.generator_service import SessionGenerator
from app.services.api_key_manager import APIKeyManager


# Mock exercise loader
@pytest.fixture
def mock_exercise_loader():
    """Create a mock exercise loader."""
    loader = Mock(spec=ExerciseLoader)
    loader.filter_by_level.return_value = [
        {
            "id": "warmup_1",
            "title": "Aufwärmen",
            "source": "Test",
            "tags": ["Aufwärmen"],
            "categories": {"schwierigkeit": "Anfänger", "technik": ["Allgemein"]},
            "duration_minutes": 10
        }
    ]
    return loader


# Mock session generator
@pytest.fixture
def mock_session_generator():
    """Create a mock session generator."""
    generator = Mock(spec=SessionGenerator)

    # Mock return value
    generator.generate_session.return_value = {
        "session_id": "rule-based-id",
        "level": "beginner",
        "total_minutes": 60,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "phases": [
            {
                "name": "warmup",
                "duration_minutes": 10,
                "exercises": [{"id": "ex1", "title": "Warmup", "duration_minutes": 10}]
            },
            {
                "name": "technique",
                "duration_minutes": 25,
                "exercises": [{"id": "ex2", "title": "Technique", "duration_minutes": 25}]
            },
            {
                "name": "systems",
                "duration_minutes": 20,
                "exercises": [{"id": "ex3", "title": "Systems", "duration_minutes": 20}]
            },
            {
                "name": "cooldown",
                "duration_minutes": 5,
                "exercises": [{"id": "ex4", "title": "Cooldown", "duration_minutes": 5}]
            }
        ]
    }
    return generator


# Mock API key manager
@pytest.fixture
def mock_api_key_manager():
    """Create a mock API key manager."""
    return Mock(spec=APIKeyManager)


# Valid AI response template
VALID_AI_RESPONSE = {
    "phases": [
        {
            "phase": "warmup",
            "duration_minutes": 10,
            "exercises": [
                {"title": "Aufwärmen", "duration_minutes": 10, "instructions": "Warm up"}
            ],
            "notes": "Warmup phase"
        },
        {
            "phase": "technique",
            "duration_minutes": 25,
            "exercises": [
                {"title": "Technik 1", "duration_minutes": 13, "instructions": "Tech"},
                {"title": "Technik 2", "duration_minutes": 12, "instructions": "Tech"}
            ],
            "notes": "Technique phase"
        },
        {
            "phase": "systems",
            "duration_minutes": 20,
            "exercises": [
                {"title": "System 1", "duration_minutes": 10, "instructions": "Sys"},
                {"title": "System 2", "duration_minutes": 10, "instructions": "Sys"}
            ],
            "notes": "Systems phase"
        },
        {
            "phase": "cooldown",
            "duration_minutes": 5,
            "exercises": [
                {"title": "Abwärmen", "duration_minutes": 5, "instructions": "Cooldown"}
            ],
            "notes": "Cooldown phase"
        }
    ]
}


class TestAISessionGeneratorInit:
    """Tests for initialization."""

    def test_init_with_valid_dependencies(
        self,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test initialization with valid dependencies."""
        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        assert generator.exercise_loader == mock_exercise_loader
        assert generator.api_key_manager == mock_api_key_manager
        assert generator.session_generator == mock_session_generator


class TestGenerateSessionValidation:
    """Tests for input validation."""

    def test_invalid_level_raises_error(
        self,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test that invalid level raises ValueError."""
        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        with pytest.raises(ValueError, match="Invalid level"):
            generator.generate_session("trainer-id", "invalid", "claude")

    def test_invalid_provider_raises_error(
        self,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test that invalid provider raises ValueError."""
        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        with pytest.raises(ValueError, match="Invalid provider"):
            generator.generate_session("trainer-id", "beginner", "invalid")


class TestFallbackToRuleBased:
    """Tests for fallback to rule-based generator."""

    def test_fallback_when_no_api_key(
        self,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test fallback to rule-based when no API key found."""
        mock_api_key_manager.get_key.return_value = None

        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        result = generator.generate_session("trainer-id", "beginner", "claude")

        # Should call rule-based generator
        mock_session_generator.generate_session.assert_called_once_with(
            level="beginner",
            focus_techniques=None
        )

        # Result should have ai_generated=False
        assert result["ai_generated"] == False
        assert result["session_id"] == "rule-based-id"

    def test_fallback_with_focus_techniques(
        self,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test fallback passes focus_techniques to rule-based generator."""
        mock_api_key_manager.get_key.return_value = None

        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        techniques = ["Beinarbeit", "Taktik"]

        generator.generate_session(
            "trainer-id",
            "advanced",
            "gpt4",
            focus_techniques=techniques
        )

        mock_session_generator.generate_session.assert_called_once_with(
            level="advanced",
            focus_techniques=techniques
        )


class TestClaudeAPICall:
    """Tests for Claude API integration."""

    @patch("anthropic.Anthropic")
    def test_successful_claude_call(
        self,
        mock_anthropic_class,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test successful Claude API call."""
        # Setup mocks
        mock_client = MagicMock()
        mock_anthropic_class.return_value = mock_client

        # Mock message response
        mock_message = MagicMock()
        mock_message.content = [MagicMock(text=json.dumps(VALID_AI_RESPONSE))]
        mock_client.messages.create.return_value = mock_message

        mock_api_key_manager.get_key.return_value = "test-claude-key"

        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        result = generator.generate_session("trainer-id", "beginner", "claude")

        # Verify API was called with timeout
        mock_anthropic_class.assert_called_once_with(api_key="test-claude-key", timeout=30.0)
        assert mock_client.messages.create.called

        # Verify result
        assert result["ai_generated"] == True
        assert result["level"] == "beginner"
        assert result["total_minutes"] == 60
        assert len(result["phases"]) == 4
        assert result["session_id"]  # Should have UUID

    @patch("anthropic.Anthropic")
    def test_claude_api_error_fallback(
        self,
        mock_anthropic_class,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test Claude API error triggers fallback."""
        # Setup to raise error
        mock_anthropic_class.side_effect = Exception("API Error")

        mock_api_key_manager.get_key.return_value = "test-key"

        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        result = generator.generate_session("trainer-id", "beginner", "claude")

        # Should fall back to rule-based
        assert result["ai_generated"] == False
        mock_session_generator.generate_session.assert_called_once()


class TestGPT4APICall:
    """Tests for GPT-4 API integration."""

    @patch("openai.OpenAI")
    def test_successful_gpt4_call(
        self,
        mock_openai_class,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test successful GPT-4 API call."""
        # Setup mocks
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client

        # Mock completion response
        mock_choice = MagicMock()
        mock_choice.message.content = json.dumps(VALID_AI_RESPONSE)
        mock_response = MagicMock()
        mock_response.choices = [mock_choice]
        mock_client.chat.completions.create.return_value = mock_response

        mock_api_key_manager.get_key.return_value = "test-gpt4-key"

        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        result = generator.generate_session("trainer-id", "beginner", "gpt4")

        # Verify API was called with timeout
        mock_openai_class.assert_called_once_with(api_key="test-gpt4-key", timeout=30.0)
        assert mock_client.chat.completions.create.called

        # Verify result
        assert result["ai_generated"] == True
        assert result["total_minutes"] == 60
        assert len(result["phases"]) == 4

    @patch("openai.OpenAI")
    def test_gpt4_empty_response_fallback(
        self,
        mock_openai_class,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test GPT-4 empty response triggers fallback."""
        # Setup to return empty
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client
        mock_client.chat.completions.create.return_value = MagicMock(choices=[])

        mock_api_key_manager.get_key.return_value = "test-key"

        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        result = generator.generate_session("trainer-id", "beginner", "gpt4")

        # Should fall back to rule-based
        assert result["ai_generated"] == False


class TestGeminiAPICall:
    """Tests for Gemini API integration."""

    @patch("google.generativeai.configure")
    @patch("google.generativeai.GenerativeModel")
    def test_successful_gemini_call(
        self,
        mock_generative_model_class,
        mock_genai_configure,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test successful Gemini API call."""
        # Setup mocks
        mock_model = MagicMock()
        mock_generative_model_class.return_value = mock_model

        mock_response = MagicMock()
        mock_response.text = json.dumps(VALID_AI_RESPONSE)
        mock_model.generate_content.return_value = mock_response

        mock_api_key_manager.get_key.return_value = "test-gemini-key"

        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        result = generator.generate_session("trainer-id", "beginner", "gemini")

        # Verify API was called
        mock_genai_configure.assert_called_once_with(api_key="test-gemini-key")
        assert mock_model.generate_content.called

        # Verify result
        assert result["ai_generated"] == True
        assert result["total_minutes"] == 60

    @patch("google.generativeai.configure")
    @patch("google.generativeai.GenerativeModel")
    def test_gemini_empty_response_fallback(
        self,
        mock_generative_model_class,
        mock_genai_configure,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test Gemini empty response triggers fallback."""
        # Setup to return empty
        mock_model = MagicMock()
        mock_generative_model_class.return_value = mock_model
        mock_model.generate_content.return_value = MagicMock(text="")

        mock_api_key_manager.get_key.return_value = "test-key"

        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        result = generator.generate_session("trainer-id", "beginner", "gemini")

        # Should fall back to rule-based
        assert result["ai_generated"] == False


class TestResponseParsing:
    """Tests for AI response parsing."""

    def test_parse_valid_response(
        self,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test parsing valid AI response."""
        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        response_text = json.dumps(VALID_AI_RESPONSE)
        result = generator._parse_response(response_text, "beginner")

        assert result is not None
        assert result["level"] == "beginner"
        assert result["total_minutes"] == 60
        assert len(result["phases"]) == 4
        assert result["session_id"]

        # Verify phase structure
        for idx, phase in enumerate(result["phases"]):
            assert phase["name"] in ["warmup", "technique", "systems", "cooldown"]
            assert "exercises" in phase
            assert len(phase["exercises"]) > 0

    def test_parse_response_with_markdown_code_blocks(
        self,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test parsing response with markdown code blocks."""
        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        # Wrap in markdown code blocks
        response_text = f"```json\n{json.dumps(VALID_AI_RESPONSE)}\n```"
        result = generator._parse_response(response_text, "beginner")

        assert result is not None
        assert result["total_minutes"] == 60

    def test_parse_invalid_json_fallback(
        self,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test invalid JSON triggers fallback."""
        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        result = generator._parse_response("not valid json", "beginner")

        assert result is None

    def test_parse_missing_phases_fallback(
        self,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test missing phases triggers fallback."""
        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        invalid_response = {"data": "invalid"}
        result = generator._parse_response(
            json.dumps(invalid_response),
            "beginner"
        )

        assert result is None

    def test_parse_wrong_phase_count_fallback(
        self,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test wrong number of phases triggers fallback."""
        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        response = {"phases": [{"phase": "warmup", "duration_minutes": 10, "exercises": []}]}
        result = generator._parse_response(json.dumps(response), "beginner")

        assert result is None

    def test_parse_wrong_duration_fallback(
        self,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test wrong phase duration triggers fallback."""
        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        response = copy.deepcopy(VALID_AI_RESPONSE)
        # Modify duration
        response["phases"][0]["duration_minutes"] = 15

        result = generator._parse_response(json.dumps(response), "beginner")

        assert result is None

    def test_parse_exercise_duration_mismatch_fallback(
        self,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test exercise duration mismatch triggers fallback."""
        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        response = copy.deepcopy(VALID_AI_RESPONSE)
        # Change exercise duration to not match phase
        response["phases"][0]["exercises"][0]["duration_minutes"] = 5

        result = generator._parse_response(json.dumps(response), "beginner")

        assert result is None


class TestSessionOutput:
    """Tests for session output format."""

    @patch("anthropic.Anthropic")
    def test_ai_generated_flag_true(
        self,
        mock_anthropic_class,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test ai_generated flag is True for AI sessions."""
        mock_client = MagicMock()
        mock_anthropic_class.return_value = mock_client

        mock_message = MagicMock()
        mock_message.content = [MagicMock(text=json.dumps(VALID_AI_RESPONSE))]
        mock_client.messages.create.return_value = mock_message

        mock_api_key_manager.get_key.return_value = "key"

        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        result = generator.generate_session("trainer-id", "beginner", "claude")

        assert result["ai_generated"] == True

    def test_ai_generated_flag_false_fallback(
        self,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test ai_generated flag is False for rule-based fallback."""
        mock_api_key_manager.get_key.return_value = None

        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        result = generator.generate_session("trainer-id", "beginner", "claude")

        assert result["ai_generated"] == False

    @patch("anthropic.Anthropic")
    def test_session_has_required_fields(
        self,
        mock_anthropic_class,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test generated session has all required fields."""
        mock_client = MagicMock()
        mock_anthropic_class.return_value = mock_client

        mock_message = MagicMock()
        mock_message.content = [MagicMock(text=json.dumps(VALID_AI_RESPONSE))]
        mock_client.messages.create.return_value = mock_message

        mock_api_key_manager.get_key.return_value = "key"

        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        result = generator.generate_session("trainer-id", "beginner", "claude")

        # Check required fields
        assert "session_id" in result
        assert "level" in result
        assert "total_minutes" in result
        assert "created_at" in result
        assert "phases" in result
        assert "ai_generated" in result

        assert result["total_minutes"] == 60
        assert result["level"] == "beginner"


class TestMultipleProviders:
    """Tests for all three providers."""

    @patch("anthropic.Anthropic")
    def test_claude_provider_key(
        self,
        mock_anthropic_class,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test Claude provider uses correct API key."""
        mock_client = MagicMock()
        mock_anthropic_class.return_value = mock_client

        mock_message = MagicMock()
        mock_message.content = [MagicMock(text=json.dumps(VALID_AI_RESPONSE))]
        mock_client.messages.create.return_value = mock_message

        mock_api_key_manager.get_key.return_value = "claude-key-123"

        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        generator.generate_session("trainer-id", "beginner", "claude")

        # Verify correct provider was used in key retrieval
        mock_api_key_manager.get_key.assert_called_with("trainer-id", "claude")
        mock_anthropic_class.assert_called_with(api_key="claude-key-123", timeout=30.0)

    @patch("openai.OpenAI")
    def test_gpt4_provider_key(
        self,
        mock_openai_class,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test GPT-4 provider uses correct API key."""
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client

        mock_choice = MagicMock()
        mock_choice.message.content = json.dumps(VALID_AI_RESPONSE)
        mock_response = MagicMock()
        mock_response.choices = [mock_choice]
        mock_client.chat.completions.create.return_value = mock_response

        mock_api_key_manager.get_key.return_value = "gpt4-key-123"

        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        generator.generate_session("trainer-id", "beginner", "gpt4")

        # Verify correct provider was used
        mock_api_key_manager.get_key.assert_called_with("trainer-id", "gpt4")
        mock_openai_class.assert_called_with(api_key="gpt4-key-123", timeout=30.0)

    @patch("google.generativeai.configure")
    @patch("google.generativeai.GenerativeModel")
    def test_gemini_provider_key(
        self,
        mock_generative_model_class,
        mock_genai_configure,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test Gemini provider uses correct API key."""
        mock_model = MagicMock()
        mock_generative_model_class.return_value = mock_model

        mock_response = MagicMock()
        mock_response.text = json.dumps(VALID_AI_RESPONSE)
        mock_model.generate_content.return_value = mock_response

        mock_api_key_manager.get_key.return_value = "gemini-key-123"

        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        generator.generate_session("trainer-id", "beginner", "gemini")

        # Verify correct provider was used
        mock_api_key_manager.get_key.assert_called_with("trainer-id", "gemini")
        mock_genai_configure.assert_called_with(api_key="gemini-key-123")


class TestFocusTechniques:
    """Tests for focus_techniques parameter."""

    @patch("anthropic.Anthropic")
    def test_focus_techniques_passed_to_ai(
        self,
        mock_anthropic_class,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test focus_techniques parameter is used in prompt."""
        mock_client = MagicMock()
        mock_anthropic_class.return_value = mock_client

        mock_message = MagicMock()
        mock_message.content = [MagicMock(text=json.dumps(VALID_AI_RESPONSE))]
        mock_client.messages.create.return_value = mock_message

        mock_api_key_manager.get_key.return_value = "key"

        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        techniques = ["Beinarbeit", "Taktik"]

        generator.generate_session(
            "trainer-id",
            "advanced",
            "claude",
            focus_techniques=techniques
        )

        # Verify prompt contains techniques
        call_args = mock_client.messages.create.call_args
        prompt = call_args[1]["messages"][0]["content"]

        assert "Beinarbeit" in prompt
        assert "Taktik" in prompt
        assert "Fortgeschrittene" in prompt  # Advanced level


class TestTimeoutEnforcement:
    """Tests for 30-second timeout enforcement on all API calls."""

    @patch("anthropic.Anthropic")
    def test_claude_timeout_triggers_fallback(
        self,
        mock_anthropic_class,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test Claude API timeout triggers fallback."""
        mock_client = MagicMock()
        mock_anthropic_class.return_value = mock_client

        # Simulate timeout
        mock_client.messages.create.side_effect = TimeoutError("Request timed out")

        mock_api_key_manager.get_key.return_value = "key"

        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        result = generator.generate_session("trainer-id", "beginner", "claude")

        # Should fall back to rule-based
        assert result["ai_generated"] == False
        mock_session_generator.generate_session.assert_called_once()

    @patch("openai.OpenAI")
    def test_gpt4_timeout_triggers_fallback(
        self,
        mock_openai_class,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test GPT-4 API timeout triggers fallback."""
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client

        # Simulate timeout
        mock_client.chat.completions.create.side_effect = TimeoutError("Request timed out")

        mock_api_key_manager.get_key.return_value = "key"

        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        result = generator.generate_session("trainer-id", "beginner", "gpt4")

        # Should fall back to rule-based
        assert result["ai_generated"] == False

    @patch("google.generativeai.configure")
    @patch("google.generativeai.GenerativeModel")
    def test_gemini_timeout_triggers_fallback(
        self,
        mock_generative_model_class,
        mock_genai_configure,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test Gemini API timeout triggers fallback."""
        mock_model = MagicMock()
        mock_generative_model_class.return_value = mock_model

        # Simulate timeout via submit().result(timeout=30)
        mock_model.generate_content.side_effect = TimeoutError("Request timed out")

        mock_api_key_manager.get_key.return_value = "key"

        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        result = generator.generate_session("trainer-id", "beginner", "gemini")

        # Should fall back to rule-based
        assert result["ai_generated"] == False

    @patch("anthropic.Anthropic")
    def test_claude_client_has_timeout_parameter(
        self,
        mock_anthropic_class,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test Claude client is initialized with 30s timeout."""
        mock_client = MagicMock()
        mock_anthropic_class.return_value = mock_client

        mock_message = MagicMock()
        mock_message.content = [MagicMock(text=json.dumps(VALID_AI_RESPONSE))]
        mock_client.messages.create.return_value = mock_message

        mock_api_key_manager.get_key.return_value = "key"

        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        generator.generate_session("trainer-id", "beginner", "claude")

        # Verify client was initialized with timeout
        mock_anthropic_class.assert_called_once()
        call_kwargs = mock_anthropic_class.call_args[1]
        assert call_kwargs.get("timeout") == 30.0

    @patch("anthropic.Anthropic")
    def test_claude_api_call_has_timeout_parameter(
        self,
        mock_anthropic_class,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test Claude API call includes 30s timeout."""
        mock_client = MagicMock()
        mock_anthropic_class.return_value = mock_client

        mock_message = MagicMock()
        mock_message.content = [MagicMock(text=json.dumps(VALID_AI_RESPONSE))]
        mock_client.messages.create.return_value = mock_message

        mock_api_key_manager.get_key.return_value = "key"

        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        generator.generate_session("trainer-id", "beginner", "claude")

        # Verify messages.create was called with timeout
        call_kwargs = mock_client.messages.create.call_args[1]
        assert call_kwargs.get("timeout") == 30.0

    @patch("openai.OpenAI")
    def test_gpt4_client_has_timeout_parameter(
        self,
        mock_openai_class,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test GPT-4 client is initialized with 30s timeout."""
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client

        mock_choice = MagicMock()
        mock_choice.message.content = json.dumps(VALID_AI_RESPONSE)
        mock_response = MagicMock()
        mock_response.choices = [mock_choice]
        mock_client.chat.completions.create.return_value = mock_response

        mock_api_key_manager.get_key.return_value = "key"

        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        generator.generate_session("trainer-id", "beginner", "gpt4")

        # Verify client was initialized with timeout
        mock_openai_class.assert_called_once()
        call_kwargs = mock_openai_class.call_args[1]
        assert call_kwargs.get("timeout") == 30.0

    @patch("openai.OpenAI")
    def test_gpt4_api_call_has_timeout_parameter(
        self,
        mock_openai_class,
        mock_exercise_loader,
        mock_api_key_manager,
        mock_session_generator
    ):
        """Test GPT-4 API call includes 30s timeout."""
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client

        mock_choice = MagicMock()
        mock_choice.message.content = json.dumps(VALID_AI_RESPONSE)
        mock_response = MagicMock()
        mock_response.choices = [mock_choice]
        mock_client.chat.completions.create.return_value = mock_response

        mock_api_key_manager.get_key.return_value = "key"

        generator = AISessionGenerator(
            mock_exercise_loader,
            mock_api_key_manager,
            mock_session_generator
        )

        generator.generate_session("trainer-id", "beginner", "gpt4")

        # Verify chat.completions.create was called with timeout
        call_kwargs = mock_client.chat.completions.create.call_args[1]
        assert call_kwargs.get("timeout") == 30.0
