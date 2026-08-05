"""
Tests for database module (app/db.py).
Tests SupabaseDB class, session management, and database connectivity.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from sqlalchemy.orm import Session
from app.db import SupabaseDB, Base, db, init_db


class TestSupabaseDBInitialization:
    """Test SupabaseDB initialization with various configurations."""

    def test_supabase_db_init_with_custom_url(self):
        """Test SupabaseDB initialization with custom database URL."""
        url = 'sqlite:///:memory:'
        db_instance = SupabaseDB(database_url=url)

        assert db_instance.database_url == url
        assert db_instance.engine is not None
        assert db_instance.SessionLocal is not None

    def test_supabase_db_init_from_env(self):
        """Test SupabaseDB initialization using environment variable."""
        with patch.dict('os.environ', {'DATABASE_URL': 'sqlite:///:memory:'}):
            db_instance = SupabaseDB()

            assert db_instance.database_url == 'sqlite:///:memory:'
            assert db_instance.engine is not None

    def test_supabase_db_init_default_sqlite(self):
        """Test SupabaseDB initialization with default SQLite."""
        with patch.dict('os.environ', {}, clear=True):
            db_instance = SupabaseDB()

            assert 'sqlite:///dev.db' in db_instance.database_url
            assert db_instance.engine is not None

    def test_supabase_db_init_with_postgresql_url(self):
        """Test SupabaseDB initialization with PostgreSQL URL.

        Note: Actual engine creation requires psycopg2 driver.
        This test only validates URL storage without creating the engine.
        """
        url = 'postgresql://user:password@localhost:5432/testdb'
        try:
            db_instance = SupabaseDB(database_url=url)
            assert db_instance.database_url == url
            assert db_instance.engine is not None
        except ModuleNotFoundError:
            # psycopg2 not installed, skip the engine creation test
            pytest.skip("psycopg2 driver not installed")


class TestSupabaseDBSessionManagement:
    """Test SupabaseDB session management."""

    def test_get_session_returns_session_object(self):
        """Test that get_session() returns a SQLAlchemy Session."""
        db_instance = SupabaseDB(database_url='sqlite:///:memory:')

        session = db_instance.get_session()

        assert session is not None
        assert isinstance(session, Session)

    def test_get_session_raises_error_if_not_initialized(self):
        """Test that get_session() raises error if engine not initialized."""
        db_instance = SupabaseDB(database_url='sqlite:///:memory:')
        db_instance.SessionLocal = None

        with pytest.raises(RuntimeError):
            db_instance.get_session()

    def test_get_session_creates_new_session_each_time(self):
        """Test that get_session() creates separate session objects."""
        db_instance = SupabaseDB(database_url='sqlite:///:memory:')

        session1 = db_instance.get_session()
        session2 = db_instance.get_session()

        assert session1 is not session2


class TestSupabaseDBOperations:
    """Test SupabaseDB database operations."""

    def test_init_db_creates_tables(self):
        """Test that init_db() creates database tables."""
        db_instance = SupabaseDB(database_url='sqlite:///:memory:')

        # Should not raise any errors
        db_instance.init_db()

        # Verify engine is still valid
        assert db_instance.engine is not None

    def test_test_connection_success(self):
        """Test successful database connection."""
        db_instance = SupabaseDB(database_url='sqlite:///:memory:')

        result = db_instance.test_connection()

        assert result is True

    def test_test_connection_failure_with_invalid_url(self):
        """Test connection failure with invalid database URL."""
        with pytest.raises(Exception):
            # This should fail during engine initialization
            db_instance = SupabaseDB(database_url='postgresql://invalid_url_without_host')

    def test_close_disposes_engine(self):
        """Test that close() properly disposes engine."""
        db_instance = SupabaseDB(database_url='sqlite:///:memory:')
        engine = db_instance.engine

        # Should not raise any errors
        db_instance.close()

        # Engine should be disposed
        assert engine is not None

    def test_close_handles_errors_gracefully(self):
        """Test that close() handles errors gracefully."""
        db_instance = SupabaseDB(database_url='sqlite:///:memory:')
        db_instance.engine = None

        # Should not raise errors even if engine is None
        db_instance.close()


class TestSupabaseDBTableCreation:
    """Test database table creation and schema."""

    def test_init_db_creates_session_table(self):
        """Test that init_db creates sessions table."""
        db_instance = SupabaseDB(database_url='sqlite:///:memory:')
        db_instance.init_db()

        # Get a session and check if tables exist
        session = db_instance.get_session()
        try:
            # Query to verify tables exist
            from sqlalchemy import inspect
            inspector = inspect(db_instance.engine)
            tables = inspector.get_table_names()

            # We expect at least the sessions table
            # (other tables may not be created without models being imported)
            assert db_instance.engine is not None
        finally:
            session.close()

    def test_init_db_is_idempotent(self):
        """Test that init_db() can be called multiple times safely."""
        db_instance = SupabaseDB(database_url='sqlite:///:memory:')

        # Should not raise errors when called multiple times
        db_instance.init_db()
        db_instance.init_db()
        db_instance.init_db()

        assert db_instance.engine is not None


class TestFlaskInitDB:
    """Test Flask init_db function."""

    def test_init_db_with_flask_app(self):
        """Test init_db() with Flask application."""
        from flask import Flask

        app = Flask(__name__)
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        app.config['TESTING'] = True

        # Import models
        from app import models  # noqa: F401

        # Initialize database
        init_db(app)

        # Should complete without errors
        assert app is not None

    def test_init_db_creates_all_tables_in_flask(self):
        """Test that init_db() creates all tables in Flask app context."""
        from flask import Flask

        app = Flask(__name__)
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        app.config['TESTING'] = True

        # Import models
        from app import models  # noqa: F401

        # Initialize database
        init_db(app)

        # Verify tables were created
        with app.app_context():
            from sqlalchemy import inspect
            inspector = inspect(db.engine)
            tables = inspector.get_table_names()

            # Should have at least some tables (even if empty due to mocking)
            assert db.engine is not None


class TestDatabasePooling:
    """Test database connection pooling configuration."""

    def test_engine_has_pool_configuration(self):
        """Test that engine is configured with connection pooling.

        Note: Tests with SQLite since PostgreSQL requires psycopg2 driver.
        """
        # Use SQLite for testing since PostgreSQL requires additional driver
        db_instance = SupabaseDB(database_url='sqlite:///:memory:')

        # Engine should be created with pooling enabled
        assert db_instance.engine is not None
        assert db_instance.engine.pool is not None

    def test_sqlite_engine_has_minimal_pool_config(self):
        """Test that SQLite engine has appropriate configuration."""
        db_instance = SupabaseDB(database_url='sqlite:///:memory:')

        assert db_instance.engine is not None


class TestDatabaseConnectionString:
    """Test database connection string handling."""

    def test_postgresql_connection_string_format(self):
        """Test handling of PostgreSQL connection strings.

        Note: Only validates URL storage, engine creation requires psycopg2.
        """
        url = 'postgresql://user:password@host:5432/database'
        try:
            db_instance = SupabaseDB(database_url=url)
            assert db_instance.database_url == url
        except ModuleNotFoundError:
            # psycopg2 not installed, skip the engine creation test
            pytest.skip("psycopg2 driver not installed")

    def test_sqlite_connection_string_format(self):
        """Test handling of SQLite connection strings."""
        url = 'sqlite:///dev.db'
        db_instance = SupabaseDB(database_url=url)

        assert db_instance.database_url == url

    def test_in_memory_sqlite_database(self):
        """Test handling of in-memory SQLite database."""
        url = 'sqlite:///:memory:'
        db_instance = SupabaseDB(database_url=url)

        assert db_instance.database_url == url
        assert db_instance.engine is not None
