"""
Configuration module for Flask app.
Handles environment-based configuration for development and production.
"""

import os
from datetime import timedelta


class Config:
    """Base configuration."""

    # Flask Configuration
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')

    # Session Configuration
    SESSION_TIMEOUT_MINUTES = int(os.getenv('SESSION_TIMEOUT_MINUTES', 60))
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=SESSION_TIMEOUT_MINUTES)
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'

    # Supabase Configuration
    SUPABASE_URL = os.getenv('SUPABASE_URL', '')
    SUPABASE_KEY = os.getenv('SUPABASE_KEY', '')
    SUPABASE_SERVICE_ROLE_KEY = os.getenv('SUPABASE_SERVICE_ROLE_KEY', '')

    # Database Configuration
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'sqlite:///dev.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_pre_ping': True,
        'pool_recycle': 3600,
    }

    # AI Provider Configuration
    ANTHROPIC_API_KEY = os.getenv('ANTHROPIC_API_KEY', '')
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '')
    GOOGLE_API_KEY = os.getenv('GOOGLE_API_KEY', '')

    # AI Generation Timeout
    AI_GENERATION_TIMEOUT = 30  # seconds - Global constraint

    # Archive Configuration
    ARCHIVE_PATH = 'data/archive'
    ARCHIVE_READ_ONLY = True

    # API Configuration
    CORS_ORIGINS = ['http://localhost:3000', 'http://localhost:5000']

    # Dark Mode Only
    THEME = 'dark'

    # No External CDNs
    USE_CDN = False


class DevelopmentConfig(Config):
    """Development configuration."""

    DEBUG = True
    TESTING = False
    FLASK_ENV = 'development'
    SESSION_COOKIE_SECURE = False  # Allow non-HTTPS in development
    CORS_ORIGINS = ['*']  # Allow all origins in development


class ProductionConfig(Config):
    """Production configuration."""

    DEBUG = False
    TESTING = False
    FLASK_ENV = 'production'
    SESSION_COOKIE_SECURE = True
    CORS_ORIGINS = os.getenv('CORS_ORIGINS', '').split(',') if os.getenv('CORS_ORIGINS') else []


class TestingConfig(Config):
    """Testing configuration."""

    DEBUG = True
    TESTING = True
    FLASK_ENV = 'testing'
    SESSION_COOKIE_SECURE = False
    CORS_ORIGINS = ['*']


def get_config():
    """
    Get configuration based on FLASK_ENV environment variable.

    Returns:
        Config: Configuration class instance
    """
    env = os.getenv('FLASK_ENV', 'development').lower()

    config_map = {
        'development': DevelopmentConfig,
        'production': ProductionConfig,
        'testing': TestingConfig,
    }

    config_class = config_map.get(env, DevelopmentConfig)
    return config_class()
