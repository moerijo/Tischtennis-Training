"""
Authentication Routes.

Serves the login/registration page and JSON endpoints that wrap
SupabaseAuth for trainer registration and sign-in.
"""

import logging
from flask import Blueprint, render_template, request, jsonify

from app.auth import SupabaseAuth

logger = logging.getLogger(__name__)

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['GET'])
def login_page():
    """Render the login/registration page. No authentication required."""
    return render_template('login.html')


@auth_bp.route('/api/auth/register', methods=['POST'])
def register():
    """
    Register a new trainer account.

    Request body (JSON): {"email": str, "password": str, "name": str}

    Response (201 Created): {"id", "email", "name", "created_at"}
    Response (400 Bad Request): {"error", "code"}
    """
    data = request.get_json(silent=True) or {}

    try:
        auth = SupabaseAuth()
        result = auth.sign_up(
            data.get('email', ''),
            data.get('password', ''),
            data.get('name', '')
        )

        if 'error' in result:
            return jsonify(result), 400

        return jsonify(result), 201

    except Exception as e:
        logger.error(f'Error in register: {str(e)}')
        return jsonify({'error': 'Internal server error'}), 500


@auth_bp.route('/api/auth/login', methods=['POST'])
def login():
    """
    Sign in a trainer and return a JWT access token.

    Request body (JSON): {"email": str, "password": str}

    Response (200 OK): {"access_token", "refresh_token", "user"}
    Response (401 Unauthorized): {"error", "code"}
    """
    data = request.get_json(silent=True) or {}

    try:
        auth = SupabaseAuth()
        result = auth.sign_in(
            data.get('email', ''),
            data.get('password', '')
        )

        if 'error' in result:
            return jsonify(result), 401

        return jsonify(result), 200

    except Exception as e:
        logger.error(f'Error in login: {str(e)}')
        return jsonify({'error': 'Internal server error'}), 500
