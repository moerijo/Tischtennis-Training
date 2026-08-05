"""
Main application routes for dashboard and home pages.
Requires authentication for dashboard access.
"""

import logging
from flask import Blueprint, render_template
from app.auth import login_required

logger = logging.getLogger(__name__)

main_bp = Blueprint('main', __name__)


@main_bp.route('/', methods=['GET'])
def index():
    """Home page - redirect or show welcome."""
    return {'message': 'Tischtennis Training API. Visit /dashboard for UI.'}, 200


@main_bp.route('/dashboard', methods=['GET'])
@login_required
def dashboard():
    """
    Main dashboard page for session management.
    Requires authentication.

    Shows:
    - List of training sessions
    - Session creation interface (rule-based and AI)
    - Session details and management
    """
    logger.info('Dashboard page loaded')
    return render_template('dashboard.html')
