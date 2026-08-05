"""
SQLAlchemy ORM Models for the Tischtennis Training Web App.
Defines database models for Sessions, Phases, Exercises, Feedback, and Sharing.
"""

from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import Column, String, Integer, Text, Boolean, DateTime, Date, ForeignKey, Index
from sqlalchemy.orm import relationship
from app.db import Base


class Session(Base):
    """
    Training Session Model.
    Represents a 60-minute training session created by a trainer.
    """
    __tablename__ = 'sessions'

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    trainer_id = Column(String(36), nullable=False, index=True)
    level = Column(String(20), nullable=False)  # 'beginner' or 'advanced'
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    duration_minutes = Column(Integer, default=60, nullable=False)
    is_template = Column(Boolean, default=False)
    ai_generated = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    phases = relationship(
        'SessionPhase',
        back_populates='session',
        cascade='all, delete-orphan',
        lazy='joined'
    )
    feedback = relationship(
        'SessionFeedback',
        back_populates='session',
        cascade='all, delete-orphan'
    )
    shared = relationship(
        'SharedSession',
        back_populates='session',
        cascade='all, delete-orphan',
        foreign_keys='SharedSession.session_id'
    )

    # Indexes
    __table_args__ = (
        Index('idx_sessions_trainer', 'trainer_id'),
    )

    def to_dict(self, include_phases=False, include_feedback=False):
        """
        Convert Session to dictionary for JSON serialization.

        Args:
            include_phases (bool): Include phases in response
            include_feedback (bool): Include feedback in response

        Returns:
            dict: Session data
        """
        data = {
            'id': self.id,
            'trainer_id': self.trainer_id,
            'level': self.level,
            'title': self.title,
            'description': self.description,
            'duration_minutes': self.duration_minutes,
            'is_template': self.is_template,
            'ai_generated': self.ai_generated,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }

        if include_phases:
            data['phases'] = [phase.to_dict(include_exercises=True) for phase in self.phases]

        if include_feedback:
            data['feedback'] = [fb.to_dict() for fb in self.feedback]

        return data


class SessionPhase(Base):
    """
    Session Phase Model.
    Represents a phase within a training session (warmup, technique, systems, cooldown).
    """
    __tablename__ = 'session_phases'

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    session_id = Column(String(36), ForeignKey('sessions.id', ondelete='CASCADE'), nullable=False, index=True)
    phase_type = Column(String(20), nullable=False)  # 'warmup', 'technique', 'systems', 'cooldown'
    order_index = Column(Integer, nullable=False)
    duration_minutes = Column(Integer, nullable=False)
    notes = Column(Text, nullable=True)

    # Relationships
    session = relationship('Session', back_populates='phases')
    exercises = relationship(
        'SessionExercise',
        back_populates='phase',
        cascade='all, delete-orphan',
        lazy='joined'
    )

    # Indexes
    __table_args__ = (
        Index('idx_phases_session', 'session_id'),
    )

    def to_dict(self, include_exercises=False):
        """
        Convert SessionPhase to dictionary for JSON serialization.

        Args:
            include_exercises (bool): Include exercises in response

        Returns:
            dict: Phase data
        """
        data = {
            'id': self.id,
            'session_id': self.session_id,
            'phase_type': self.phase_type,
            'order_index': self.order_index,
            'duration_minutes': self.duration_minutes,
            'notes': self.notes,
        }

        if include_exercises:
            data['exercises'] = [ex.to_dict() for ex in self.exercises]

        return data


class SessionExercise(Base):
    """
    Session Exercise Model.
    Represents an exercise within a phase of a training session.
    """
    __tablename__ = 'session_exercises'

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    phase_id = Column(String(36), ForeignKey('session_phases.id', ondelete='CASCADE'), nullable=False, index=True)
    exercise_id = Column(String(255), nullable=False)  # Reference to archive (e.g., "tt-trainingde_kondition")
    exercise_title = Column(String(255), nullable=False)
    exercise_source = Column(String(255), nullable=True)
    duration_minutes = Column(Integer, nullable=False)
    order_index = Column(Integer, nullable=False)
    custom_notes = Column(Text, nullable=True)

    # Relationships
    phase = relationship('SessionPhase', back_populates='exercises')

    # Indexes
    __table_args__ = (
        Index('idx_exercises_phase', 'phase_id'),
    )

    def to_dict(self):
        """
        Convert SessionExercise to dictionary for JSON serialization.

        Returns:
            dict: Exercise data
        """
        return {
            'id': self.id,
            'phase_id': self.phase_id,
            'exercise_id': self.exercise_id,
            'exercise_title': self.exercise_title,
            'exercise_source': self.exercise_source,
            'duration_minutes': self.duration_minutes,
            'order_index': self.order_index,
            'custom_notes': self.custom_notes,
        }


class SessionFeedback(Base):
    """
    Session Feedback Model.
    Represents feedback and execution logs for a training session.
    """
    __tablename__ = 'session_feedback'

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    session_id = Column(String(36), ForeignKey('sessions.id', ondelete='CASCADE'), nullable=False, index=True)
    trainer_id = Column(String(36), nullable=False)
    execution_date = Column(Date, nullable=False)
    completed = Column(Boolean, default=False)
    overall_rating = Column(Integer, nullable=True)  # 1-5
    notes = Column(Text, nullable=True)
    exercises_completed = Column(Text, nullable=True)  # Store as JSON string or comma-separated list of exercise IDs
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    session = relationship('Session', back_populates='feedback')

    # Indexes
    __table_args__ = (
        Index('idx_feedback_session', 'session_id'),
    )

    def to_dict(self):
        """
        Convert SessionFeedback to dictionary for JSON serialization.

        Returns:
            dict: Feedback data
        """
        return {
            'id': self.id,
            'session_id': self.session_id,
            'trainer_id': self.trainer_id,
            'execution_date': self.execution_date.isoformat() if self.execution_date else None,
            'completed': self.completed,
            'overall_rating': self.overall_rating,
            'notes': self.notes,
            'exercises_completed': self.exercises_completed,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class SharedSession(Base):
    """
    Shared Session Model.
    Represents sharing of sessions between trainers.
    """
    __tablename__ = 'shared_sessions'

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    session_id = Column(String(36), ForeignKey('sessions.id', ondelete='CASCADE'), nullable=False)
    owner_id = Column(String(36), nullable=False)
    shared_with_id = Column(String(36), nullable=False, index=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    session = relationship('Session', back_populates='shared')

    # Indexes
    __table_args__ = (
        Index('idx_shared_sessions_session', 'session_id'),
        Index('idx_shared_sessions_shared_with', 'shared_with_id'),
    )

    def to_dict(self):
        """
        Convert SharedSession to dictionary for JSON serialization.

        Returns:
            dict: Shared session data
        """
        return {
            'id': self.id,
            'session_id': self.session_id,
            'owner_id': self.owner_id,
            'shared_with_id': self.shared_with_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class TrainerAPIKey(Base):
    """
    Trainer API Key Model.
    Stores encrypted API keys for trainers to access AI models (Claude, GPT-4, Gemini).
    """
    __tablename__ = 'trainer_api_keys'

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    trainer_id = Column(String(36), nullable=False, index=True)
    provider = Column(String(20), nullable=False)  # 'claude', 'gpt4', 'gemini'
    api_key_encrypted = Column(Text, nullable=False)
    is_active = Column(Boolean, default=True)
    last_used = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    # Indexes for efficient lookups
    __table_args__ = (
        Index('idx_trainer_api_keys_trainer', 'trainer_id'),
        Index('idx_trainer_api_keys_provider', 'provider'),
        Index('idx_trainer_api_keys_trainer_provider', 'trainer_id', 'provider'),
    )

    def to_dict(self, include_key=False):
        """
        Convert TrainerAPIKey to dictionary for JSON serialization.

        Args:
            include_key (bool): If True, include encrypted key. Never include in API responses to clients!

        Returns:
            dict: Key metadata (without sensitive data by default)
        """
        return {
            'id': self.id,
            'provider': self.provider,
            'is_active': self.is_active,
            'last_used': self.last_used.isoformat() if self.last_used else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'api_key_encrypted': self.api_key_encrypted if include_key else None,
        }
