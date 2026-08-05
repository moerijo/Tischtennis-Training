"""
Integration tests for authentication routes:
- GET /login (page)
- POST /api/auth/register
- POST /api/auth/login
- GET /dashboard (must be reachable without an Authorization header)
"""

import pytest
from unittest.mock import patch, Mock

from app import create_app
from app.config import TestingConfig


@pytest.fixture
def app():
    """Create Flask app for testing."""
    return create_app(config=TestingConfig())


@pytest.fixture
def client(app):
    """Create test client."""
    return app.test_client()


class TestLoginPage:
    def test_login_page_renders_without_auth(self, client):
        """GET /login must not require an Authorization header."""
        response = client.get('/login')
        assert response.status_code == 200
        assert b'authPage' in response.data


class TestRegisterEndpoint:
    @patch('app.routes.auth.SupabaseAuth')
    def test_register_success(self, mock_auth_class, client):
        mock_auth = Mock()
        mock_auth.sign_up.return_value = {
            'id': 'user-1',
            'email': 'trainer@example.com',
            'name': 'Trainer',
            'created_at': '2026-08-05T10:00:00Z'
        }
        mock_auth_class.return_value = mock_auth

        response = client.post('/api/auth/register', json={
            'email': 'trainer@example.com',
            'password': 'password123',
            'name': 'Trainer'
        })

        assert response.status_code == 201
        assert response.get_json()['email'] == 'trainer@example.com'
        mock_auth.sign_up.assert_called_once_with(
            'trainer@example.com', 'password123', 'Trainer'
        )

    @patch('app.routes.auth.SupabaseAuth')
    def test_register_failure_returns_400(self, mock_auth_class, client):
        mock_auth = Mock()
        mock_auth.sign_up.return_value = {
            'error': 'Registration failed',
            'code': 'signup_error'
        }
        mock_auth_class.return_value = mock_auth

        response = client.post('/api/auth/register', json={
            'email': 'trainer@example.com',
            'password': 'password123',
            'name': 'Trainer'
        })

        assert response.status_code == 400
        assert response.get_json()['code'] == 'signup_error'


class TestLoginEndpoint:
    @patch('app.routes.auth.SupabaseAuth')
    def test_login_success(self, mock_auth_class, client):
        mock_auth = Mock()
        mock_auth.sign_in.return_value = {
            'access_token': 'test-token',
            'refresh_token': 'test-refresh',
            'user': {'id': 'user-1', 'email': 'trainer@example.com', 'name': 'Trainer'}
        }
        mock_auth_class.return_value = mock_auth

        response = client.post('/api/auth/login', json={
            'email': 'trainer@example.com',
            'password': 'password123'
        })

        assert response.status_code == 200
        assert response.get_json()['access_token'] == 'test-token'
        mock_auth.sign_in.assert_called_once_with('trainer@example.com', 'password123')

    @patch('app.routes.auth.SupabaseAuth')
    def test_login_invalid_credentials_returns_401(self, mock_auth_class, client):
        mock_auth = Mock()
        mock_auth.sign_in.return_value = {
            'error': 'Invalid credentials',
            'code': 'login_error'
        }
        mock_auth_class.return_value = mock_auth

        response = client.post('/api/auth/login', json={
            'email': 'trainer@example.com',
            'password': 'wrong'
        })

        assert response.status_code == 401
        assert response.get_json()['code'] == 'login_error'


class TestDashboardAccessibility:
    def test_dashboard_loads_without_auth_header(self, client):
        """The dashboard HTML page itself must be reachable without a
        Bearer token — auth is enforced client-side and by the
        /api/sessions/* endpoints, not by this route."""
        response = client.get('/dashboard')
        assert response.status_code == 200
