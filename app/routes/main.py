"""
Main application routes for dashboard and home pages.
"""

import logging
from flask import Blueprint, render_template

logger = logging.getLogger(__name__)

main_bp = Blueprint('main', __name__)


@main_bp.route('/', methods=['GET'])
def index():
    """Home page - redirect or show welcome."""
    return {'message': 'Tischtennis Training API. Visit /dashboard for UI.'}, 200


@main_bp.route('/dashboard', methods=['GET'])
def dashboard():
    """
    Main dashboard page for session management.

    The page itself loads without authentication — the auth.js guard
    redirects to /login client-side if no token is stored, and every
    data-fetching API call underneath (/api/sessions/*) still enforces
    @login_required server-side.

    Shows:
    - List of training sessions
    - Session creation interface (rule-based and AI)
    - Session details and management
    """
    logger.info('Dashboard page loaded')
    return render_template('dashboard.html')
