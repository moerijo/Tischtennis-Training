"""
Supabase Authentication Integration Module.
Handles user authentication with JWT tokens and provides login_required decorator.
"""

import logging
from functools import wraps
from flask import request, g, jsonify
from supabase import create_client
from app.config import get_config

logger = logging.getLogger(__name__)


class SupabaseAuth:
    """Supabase Authentication client for trainer authentication."""

    def __init__(self):
        """Initialize Supabase client with URL and API key from config."""
        config = get_config()
        self.supabase_url = config.SUPABASE_URL
        self.supabase_key = config.SUPABASE_KEY

        if not self.supabase_url or not self.supabase_key:
            raise ValueError(
                'SUPABASE_URL and SUPABASE_KEY must be set in environment variables'
            )

        # Create Supabase client
        self.client = create_client(self.supabase_url, self.supabase_key)

    def sign_up(self, email: str, password: str, name: str) -> dict:
        """
        Register a new trainer account.

        Args:
            email (str): Trainer email address
            password (str): Account password
            name (str): Trainer full name

        Returns:
            dict: User data with keys 'id', 'email', 'name', or error dict

        Raises:
            ValueError: If email/password/name are empty
        """
        if not email or not password or not name:
            return {
                'error': 'email, password, and name are required',
                'code': 'missing_fields'
            }

        try:
            # Sign up with Supabase Auth
            response = self.client.auth.sign_up({
                'email': email,
                'password': password,
                'options': {
                    'data': {'name': name}
                }
            })

            if response.user:
                return {
                    'id': response.user.id,
                    'email': response.user.email,
                    'name': name,
                    'created_at': response.user.created_at
                }
            else:
                return {
                    'error': 'Sign up failed',
                    'code': 'signup_failed'
                }

        except Exception as e:
            # Log actual error for debugging, but return generic message to client
            # This prevents user enumeration attacks (e.g., "User with this email already exists")
            logger.error(f'Sign up error for {email}: {str(e)}')
            return {
                'error': 'Registration failed',
                'code': 'signup_error'
            }

    def sign_in(self, email: str, password: str) -> dict:
        """
        Login a trainer and return JWT token.

        Args:
            email (str): Trainer email address
            password (str): Account password

        Returns:
            dict: Contains 'access_token', 'refresh_token', 'user' or error dict

        Raises:
            ValueError: If email/password are empty
        """
        if not email or not password:
            return {
                'error': 'email and password are required',
                'code': 'missing_fields'
            }

        try:
            # Sign in with Supabase Auth
            response = self.client.auth.sign_in_with_password({
                'email': email,
                'password': password
            })

            if response.session:
                # Safe attribute access: user_metadata may be None
                user_metadata = getattr(response.user, 'user_metadata', None) or {}
                user_name = user_metadata.get('name', response.user.email)

                return {
                    'access_token': response.session.access_token,
                    'refresh_token': response.session.refresh_token,
                    'user': {
                        'id': response.user.id,
                        'email': response.user.email,
                        'name': user_name
                    }
                }
            else:
                return {
                    'error': 'Login failed',
                    'code': 'login_failed'
                }

        except Exception as e:
            # Log actual error for debugging, but return generic message to client
            # This prevents user enumeration attacks (e.g., "User not found" or "Invalid password")
            logger.error(f'Sign in error for {email}: {str(e)}')
            return {
                'error': 'Invalid credentials',
                'code': 'login_error'
            }

    def get_user(self, token: str) -> dict:
        """
        Validate JWT token and get user information.

        Args:
            token (str): JWT access token from Authorization header

        Returns:
            dict: User data with 'id', 'email', 'name' if valid, or error dict

        Raises:
            ValueError: If token is empty
        """
        if not token:
            return {
                'error': 'Token is required',
                'code': 'missing_token'
            }

        try:
            # Get user from token
            response = self.client.auth.get_user(token)
            user = getattr(response, 'user', None)

            if user:
                # Safe attribute access: user_metadata may be None
                user_metadata = getattr(user, 'user_metadata', None) or {}
                user_name = user_metadata.get('name', user.email)

                return {
                    'id': user.id,
                    'email': user.email,
                    'name': user_name,
                    'created_at': user.created_at
                }
            else:
                return {
                    'error': 'Invalid token',
                    'code': 'invalid_token'
                }

        except Exception as e:
            logger.error(f'Get user error: {str(e)}')
            return {
                'error': 'Invalid or expired token',
                'code': 'token_error'
            }

    def sign_out(self, token: str) -> dict:
        """
        Sign out a trainer and invalidate session.

        Args:
            token (str): JWT access token

        Returns:
            dict: Success message or error dict
        """
        if not token:
            return {
                'error': 'Token is required',
                'code': 'missing_token'
            }

        try:
            # Sign out with Supabase Auth
            self.client.auth.sign_out(token)
            return {'success': True, 'message': 'Logged out successfully'}

        except Exception as e:
            logger.error(f'Sign out error: {str(e)}')
            # Sign out errors are not critical - return success anyway
            return {'success': True, 'message': 'Session cleared'}


def login_required(f):
    """
    Flask decorator to require JWT authentication.

    Extracts JWT token from Authorization header (Bearer format),
    validates it with SupabaseAuth.get_user(), and stores user info in g object.

    Returns:
        401 Unauthorized if token is missing or invalid
        Calls decorated function with g.user and g.user_id set
    """

    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Extract token from Authorization header
        auth_header = request.headers.get('Authorization', '')

        if not auth_header:
            return jsonify({'error': 'Authorization header required'}), 401

        # Parse Bearer token
        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != 'bearer':
            return jsonify({'error': 'Invalid authorization header format'}), 401

        token = parts[1]

        # Validate token with Supabase
        try:
            auth = SupabaseAuth()
            user_data = auth.get_user(token)

            # Check for error in response
            if 'error' in user_data:
                logger.warning(f'Auth error: {user_data.get("code")}')
                return jsonify({'error': 'Unauthorized', 'code': user_data.get('code')}), 401

            # Store user info in Flask g object
            g.user = user_data
            g.user_id = user_data.get('id')
            g.token = token

        except Exception as e:
            logger.error(f'Authentication error: {str(e)}')
            return jsonify({'error': 'Authentication failed'}), 401

        # Call decorated function
        return f(*args, **kwargs)

    return decorated_function
