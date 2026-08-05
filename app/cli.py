"""
Flask CLI commands for database management.
Provides commands for initializing and managing the database.
"""

import click
from flask.cli import with_appcontext
from app.db import db, Base
import logging

logger = logging.getLogger(__name__)


@click.group()
def db_cli():
    """Database management commands."""
    pass


@db_cli.command('init')
@with_appcontext
def init_db_command():
    """
    Initialize the database and create all tables.

    Usage:
        flask db init
    """
    try:
        # Import models to register them with SQLAlchemy
        from app import models  # noqa: F401

        # Create all tables from models
        Base.metadata.create_all(db.engine)
        click.echo('Database initialized successfully.')
        logger.info('Database initialized via CLI command')
    except Exception as e:
        click.echo(f'Error initializing database: {str(e)}', err=True)
        logger.error(f'Database initialization failed: {str(e)}')
        raise


@db_cli.command('drop')
@with_appcontext
def drop_db_command():
    """
    Drop all database tables.
    WARNING: This will delete all data!

    Usage:
        flask db drop
    """
    if not click.confirm('This will delete all data! Are you sure?'):
        click.echo('Operation cancelled.')
        return

    try:
        # Import models to register them with SQLAlchemy
        from app import models  # noqa: F401

        # Drop all tables
        Base.metadata.drop_all(db.engine)
        click.echo('All tables dropped successfully.')
        logger.info('All database tables dropped via CLI command')
    except Exception as e:
        click.echo(f'Error dropping tables: {str(e)}', err=True)
        logger.error(f'Database drop failed: {str(e)}')
        raise


@db_cli.command('migrate')
@with_appcontext
def migrate_db_command():
    """
    Run database migrations.
    This is a placeholder for future migration support.

    Usage:
        flask db migrate
    """
    click.echo('Migration support coming soon.')
    logger.info('Migration command called (not yet implemented)')


def register_cli(app):
    """
    Register CLI commands with Flask app.

    Args:
        app (Flask): Flask application instance
    """
    app.cli.add_command(db_cli, name='db')
    logger.info('Database CLI commands registered')
