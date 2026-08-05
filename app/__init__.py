"""
Flask application factory.
Initializes and configures the Flask app with all required extensions.
"""

import logging
from flask import Flask
from flask_cors import CORS
from dotenv import load_dotenv

from app.config import get_config
from app.db import db, init_db

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_app(config=None):
    """
    Application factory function.
    Creates and configures the Flask application.

    Args:
        config (Config, optional): Configuration object. If None, uses get_config()

    Returns:
        Flask: Configured Flask application instance
    """
    # Load environment variables from .env file
    load_dotenv()

    # Create Flask app
    app = Flask(__name__)

    # Load configuration
    if config is None:
        config = get_config()
    app.config.from_object(config)

    # Initialize extensions
    CORS(app, origins=app.config['CORS_ORIGINS'])

    # Initialize database
    db.init_app(app)
    with app.app_context():
        # Import models to register them with SQLAlchemy
        from app import models  # noqa: F401
        db.create_all()

    # Register error handlers
    @app.errorhandler(404)
    def not_found(error):
        """Handle 404 errors."""
        return {'error': 'Not found'}, 404

    @app.errorhandler(500)
    def internal_error(error):
        """Handle 500 errors."""
        logger.error(f'Internal error: {error}')
        return {'error': 'Internal server error'}, 500

    # Health check endpoint
    @app.route('/health', methods=['GET'])
    def health():
        """Health check endpoint."""
        return {'status': 'healthy'}, 200

    # Log app initialization
    logger.info(f'Flask app initialized with config: {app.config["FLASK_ENV"]}')

    return app
