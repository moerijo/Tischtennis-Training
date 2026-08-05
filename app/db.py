"""
Database initialization module.
Initializes SQLAlchemy and database connection for the Flask app.
Provides Supabase PostgreSQL connection and session management.
"""

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base, Session
from flask_sqlalchemy import SQLAlchemy
import os
import logging

logger = logging.getLogger(__name__)

# Create declarative base for all models
Base = declarative_base()

# Create SQLAlchemy instance
db = SQLAlchemy(model_class=Base)


class SupabaseDB:
    """
    Manages Supabase PostgreSQL database connection and operations.
    Handles session management, table creation, and connection cleanup.
    """

    def __init__(self, database_url: str = None):
        """
        Initialize Supabase database connection.

        Args:
            database_url (str, optional): PostgreSQL connection URL.
                                         If None, uses DATABASE_URL from environment.
                                         Format: postgresql://user:password@host:5432/database
        """
        self.database_url = database_url or os.getenv('DATABASE_URL', 'sqlite:///dev.db')
        self.engine = None
        self.SessionLocal = None
        self._init_engine()

    def _init_engine(self):
        """
        Initialize SQLAlchemy engine with connection pooling.
        Applies best practices for Supabase and production databases.
        """
        try:
            # Engine configuration with connection pooling
            engine_options = {
                'pool_pre_ping': True,  # Test connection before using
                'pool_recycle': 3600,   # Recycle connections every hour
            }

            # Add pool size configuration for production
            if not self.database_url.startswith('sqlite'):
                engine_options['pool_size'] = 10
                engine_options['max_overflow'] = 20

            self.engine = create_engine(
                self.database_url,
                echo=False,
                **engine_options
            )

            # Create session factory
            self.SessionLocal = sessionmaker(
                autocommit=False,
                autoflush=False,
                bind=self.engine
            )

            logger.info('SupabaseDB engine initialized successfully')
        except Exception as e:
            logger.error(f'Failed to initialize database engine: {str(e)}')
            raise

    def init_db(self):
        """
        Create all database tables from SQLAlchemy models.
        Uses metadata.create_all() for table creation.
        Idempotent - safe to call multiple times.
        """
        try:
            # Create all tables if they don't exist
            Base.metadata.create_all(self.engine)
            logger.info('Database tables initialized successfully')
        except Exception as e:
            logger.error(f'Failed to initialize database tables: {str(e)}')
            raise

    def get_session(self) -> Session:
        """
        Get a new database session for queries.

        Returns:
            Session: SQLAlchemy session for database operations

        Example:
            session = db_instance.get_session()
            try:
                users = session.query(User).all()
            finally:
                session.close()
        """
        if self.SessionLocal is None:
            raise RuntimeError('Database engine not initialized. Call init_db() first.')
        return self.SessionLocal()

    def close(self):
        """
        Close all database connections and clean up resources.
        Should be called during application shutdown.
        """
        try:
            if self.engine:
                self.engine.dispose()
                logger.info('Database connections closed successfully')
        except Exception as e:
            logger.error(f'Error closing database connections: {str(e)}')
            raise

    def test_connection(self) -> bool:
        """
        Test database connectivity.

        Returns:
            bool: True if connection successful, False otherwise
        """
        try:
            with self.engine.connect() as connection:
                connection.execute(text('SELECT 1'))
                logger.info('Database connection test successful')
                return True
        except Exception as e:
            logger.error(f'Database connection test failed: {str(e)}')
            return False


def init_db(app):
    """
    Initialize database with Flask app.
    Sets up SQLAlchemy and creates all tables.

    Args:
        app (Flask): Flask application instance
    """
    db.init_app(app)

    with app.app_context():
        # Import models to register them with SQLAlchemy
        from app import models  # noqa: F401

        # Create all tables if they don't exist
        Base.metadata.create_all(db.engine)
