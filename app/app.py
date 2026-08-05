"""
Main entry point for the Flask application.
Run this file to start the development server: python app/app.py
"""

import os
import logging
from app import create_app

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """Main entry point for the application."""
    # Create app using factory
    app = create_app()

    # Get configuration
    host = os.getenv('FLASK_HOST', '127.0.0.1')
    port = int(os.getenv('FLASK_PORT', 5000))
    debug = app.config['DEBUG']

    logger.info(f'Starting Flask app on {host}:{port} (debug={debug})')

    # Run development server
    app.run(host=host, port=port, debug=debug)


if __name__ == '__main__':
    main()
