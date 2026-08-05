"""
Unit tests for SQLAlchemy ORM Models.
Tests model creation, relationships, and serialization.
"""

import pytest
from datetime import datetime, date, timezone
from uuid import uuid4

from app import create_app
from app.db import db
from app.models import Session, SessionPhase, SessionExercise, SessionFeedback, SharedSession
from app.config import TestingConfig


@pytest.fixture
def app():
    """Create Flask app for testing."""
    app = create_app(config=TestingConfig())

    with app.app_context():
        # Create tables
        db.create_all()
        yield app
        # Cleanup
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """Create test client."""
    return app.test_client()


@pytest.fixture
def db_session(app):
    """Get database session."""
    with app.app_context():
        yield db.session


class TestSessionModel:
    """Tests for Session model."""

    def test_session_creation(self, db_session):
        """Test creating a Session."""
        session = Session(
            trainer_id=str(uuid4()),
            level='beginner',
            title='Beginner Warmup',
            description='A simple warmup session',
            duration_minutes=60
        )
        db_session.add(session)
        db_session.commit()

        assert session.id is not None
        assert session.trainer_id is not None
        assert session.level == 'beginner'
        assert session.title == 'Beginner Warmup'
        assert session.duration_minutes == 60
        assert session.is_template is False

    def test_session_to_dict(self, db_session):
        """Test Session.to_dict() serialization."""
        trainer_id = str(uuid4())
        session = Session(
            trainer_id=trainer_id,
            level='advanced',
            title='Advanced Technique',
            description='Focus on backhand',
            duration_minutes=60,
            is_template=True
        )
        db_session.add(session)
        db_session.commit()

        session_dict = session.to_dict()

        assert session_dict['id'] == session.id
        assert session_dict['trainer_id'] == trainer_id
        assert session_dict['level'] == 'advanced'
        assert session_dict['title'] == 'Advanced Technique'
        assert session_dict['description'] == 'Focus on backhand'
        assert session_dict['duration_minutes'] == 60
        assert session_dict['is_template'] is True
        assert 'created_at' in session_dict
        assert 'updated_at' in session_dict

    def test_session_timestamps(self, db_session):
        """Test Session timestamps are set correctly."""
        session = Session(
            trainer_id=str(uuid4()),
            level='beginner',
            title='Test Session'
        )
        db_session.add(session)
        db_session.commit()

        # Verify timestamps are set and are datetime objects
        assert session.created_at is not None
        assert session.updated_at is not None
        assert isinstance(session.created_at, datetime)
        assert isinstance(session.updated_at, datetime)

    def test_session_default_values(self, db_session):
        """Test Session default values."""
        session = Session(
            trainer_id=str(uuid4()),
            level='beginner',
            title='Default Values Test'
        )
        db_session.add(session)
        db_session.commit()

        assert session.duration_minutes == 60
        assert session.is_template is False


class TestSessionPhaseModel:
    """Tests for SessionPhase model."""

    def test_session_phase_creation(self, db_session):
        """Test creating a SessionPhase."""
        trainer_id = str(uuid4())
        session = Session(
            trainer_id=trainer_id,
            level='beginner',
            title='Test Session'
        )
        db_session.add(session)
        db_session.commit()

        phase = SessionPhase(
            session_id=session.id,
            phase_type='warmup',
            order_index=1,
            duration_minutes=10,
            notes='Warm up exercises'
        )
        db_session.add(phase)
        db_session.commit()

        assert phase.id is not None
        assert phase.session_id == session.id
        assert phase.phase_type == 'warmup'
        assert phase.order_index == 1
        assert phase.duration_minutes == 10

    def test_session_phase_relationship(self, db_session):
        """Test SessionPhase -> Session relationship."""
        session = Session(
            trainer_id=str(uuid4()),
            level='beginner',
            title='Test Session'
        )
        db_session.add(session)
        db_session.commit()

        phase = SessionPhase(
            session_id=session.id,
            phase_type='technique',
            order_index=2,
            duration_minutes=25
        )
        db_session.add(phase)
        db_session.commit()

        assert phase.session is not None
        assert phase.session.id == session.id

    def test_session_phases_relationship(self, db_session):
        """Test Session -> Phases relationship."""
        session = Session(
            trainer_id=str(uuid4()),
            level='beginner',
            title='Test Session'
        )
        db_session.add(session)
        db_session.commit()

        phase1 = SessionPhase(
            session_id=session.id,
            phase_type='warmup',
            order_index=1,
            duration_minutes=10
        )
        phase2 = SessionPhase(
            session_id=session.id,
            phase_type='technique',
            order_index=2,
            duration_minutes=25
        )
        db_session.add_all([phase1, phase2])
        db_session.commit()

        # Refresh to load relationship
        db_session.refresh(session)

        assert len(session.phases) == 2
        assert phase1 in session.phases
        assert phase2 in session.phases

    def test_session_phase_to_dict(self, db_session):
        """Test SessionPhase.to_dict() serialization."""
        session = Session(
            trainer_id=str(uuid4()),
            level='beginner',
            title='Test Session'
        )
        db_session.add(session)
        db_session.commit()

        phase = SessionPhase(
            session_id=session.id,
            phase_type='cooldown',
            order_index=4,
            duration_minutes=5,
            notes='Cool down'
        )
        db_session.add(phase)
        db_session.commit()

        phase_dict = phase.to_dict()

        assert phase_dict['id'] == phase.id
        assert phase_dict['session_id'] == session.id
        assert phase_dict['phase_type'] == 'cooldown'
        assert phase_dict['order_index'] == 4
        assert phase_dict['duration_minutes'] == 5
        assert phase_dict['notes'] == 'Cool down'

    def test_session_phase_cascade_delete(self, db_session):
        """Test SessionPhase cascade delete on Session deletion."""
        session = Session(
            trainer_id=str(uuid4()),
            level='beginner',
            title='Test Session'
        )
        db_session.add(session)
        db_session.commit()

        phase = SessionPhase(
            session_id=session.id,
            phase_type='warmup',
            order_index=1,
            duration_minutes=10
        )
        db_session.add(phase)
        db_session.commit()

        phase_id = phase.id
        session_id = session.id

        # Delete session
        db_session.delete(session)
        db_session.commit()

        # Phase should be deleted
        deleted_phase = db_session.query(SessionPhase).filter_by(id=phase_id).first()
        assert deleted_phase is None


class TestSessionExerciseModel:
    """Tests for SessionExercise model."""

    def test_session_exercise_creation(self, db_session):
        """Test creating a SessionExercise."""
        session = Session(
            trainer_id=str(uuid4()),
            level='beginner',
            title='Test Session'
        )
        db_session.add(session)
        db_session.commit()

        phase = SessionPhase(
            session_id=session.id,
            phase_type='warmup',
            order_index=1,
            duration_minutes=10
        )
        db_session.add(phase)
        db_session.commit()

        exercise = SessionExercise(
            phase_id=phase.id,
            exercise_id='tt-trainingde_kondition',
            exercise_title='Konditionstraining',
            exercise_source='Tischtennis Training',
            duration_minutes=5,
            order_index=1,
            custom_notes='Focus on speed'
        )
        db_session.add(exercise)
        db_session.commit()

        assert exercise.id is not None
        assert exercise.phase_id == phase.id
        assert exercise.exercise_id == 'tt-trainingde_kondition'
        assert exercise.exercise_title == 'Konditionstraining'
        assert exercise.duration_minutes == 5

    def test_session_exercise_to_dict(self, db_session):
        """Test SessionExercise.to_dict() serialization."""
        session = Session(
            trainer_id=str(uuid4()),
            level='beginner',
            title='Test Session'
        )
        db_session.add(session)
        db_session.commit()

        phase = SessionPhase(
            session_id=session.id,
            phase_type='technique',
            order_index=2,
            duration_minutes=25
        )
        db_session.add(phase)
        db_session.commit()

        exercise = SessionExercise(
            phase_id=phase.id,
            exercise_id='tt-technique_backhand',
            exercise_title='Backhand Training',
            exercise_source='Source',
            duration_minutes=10,
            order_index=1,
            custom_notes='Notes'
        )
        db_session.add(exercise)
        db_session.commit()

        exercise_dict = exercise.to_dict()

        assert exercise_dict['id'] == exercise.id
        assert exercise_dict['phase_id'] == phase.id
        assert exercise_dict['exercise_id'] == 'tt-technique_backhand'
        assert exercise_dict['exercise_title'] == 'Backhand Training'
        assert exercise_dict['duration_minutes'] == 10
        assert exercise_dict['order_index'] == 1

    def test_session_phase_exercises_relationship(self, db_session):
        """Test SessionPhase -> Exercises relationship."""
        session = Session(
            trainer_id=str(uuid4()),
            level='beginner',
            title='Test Session'
        )
        db_session.add(session)
        db_session.commit()

        phase = SessionPhase(
            session_id=session.id,
            phase_type='systems',
            order_index=3,
            duration_minutes=20
        )
        db_session.add(phase)
        db_session.commit()

        ex1 = SessionExercise(
            phase_id=phase.id,
            exercise_id='ex1',
            exercise_title='Exercise 1',
            duration_minutes=10,
            order_index=1
        )
        ex2 = SessionExercise(
            phase_id=phase.id,
            exercise_id='ex2',
            exercise_title='Exercise 2',
            duration_minutes=10,
            order_index=2
        )
        db_session.add_all([ex1, ex2])
        db_session.commit()

        # Refresh to load relationship
        db_session.refresh(phase)

        assert len(phase.exercises) == 2
        assert ex1 in phase.exercises
        assert ex2 in phase.exercises


class TestSessionFeedbackModel:
    """Tests for SessionFeedback model."""

    def test_session_feedback_creation(self, db_session):
        """Test creating SessionFeedback."""
        session = Session(
            trainer_id=str(uuid4()),
            level='beginner',
            title='Test Session'
        )
        db_session.add(session)
        db_session.commit()

        feedback = SessionFeedback(
            session_id=session.id,
            trainer_id=session.trainer_id,
            execution_date=date.today(),
            completed=True,
            overall_rating=4,
            notes='Great session',
            exercises_completed='ex1,ex2,ex3'
        )
        db_session.add(feedback)
        db_session.commit()

        assert feedback.id is not None
        assert feedback.session_id == session.id
        assert feedback.completed is True
        assert feedback.overall_rating == 4

    def test_session_feedback_to_dict(self, db_session):
        """Test SessionFeedback.to_dict() serialization."""
        trainer_id = str(uuid4())
        session = Session(
            trainer_id=trainer_id,
            level='advanced',
            title='Test Session'
        )
        db_session.add(session)
        db_session.commit()

        feedback = SessionFeedback(
            session_id=session.id,
            trainer_id=trainer_id,
            execution_date=date.today(),
            completed=True,
            overall_rating=5,
            notes='Excellent',
            exercises_completed='ex1,ex2'
        )
        db_session.add(feedback)
        db_session.commit()

        feedback_dict = feedback.to_dict()

        assert feedback_dict['id'] == feedback.id
        assert feedback_dict['session_id'] == session.id
        assert feedback_dict['trainer_id'] == trainer_id
        assert feedback_dict['completed'] is True
        assert feedback_dict['overall_rating'] == 5
        assert feedback_dict['notes'] == 'Excellent'

    def test_session_feedback_relationship(self, db_session):
        """Test SessionFeedback -> Session relationship."""
        session = Session(
            trainer_id=str(uuid4()),
            level='beginner',
            title='Test Session'
        )
        db_session.add(session)
        db_session.commit()

        feedback = SessionFeedback(
            session_id=session.id,
            trainer_id=session.trainer_id,
            execution_date=date.today(),
            completed=True,
            overall_rating=3
        )
        db_session.add(feedback)
        db_session.commit()

        assert feedback.session is not None
        assert feedback.session.id == session.id

    def test_session_feedback_cascade_delete(self, db_session):
        """Test SessionFeedback cascade delete on Session deletion."""
        session = Session(
            trainer_id=str(uuid4()),
            level='beginner',
            title='Test Session'
        )
        db_session.add(session)
        db_session.commit()

        feedback = SessionFeedback(
            session_id=session.id,
            trainer_id=session.trainer_id,
            execution_date=date.today()
        )
        db_session.add(feedback)
        db_session.commit()

        feedback_id = feedback.id

        # Delete session
        db_session.delete(session)
        db_session.commit()

        # Feedback should be deleted
        deleted_feedback = db_session.query(SessionFeedback).filter_by(id=feedback_id).first()
        assert deleted_feedback is None


class TestSharedSessionModel:
    """Tests for SharedSession model."""

    def test_shared_session_creation(self, db_session):
        """Test creating SharedSession."""
        trainer1_id = str(uuid4())
        trainer2_id = str(uuid4())

        session = Session(
            trainer_id=trainer1_id,
            level='beginner',
            title='Test Session'
        )
        db_session.add(session)
        db_session.commit()

        shared = SharedSession(
            session_id=session.id,
            owner_id=trainer1_id,
            shared_with_id=trainer2_id
        )
        db_session.add(shared)
        db_session.commit()

        assert shared.id is not None
        assert shared.session_id == session.id
        assert shared.owner_id == trainer1_id
        assert shared.shared_with_id == trainer2_id

    def test_shared_session_to_dict(self, db_session):
        """Test SharedSession.to_dict() serialization."""
        trainer1_id = str(uuid4())
        trainer2_id = str(uuid4())

        session = Session(
            trainer_id=trainer1_id,
            level='beginner',
            title='Test Session'
        )
        db_session.add(session)
        db_session.commit()

        shared = SharedSession(
            session_id=session.id,
            owner_id=trainer1_id,
            shared_with_id=trainer2_id
        )
        db_session.add(shared)
        db_session.commit()

        shared_dict = shared.to_dict()

        assert shared_dict['id'] == shared.id
        assert shared_dict['session_id'] == session.id
        assert shared_dict['owner_id'] == trainer1_id
        assert shared_dict['shared_with_id'] == trainer2_id
        assert 'created_at' in shared_dict

    def test_shared_session_cascade_delete(self, db_session):
        """Test SharedSession cascade delete on Session deletion."""
        trainer1_id = str(uuid4())
        trainer2_id = str(uuid4())

        session = Session(
            trainer_id=trainer1_id,
            level='beginner',
            title='Test Session'
        )
        db_session.add(session)
        db_session.commit()

        shared = SharedSession(
            session_id=session.id,
            owner_id=trainer1_id,
            shared_with_id=trainer2_id
        )
        db_session.add(shared)
        db_session.commit()

        shared_id = shared.id

        # Delete session
        db_session.delete(session)
        db_session.commit()

        # Shared should be deleted
        deleted_shared = db_session.query(SharedSession).filter_by(id=shared_id).first()
        assert deleted_shared is None


class TestCompleteSessionWorkflow:
    """Integration tests for complete session workflow."""

    def test_full_session_with_phases_and_exercises(self, db_session):
        """Test creating a complete session with phases and exercises."""
        trainer_id = str(uuid4())

        # Create session
        session = Session(
            trainer_id=trainer_id,
            level='beginner',
            title='Complete Workout',
            description='A full workout'
        )
        db_session.add(session)
        db_session.commit()

        # Create warmup phase
        warmup = SessionPhase(
            session_id=session.id,
            phase_type='warmup',
            order_index=1,
            duration_minutes=10
        )
        db_session.add(warmup)
        db_session.commit()

        # Add exercises to warmup
        ex1 = SessionExercise(
            phase_id=warmup.id,
            exercise_id='warmup_1',
            exercise_title='Cardio Warmup',
            duration_minutes=5,
            order_index=1
        )
        ex2 = SessionExercise(
            phase_id=warmup.id,
            exercise_id='warmup_2',
            exercise_title='Stretching',
            duration_minutes=5,
            order_index=2
        )
        db_session.add_all([ex1, ex2])
        db_session.commit()

        # Create technique phase
        technique = SessionPhase(
            session_id=session.id,
            phase_type='technique',
            order_index=2,
            duration_minutes=25
        )
        db_session.add(technique)
        db_session.commit()

        # Query back and verify
        db_session.refresh(session)

        session_dict = session.to_dict(include_phases=True)

        assert len(session_dict['phases']) == 2
        assert session_dict['phases'][0]['phase_type'] == 'warmup'
        assert len(session_dict['phases'][0]['exercises']) == 2

    def test_session_with_feedback(self, db_session):
        """Test session with feedback."""
        trainer_id = str(uuid4())

        session = Session(
            trainer_id=trainer_id,
            level='advanced',
            title='Advanced Session'
        )
        db_session.add(session)
        db_session.commit()

        feedback1 = SessionFeedback(
            session_id=session.id,
            trainer_id=trainer_id,
            execution_date=date.today(),
            completed=True,
            overall_rating=5
        )
        feedback2 = SessionFeedback(
            session_id=session.id,
            trainer_id=trainer_id,
            execution_date=date.today(),
            completed=True,
            overall_rating=4
        )
        db_session.add_all([feedback1, feedback2])
        db_session.commit()

        # Refresh to load relationship
        db_session.refresh(session)

        assert len(session.feedback) == 2
        session_dict = session.to_dict(include_feedback=True)
        assert len(session_dict['feedback']) == 2
