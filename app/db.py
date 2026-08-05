"""
Database initialization module.
Initializes SQLAlchemy and database connection for the Flask app.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from flask_sqlalchemy import SQLAlchemy
import os

# Create declarative base for all models
Base = declarative_base()

# Create SQLAlchemy instance
db = SQLAlchemy(model_class=Base)


def init_db(app):
    """
    Initialize database with Flask app.

    Args:
        app (Flask): Flask application instance
    """
    db.init_app(app)

    with app.app_context():
        # Create all tables if they don't exist
        Base.metadata.create_all(db.engine)
