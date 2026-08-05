"""
Integration tests for Session Management REST API Endpoints.

Tests all endpoints:
- POST /api/sessions/generate (Rule-Based)
- POST /api/sessions/generate-ai (AI-powered)
- GET /api/sessions (List with pagination)
- GET /api/sessions/:session_id (Retrieve)
- PUT /api/sessions/:session_id (Update)
- DELETE /api/sessions/:session_id (Delete)

Also tests:
- Authentication (401 Unauthorized)
- Ownership validation (403 Forbidden)
- Input validation (400 Bad Request, 422 Unprocessable Entity)
- Error handling (404 Not Found, 500 Internal Server Error)
"""

import pytest
import json
from uuid import uuid4
from unittest.mock import patch, Mock, MagicMock
from datetime import datetime, timezone

from app import create_app
from app.db import db
from app.models import Session, SessionPhase, SessionExercise
from app.config import TestingConfig


@pytest.fixture
def app():
    """Create Flask app for testing."""
    app = create_app(config=TestingConfig())

    with app.app_context():
        # Create tables
        db.create_all()
        yield app
        # Cleanup
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """Create test client."""
    return app.test_client()


@pytest.fixture
def auth_headers(app):
    """Mock authorization headers."""
    def _auth_headers(user_id=None):
        user_id = user_id or str(uuid4())
        return {'Authorization': f'Bearer test-token-{user_id}'}
    return _auth_headers


@pytest.fixture
def mock_supabase_auth():
    """Mock Supabase authentication."""
    with patch('app.auth.SupabaseAuth') as mock_auth_class:
        mock_auth = Mock()
        mock_auth_class.return_value = mock_auth

        def mock_get_user(token):
            # Extract user_id from token format "test-token-UUID"
            if token.startswith('test-token-'):
                user_id = token.split('test-token-')[1]
            else:
                user_id = str(uuid4())

            return {
                'id': user_id,
                'email': f'trainer-{user_id}@example.com',
                'name': 'Test Trainer'
            }

        mock_auth.get_user = Mock(side_effect=mock_get_user)
        yield mock_auth


@pytest.fixture
def sample_session_data():
    """Sample session data from generator."""
    return {
        'session_id': str(uuid4()),
        'level': 'beginner',
        'total_minutes': 60,
        'created_at': datetime.now(timezone.utc).isoformat(),
        'phases': [
            {
                'phase_type': 'warmup',
                'duration_minutes': 10,
                'exercises': [
                    {
                        'exercise_id': 'tt-archive-01',
                        'exercise_title': 'Ballkontrolle Grundschlag',
                        'exercise_source': 'archive',
                        'duration_minutes': 10,
                    }
                ]
            },
            {
                'phase_type': 'technique',
                'duration_minutes': 25,
                'exercises': [
                    {
                        'exercise_id': 'tt-archive-02',
                        'exercise_title': 'Aufschlag Training',
                        'exercise_source': 'archive',
                        'duration_minutes': 25,
                    }
                ]
            },
            {
                'phase_type': 'systems',
                'duration_minutes': 20,
                'exercises': [
                    {
                        'exercise_id': 'tt-archive-03',
                        'exercise_title': 'Systemübungen',
                        'exercise_source': 'archive',
                        'duration_minutes': 20,
                    }
                ]
            },
            {
                'phase_type': 'cooldown',
                'duration_minutes': 5,
                'exercises': [
                    {
                        'exercise_id': 'tt-archive-04',
                        'exercise_title': 'Abwärmen',
                        'exercise_source': 'archive',
                        'duration_minutes': 5,
                    }
                ]
            }
        ]
    }


class TestPostGenerateSession:
    """Tests for POST /api/sessions/generate (Rule-Based)."""

    def test_generate_session_success(self, client, app, mock_supabase_auth, sample_session_data, auth_headers):
        """Test generating a rule-based session successfully."""
        user_id = str(uuid4())
        headers = auth_headers(user_id)

        with patch('app.routes.sessions.SessionGenerator') as mock_generator_class:
            mock_generator = Mock()
            mock_generator_class.return_value = mock_generator
            mock_generator.generate_session.return_value = sample_session_data

            with app.app_context():
                response = client.post(
                    '/api/sessions/generate',
                    json={
                        'level': 'beginner',
                        'focus_techniques': ['Aufschlag', 'Rückhand']
                    },
                    headers=headers
                )

        assert response.status_code == 201
        data = json.loads(response.data)
        assert data['level'] == 'beginner'
        assert data['session_id'] is not None
        assert data['ai_generated'] is False
        assert data['duration_minutes'] == 60
        assert len(data['phases']) == 4

    def test_generate_session_missing_level(self, client, app, mock_supabase_auth, auth_headers):
        """Test generating session without level field."""
        user_id = str(uuid4())
        headers = auth_headers(user_id)

        with app.app_context():
            response = client.post(
                '/api/sessions/generate',
                json={},
                headers=headers
            )

        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data

    def test_generate_session_invalid_level(self, client, app, mock_supabase_auth, auth_headers):
        """Test generating session with invalid level."""
        user_id = str(uuid4())
        headers = auth_headers(user_id)

        with patch('app.routes.sessions.SessionGenerator') as mock_generator_class:
            mock_generator = Mock()
            mock_generator_class.return_value = mock_generator
            mock_generator.generate_session.side_effect = ValueError('Invalid level: invalid')

            with app.app_context():
                response = client.post(
                    '/api/sessions/generate',
                    json={'level': 'invalid'},
                    headers=headers
                )

        assert response.status_code == 422
        data = json.loads(response.data)
        assert 'error' in data

    def test_generate_session_invalid_focus_techniques(self, client, app, mock_supabase_auth, auth_headers):
        """Test generating session with invalid focus_techniques format."""
        user_id = str(uuid4())
        headers = auth_headers(user_id)

        with app.app_context():
            response = client.post(
                '/api/sessions/generate',
                json={
                    'level': 'beginner',
                    'focus_techniques': 'not-a-list'
                },
                headers=headers
            )

        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data
        assert 'list' in data['error'].lower()

    def test_generate_session_unauthorized(self, client, app):
        """Test generating session without authentication."""
        with app.app_context():
            response = client.post(
                '/api/sessions/generate',
                json={'level': 'beginner'}
            )

        assert response.status_code == 401
        data = json.loads(response.data)
        assert 'error' in data

    def test_generate_session_custom_title(self, client, app, mock_supabase_auth, sample_session_data, auth_headers):
        """Test generating session with custom title."""
        user_id = str(uuid4())
        headers = auth_headers(user_id)

        with patch('app.routes.sessions.SessionGenerator') as mock_generator_class:
            mock_generator = Mock()
            mock_generator_class.return_value = mock_generator
            mock_generator.generate_session.return_value = sample_session_data

            with app.app_context():
                response = client.post(
                    '/api/sessions/generate',
                    json={
                        'level': 'beginner',
                        'title': 'Custom Session Title'
                    },
                    headers=headers
                )

        assert response.status_code == 201
        data = json.loads(response.data)
        assert data['title'] == 'Custom Session Title'


class TestPostGenerateAISession:
    """Tests for POST /api/sessions/generate-ai (AI-powered)."""

    def test_generate_ai_session_claude_success(self, client, app, mock_supabase_auth, sample_session_data, auth_headers):
        """Test generating an AI session with Claude."""
        user_id = str(uuid4())
        headers = auth_headers(user_id)

        ai_session_data = {**sample_session_data, 'level': 'advanced', 'ai_generated': True}

        with patch('app.routes.sessions.APIKeyManager'), \
             patch('app.routes.sessions.AISessionGenerator') as mock_ai_class:
            mock_ai = Mock()
            mock_ai_class.return_value = mock_ai
            mock_ai.generate_session.return_value = ai_session_data

            with app.app_context():
                response = client.post(
                    '/api/sessions/generate-ai',
                    json={
                        'provider': 'claude',
                        'level': 'advanced',
                        'focus_techniques': ['Topspinloop']
                    },
                    headers=headers
                )

        assert response.status_code == 201
        data = json.loads(response.data)
        assert data['level'] == 'advanced'
        assert data['ai_generated'] is True
        assert data['provider'] == 'claude'

    def test_generate_ai_session_gpt4_success(self, client, app, mock_supabase_auth, sample_session_data, auth_headers):
        """Test generating an AI session with GPT-4."""
        user_id = str(uuid4())
        headers = auth_headers(user_id)

        ai_session_data = {**sample_session_data, 'ai_generated': True}

        with patch('app.routes.sessions.APIKeyManager'), \
             patch('app.routes.sessions.AISessionGenerator') as mock_ai_class:
            mock_ai = Mock()
            mock_ai_class.return_value = mock_ai
            mock_ai.generate_session.return_value = ai_session_data

            with app.app_context():
                response = client.post(
                    '/api/sessions/generate-ai',
                    json={
                        'provider': 'gpt4',
                        'level': 'beginner'
                    },
                    headers=headers
                )

        assert response.status_code == 201
        data = json.loads(response.data)
        assert data['ai_generated'] is True
        assert data['provider'] == 'gpt4'

    def test_generate_ai_session_gemini_success(self, client, app, mock_supabase_auth, sample_session_data, auth_headers):
        """Test generating an AI session with Gemini."""
        user_id = str(uuid4())
        headers = auth_headers(user_id)

        ai_session_data = {**sample_session_data, 'ai_generated': True}

        with patch('app.routes.sessions.APIKeyManager'), \
             patch('app.routes.sessions.AISessionGenerator') as mock_ai_class:
            mock_ai = Mock()
            mock_ai_class.return_value = mock_ai
            mock_ai.generate_session.return_value = ai_session_data

            with app.app_context():
                response = client.post(
                    '/api/sessions/generate-ai',
                    json={
                        'provider': 'gemini',
                        'level': 'advanced'
                    },
                    headers=headers
                )

        assert response.status_code == 201
        data = json.loads(response.data)
        assert data['ai_generated'] is True

    def test_generate_ai_session_fallback(self, client, app, mock_supabase_auth, sample_session_data, auth_headers):
        """Test AI session fallback to rule-based when AI fails."""
        user_id = str(uuid4())
        headers = auth_headers(user_id)

        fallback_data = {**sample_session_data, 'ai_generated': False}

        with patch('app.routes.sessions.APIKeyManager'), \
             patch('app.routes.sessions.AISessionGenerator') as mock_ai_class:
            mock_ai = Mock()
            mock_ai_class.return_value = mock_ai
            mock_ai.generate_session.return_value = fallback_data

            with app.app_context():
                response = client.post(
                    '/api/sessions/generate-ai',
                    json={
                        'provider': 'claude',
                        'level': 'beginner'
                    },
                    headers=headers
                )

        assert response.status_code == 201
        data = json.loads(response.data)
        # Should still return 201 even though AI generation failed
        assert 'session_id' in data

    def test_generate_ai_session_missing_provider(self, client, app, mock_supabase_auth, auth_headers):
        """Test generating AI session without provider."""
        user_id = str(uuid4())
        headers = auth_headers(user_id)

        with app.app_context():
            response = client.post(
                '/api/sessions/generate-ai',
                json={'level': 'beginner'},
                headers=headers
            )

        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data

    def test_generate_ai_session_invalid_provider(self, client, app, mock_supabase_auth, auth_headers):
        """Test generating AI session with invalid provider."""
        user_id = str(uuid4())
        headers = auth_headers(user_id)

        with app.app_context():
            response = client.post(
                '/api/sessions/generate-ai',
                json={
                    'provider': 'invalid-provider',
                    'level': 'beginner'
                },
                headers=headers
            )

        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data

    def test_generate_ai_session_unauthorized(self, client, app):
        """Test generating AI session without authentication."""
        with app.app_context():
            response = client.post(
                '/api/sessions/generate-ai',
                json={
                    'provider': 'claude',
                    'level': 'beginner'
                }
            )

        assert response.status_code == 401


class TestListSessions:
    """Tests for GET /api/sessions (List Sessions)."""

    def test_list_sessions_empty(self, client, app, mock_supabase_auth, auth_headers):
        """Test listing sessions when none exist."""
        user_id = str(uuid4())
        headers = auth_headers(user_id)

        with app.app_context():
            response = client.get('/api/sessions', headers=headers)

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['sessions'] == []
        assert data['total'] == 0
        assert data['limit'] == 10
        assert data['offset'] == 0

    def test_list_sessions_with_data(self, client, app, mock_supabase_auth, sample_session_data, auth_headers):
        """Test listing sessions with data."""
        user_id = str(uuid4())
        headers = auth_headers(user_id)

        with patch('app.routes.sessions.SessionGenerator') as mock_generator_class:
            mock_generator = Mock()
            mock_generator_class.return_value = mock_generator
            mock_generator.generate_session.return_value = sample_session_data

            with app.app_context():
                # Create a session
                client.post(
                    '/api/sessions/generate',
                    json={'level': 'beginner'},
                    headers=headers
                )

                # List sessions
                response = client.get('/api/sessions', headers=headers)

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['total'] >= 1
        assert len(data['sessions']) >= 1
        assert data['sessions'][0]['session_id'] is not None

    def test_list_sessions_pagination(self, client, app, mock_supabase_auth, sample_session_data, auth_headers):
        """Test listing sessions with pagination."""
        user_id = str(uuid4())
        headers = auth_headers(user_id)

        with app.app_context():
            response = client.get(
                '/api/sessions?limit=5&offset=0',
                headers=headers
            )

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['limit'] == 5
        assert data['offset'] == 0

    def test_list_sessions_limit_max(self, client, app, mock_supabase_auth, auth_headers):
        """Test listing sessions with limit > 100 is capped."""
        user_id = str(uuid4())
        headers = auth_headers(user_id)

        with app.app_context():
            response = client.get(
                '/api/sessions?limit=200',
                headers=headers
            )

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['limit'] == 100  # Should be capped

    def test_list_sessions_unauthorized(self, client, app):
        """Test listing sessions without authentication."""
        with app.app_context():
            response = client.get('/api/sessions')

        assert response.status_code == 401

    def test_list_sessions_trainer_isolation(self, client, app, mock_supabase_auth, sample_session_data, auth_headers):
        """Test that trainers only see their own sessions."""
        trainer1_id = str(uuid4())
        trainer2_id = str(uuid4())
        headers1 = auth_headers(trainer1_id)
        headers2 = auth_headers(trainer2_id)

        with patch('app.routes.sessions.SessionGenerator') as mock_generator_class:
            mock_generator = Mock()
            mock_generator_class.return_value = mock_generator
            mock_generator.generate_session.return_value = sample_session_data

            with app.app_context():
                # Create session for trainer1
                client.post(
                    '/api/sessions/generate',
                    json={'level': 'beginner'},
                    headers=headers1
                )

                # List sessions for trainer2 (should be empty)
                response = client.get('/api/sessions', headers=headers2)

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['total'] == 0


class TestGetSession:
    """Tests for GET /api/sessions/:session_id (Retrieve Single)."""

    def test_get_session_success(self, client, app, mock_supabase_auth, sample_session_data, auth_headers):
        """Test retrieving a single session."""
        user_id = str(uuid4())
        headers = auth_headers(user_id)

        with patch('app.routes.sessions.SessionGenerator') as mock_generator_class:
            mock_generator = Mock()
            mock_generator_class.return_value = mock_generator
            mock_generator.generate_session.return_value = sample_session_data

            with app.app_context():
                # Create session
                create_response = client.post(
                    '/api/sessions/generate',
                    json={'level': 'beginner'},
                    headers=headers
                )
                session_id = json.loads(create_response.data)['session_id']

                # Get session
                response = client.get(f'/api/sessions/{session_id}', headers=headers)

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['session_id'] == session_id
        assert 'phases' in data
        assert len(data['phases']) > 0

    def test_get_session_not_found(self, client, app, mock_supabase_auth, auth_headers):
        """Test retrieving non-existent session."""
        user_id = str(uuid4())
        headers = auth_headers(user_id)
        fake_id = str(uuid4())

        with app.app_context():
            response = client.get(f'/api/sessions/{fake_id}', headers=headers)

        assert response.status_code == 404
        data = json.loads(response.data)
        assert 'error' in data

    def test_get_session_unauthorized(self, client, app):
        """Test retrieving session without authentication."""
        fake_id = str(uuid4())

        with app.app_context():
            response = client.get(f'/api/sessions/{fake_id}')

        assert response.status_code == 401

    def test_get_session_ownership(self, client, app, mock_supabase_auth, sample_session_data, auth_headers):
        """Test that trainers can only access their own sessions."""
        trainer1_id = str(uuid4())
        trainer2_id = str(uuid4())
        headers1 = auth_headers(trainer1_id)
        headers2 = auth_headers(trainer2_id)

        with patch('app.routes.sessions.SessionGenerator') as mock_generator_class:
            mock_generator = Mock()
            mock_generator_class.return_value = mock_generator
            mock_generator.generate_session.return_value = sample_session_data

            with app.app_context():
                # Create session for trainer1
                create_response = client.post(
                    '/api/sessions/generate',
                    json={'level': 'beginner'},
                    headers=headers1
                )
                session_id = json.loads(create_response.data)['session_id']

                # Try to get session as trainer2 (should fail with 403)
                response = client.get(f'/api/sessions/{session_id}', headers=headers2)

        assert response.status_code == 403


class TestUpdateSession:
    """Tests for PUT /api/sessions/:session_id (Update)."""

    def test_update_session_title(self, client, app, mock_supabase_auth, sample_session_data, auth_headers):
        """Test updating session title."""
        user_id = str(uuid4())
        headers = auth_headers(user_id)

        with patch('app.routes.sessions.SessionGenerator') as mock_generator_class:
            mock_generator = Mock()
            mock_generator_class.return_value = mock_generator
            mock_generator.generate_session.return_value = sample_session_data

            with app.app_context():
                # Create session
                create_response = client.post(
                    '/api/sessions/generate',
                    json={'level': 'beginner'},
                    headers=headers
                )
                session_id = json.loads(create_response.data)['session_id']

                # Update session
                response = client.put(
                    f'/api/sessions/{session_id}',
                    json={'title': 'Updated Title'},
                    headers=headers
                )

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['title'] == 'Updated Title'

    def test_update_session_not_found(self, client, app, mock_supabase_auth, auth_headers):
        """Test updating non-existent session."""
        user_id = str(uuid4())
        headers = auth_headers(user_id)
        fake_id = str(uuid4())

        with app.app_context():
            response = client.put(
                f'/api/sessions/{fake_id}',
                json={'title': 'New Title'},
                headers=headers
            )

        assert response.status_code == 404

    def test_update_session_unauthorized(self, client, app):
        """Test updating session without authentication."""
        fake_id = str(uuid4())

        with app.app_context():
            response = client.put(
                f'/api/sessions/{fake_id}',
                json={'title': 'New Title'}
            )

        assert response.status_code == 401

    def test_update_session_ownership(self, client, app, mock_supabase_auth, sample_session_data, auth_headers):
        """Test that trainers can only update their own sessions."""
        trainer1_id = str(uuid4())
        trainer2_id = str(uuid4())
        headers1 = auth_headers(trainer1_id)
        headers2 = auth_headers(trainer2_id)

        with patch('app.routes.sessions.SessionGenerator') as mock_generator_class:
            mock_generator = Mock()
            mock_generator_class.return_value = mock_generator
            mock_generator.generate_session.return_value = sample_session_data

            with app.app_context():
                # Create session for trainer1
                create_response = client.post(
                    '/api/sessions/generate',
                    json={'level': 'beginner'},
                    headers=headers1
                )
                session_id = json.loads(create_response.data)['session_id']

                # Try to update as trainer2 (should fail with 403)
                response = client.put(
                    f'/api/sessions/{session_id}',
                    json={'title': 'Hacked Title'},
                    headers=headers2
                )

        assert response.status_code == 403


class TestDeleteSession:
    """Tests for DELETE /api/sessions/:session_id (Delete)."""

    def test_delete_session_success(self, client, app, mock_supabase_auth, sample_session_data, auth_headers):
        """Test deleting a session."""
        user_id = str(uuid4())
        headers = auth_headers(user_id)

        with patch('app.routes.sessions.SessionGenerator') as mock_generator_class:
            mock_generator = Mock()
            mock_generator_class.return_value = mock_generator
            mock_generator.generate_session.return_value = sample_session_data

            with app.app_context():
                # Create session
                create_response = client.post(
                    '/api/sessions/generate',
                    json={'level': 'beginner'},
                    headers=headers
                )
                session_id = json.loads(create_response.data)['session_id']

                # Delete session
                response = client.delete(f'/api/sessions/{session_id}', headers=headers)

        assert response.status_code == 204

    def test_delete_session_not_found(self, client, app, mock_supabase_auth, auth_headers):
        """Test deleting non-existent session."""
        user_id = str(uuid4())
        headers = auth_headers(user_id)
        fake_id = str(uuid4())

        with app.app_context():
            response = client.delete(f'/api/sessions/{fake_id}', headers=headers)

        assert response.status_code == 404

    def test_delete_session_unauthorized(self, client, app):
        """Test deleting session without authentication."""
        fake_id = str(uuid4())

        with app.app_context():
            response = client.delete(f'/api/sessions/{fake_id}')

        assert response.status_code == 401

    def test_delete_session_ownership(self, client, app, mock_supabase_auth, sample_session_data, auth_headers):
        """Test that trainers can only delete their own sessions."""
        trainer1_id = str(uuid4())
        trainer2_id = str(uuid4())
        headers1 = auth_headers(trainer1_id)
        headers2 = auth_headers(trainer2_id)

        with patch('app.routes.sessions.SessionGenerator') as mock_generator_class:
            mock_generator = Mock()
            mock_generator_class.return_value = mock_generator
            mock_generator.generate_session.return_value = sample_session_data

            with app.app_context():
                # Create session for trainer1
                create_response = client.post(
                    '/api/sessions/generate',
                    json={'level': 'beginner'},
                    headers=headers1
                )
                session_id = json.loads(create_response.data)['session_id']

                # Try to delete as trainer2 (should fail with 403)
                response = client.delete(f'/api/sessions/{session_id}', headers=headers2)

        assert response.status_code == 403

    def test_delete_session_cascade(self, client, app, mock_supabase_auth, sample_session_data, auth_headers):
        """Test that deleting session cascades to phases and exercises."""
        user_id = str(uuid4())
        headers = auth_headers(user_id)

        with patch('app.routes.sessions.SessionGenerator') as mock_generator_class:
            mock_generator = Mock()
            mock_generator_class.return_value = mock_generator
            mock_generator.generate_session.return_value = sample_session_data

            with app.app_context():
                # Create session
                create_response = client.post(
                    '/api/sessions/generate',
                    json={'level': 'beginner'},
                    headers=headers
                )
                session_id = json.loads(create_response.data)['session_id']

                # Delete session
                delete_response = client.delete(f'/api/sessions/{session_id}', headers=headers)
                assert delete_response.status_code == 204

                # Try to get deleted session (should return 404)
                get_response = client.get(f'/api/sessions/{session_id}', headers=headers)

        assert get_response.status_code == 404
