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
from app.cli import register_cli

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

    # Register blueprints
    # Main blueprint (dashboard, etc.)
    try:
        from app.routes.main import main_bp
        app.register_blueprint(main_bp)
        logger.info('Registered main blueprint')
    except (ImportError, ModuleNotFoundError):
        logger.warning('Main blueprint not yet implemented')

    # Auth blueprint (login page, register, login API)
    try:
        from app.routes.auth import auth_bp
        app.register_blueprint(auth_bp)
        logger.info('Registered auth blueprint')
    except (ImportError, ModuleNotFoundError):
        logger.warning('Auth blueprint not yet implemented')

    # Sessions blueprint
    try:
        from app.routes.sessions import sessions_bp
        app.register_blueprint(sessions_bp)
        logger.info('Registered sessions blueprint')
    except (ImportError, ModuleNotFoundError):
        logger.warning('Sessions blueprint not yet implemented')

    # Exercises blueprint
    try:
        from app.routes.exercises import exercises_bp
        app.register_blueprint(exercises_bp)
        logger.info('Registered exercises blueprint')
    except (ImportError, ModuleNotFoundError):
        logger.warning('Exercises blueprint not yet implemented')

    # Generator blueprint
    try:
        from app.routes.generator import generator_bp
        app.register_blueprint(generator_bp)
        logger.info('Registered generator blueprint')
    except (ImportError, ModuleNotFoundError):
        logger.warning('Generator blueprint not yet implemented')

    # Feedback blueprint
    try:
        from app.routes.feedback import feedback_bp
        app.register_blueprint(feedback_bp)
        logger.info('Registered feedback blueprint')
    except (ImportError, ModuleNotFoundError):
        logger.warning('Feedback blueprint not yet implemented')

    # API keys blueprint
    try:
        from app.routes.api_keys import api_keys_bp
        app.register_blueprint(api_keys_bp)
        logger.info('Registered API keys blueprint')
    except (ImportError, ModuleNotFoundError):
        logger.warning('API keys blueprint not yet implemented')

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

    # Register CLI commands
    register_cli(app)

    # Log app initialization
    logger.info(f'Flask app initialized with config: {app.config["FLASK_ENV"]}')

    return app
