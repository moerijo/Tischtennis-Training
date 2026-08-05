"""
Session Management REST API Endpoints.

Provides endpoints for:
- Generating training sessions (rule-based and AI-powered)
- Listing and retrieving sessions
- Updating and deleting sessions

All endpoints require authentication (login_required).
"""

import logging
from flask import Blueprint, request, jsonify, g
from sqlalchemy.orm import Session as SQLSession

from app.auth import login_required
from app.db import db
from app.models import Session, SessionPhase, SessionExercise
from app.services.exercise_loader import ExerciseLoader
from app.services.generator_service import SessionGenerator
from app.services.ai_generator import AISessionGenerator
from app.services.api_key_manager import APIKeyManager

logger = logging.getLogger(__name__)

sessions_bp = Blueprint('sessions', __name__, url_prefix='/api/sessions')


def _serialize_session_full(session: Session) -> dict:
    """
    Serialize a Session with all phases and exercises.

    Args:
        session: Session ORM object

    Returns:
        dict: Full session data with phases and exercises
    """
    return {
        'session_id': session.id,
        'level': session.level,
        'title': session.title,
        'description': session.description,
        'duration_minutes': session.duration_minutes,
        'is_template': session.is_template,
        'ai_generated': False,  # Add AI generation flag if stored in DB
        'created_at': session.created_at.isoformat() if session.created_at else None,
        'updated_at': session.updated_at.isoformat() if session.updated_at else None,
        'phases': [
            {
                'phase_id': phase.id,
                'phase_type': phase.phase_type,
                'order_index': phase.order_index,
                'duration_minutes': phase.duration_minutes,
                'notes': phase.notes,
                'exercises': [
                    {
                        'exercise_id': ex.exercise_id,
                        'exercise_title': ex.exercise_title,
                        'exercise_source': ex.exercise_source,
                        'duration_minutes': ex.duration_minutes,
                        'order_index': ex.order_index,
                        'custom_notes': ex.custom_notes,
                    }
                    for ex in sorted(phase.exercises, key=lambda e: e.order_index)
                ]
            }
            for phase in sorted(session.phases, key=lambda p: p.order_index)
        ]
    }


def _serialize_session_summary(session: Session) -> dict:
    """
    Serialize a Session for list view (minimal data).

    Args:
        session: Session ORM object

    Returns:
        dict: Minimal session data for list view
    """
    return {
        'session_id': session.id,
        'title': session.title,
        'level': session.level,
        'created_at': session.created_at.isoformat() if session.created_at else None,
        'ai_generated': False,  # Add AI generation flag if stored in DB
        'is_template': session.is_template,
    }


def _save_session_to_db(trainer_id: str, session_data: dict, title: str = None) -> Session:
    """
    Save a generated session to database.

    Args:
        trainer_id: Trainer's user ID
        session_data: Session data from generator (dict with phases)
        title: Optional custom title for session

    Returns:
        Session: Saved ORM object
    """
    # Create Session record
    session = Session(
        trainer_id=trainer_id,
        level=session_data['level'],
        title=title or f"{session_data['level'].capitalize()} Training",
        duration_minutes=session_data.get('total_minutes', 60),
        is_template=False,
    )
    db.session.add(session)
    db.session.flush()  # Get the session ID before adding phases

    # Create SessionPhase and SessionExercise records
    for phase_idx, phase_data in enumerate(session_data.get('phases', [])):
        phase = SessionPhase(
            session_id=session.id,
            phase_type=phase_data['phase_type'],
            order_index=phase_idx,
            duration_minutes=phase_data['duration_minutes'],
            notes=None,
        )
        db.session.add(phase)
        db.session.flush()

        # Add exercises to phase
        for ex_idx, exercise_data in enumerate(phase_data.get('exercises', [])):
            exercise = SessionExercise(
                phase_id=phase.id,
                exercise_id=exercise_data.get('exercise_id', ''),
                exercise_title=exercise_data.get('exercise_title', ''),
                exercise_source=exercise_data.get('exercise_source', 'archive'),
                duration_minutes=exercise_data.get('duration_minutes', 0),
                order_index=ex_idx,
                custom_notes=None,
            )
            db.session.add(exercise)

    db.session.commit()
    return session


@sessions_bp.route('/generate', methods=['POST'])
@login_required
def generate_session():
    """
    Generate a training session using rule-based algorithm.

    Request JSON:
    {
        "level": "beginner" | "advanced",
        "focus_techniques": ["Aufschlag", "Rückhand"] (optional),
        "title": "Custom Title" (optional)
    }

    Response (201 Created):
    {
        "session_id": "UUID",
        "level": "beginner",
        "title": "Beginner Training",
        "duration_minutes": 60,
        "ai_generated": false,
        "phases": [...]
    }
    """
    try:
        # Parse request
        data = request.get_json() or {}
        level = data.get('level', '').strip()
        focus_techniques = data.get('focus_techniques', [])
        title = data.get('title')

        # Validation
        if not level:
            return jsonify({'error': 'Missing required field: level'}), 400

        if level.lower() not in ['beginner', 'advanced']:
            return jsonify({
                'error': f'Invalid level: {level}. Must be "beginner" or "advanced"'
            }), 422

        if not isinstance(focus_techniques, list):
            return jsonify({'error': 'focus_techniques must be a list'}), 400

        # Generate session
        exercise_loader = ExerciseLoader()
        generator = SessionGenerator(exercise_loader)
        session_data = generator.generate_session(level, focus_techniques)

        # Save to database
        trainer_id = g.user_id
        session_obj = _save_session_to_db(trainer_id, session_data, title)

        # Return full session data
        response_data = _serialize_session_full(session_obj)
        response_data['ai_generated'] = False

        logger.info(f'Generated rule-based session {session_obj.id} for trainer {trainer_id}')
        return jsonify(response_data), 201

    except ValueError as e:
        logger.warning(f'Validation error in /generate: {str(e)}')
        return jsonify({'error': str(e)}), 422
    except Exception as e:
        logger.error(f'Error in /generate: {str(e)}')
        return jsonify({'error': 'Internal server error'}), 500


@sessions_bp.route('/generate-ai', methods=['POST'])
@login_required
def generate_ai_session():
    """
    Generate a training session using AI (Claude, GPT-4, or Gemini).

    Falls back gracefully to rule-based generator if AI is unavailable.

    Request JSON:
    {
        "provider": "claude" | "gpt4" | "gemini",
        "level": "beginner" | "advanced",
        "focus_techniques": ["Topspinloop", "Sidepin"] (optional),
        "title": "Custom Title" (optional)
    }

    Response (201 Created):
    {
        "session_id": "UUID",
        "level": "advanced",
        "title": "Advanced Training",
        "duration_minutes": 60,
        "ai_generated": true,
        "provider": "claude",
        "phases": [...]
    }

    Note: Returns 201 even if AI generation fails and falls back to rule-based,
          with ai_generated=false in the response.
    """
    try:
        # Parse request
        data = request.get_json() or {}
        provider = data.get('provider', '').strip().lower()
        level = data.get('level', '').strip()
        focus_techniques = data.get('focus_techniques', [])
        title = data.get('title')

        # Validation
        if not provider:
            return jsonify({'error': 'Missing required field: provider'}), 400

        if not level:
            return jsonify({'error': 'Missing required field: level'}), 400

        if provider not in ['claude', 'gpt4', 'gemini']:
            return jsonify({
                'error': f'Invalid provider: {provider}. Must be "claude", "gpt4", or "gemini"'
            }), 400

        if level.lower() not in ['beginner', 'advanced']:
            return jsonify({
                'error': f'Invalid level: {level}. Must be "beginner" or "advanced"'
            }), 422

        if not isinstance(focus_techniques, list):
            return jsonify({'error': 'focus_techniques must be a list'}), 400

        # Generate session with AI
        trainer_id = g.user_id
        exercise_loader = ExerciseLoader()
        api_key_manager = APIKeyManager(db.session)
        session_generator = SessionGenerator(exercise_loader)
        ai_generator = AISessionGenerator(
            exercise_loader,
            api_key_manager,
            session_generator
        )

        session_data = ai_generator.generate_session(
            trainer_id,
            level,
            provider,
            focus_techniques
        )

        # Save to database
        session_obj = _save_session_to_db(trainer_id, session_data, title)

        # Return full session data with AI generation flag
        response_data = _serialize_session_full(session_obj)
        response_data['ai_generated'] = session_data.get('ai_generated', False)
        response_data['provider'] = provider

        log_msg = (
            f'Generated AI session {session_obj.id} (ai={response_data["ai_generated"]}) '
            f'for trainer {trainer_id}'
        )
        logger.info(log_msg)
        return jsonify(response_data), 201

    except ValueError as e:
        logger.warning(f'Validation error in /generate-ai: {str(e)}')
        return jsonify({'error': str(e)}), 422
    except Exception as e:
        logger.error(f'Error in /generate-ai: {str(e)}')
        return jsonify({'error': 'Internal server error'}), 500


@sessions_bp.route('', methods=['GET'])
@login_required
def list_sessions():
    """
    List training sessions for the authenticated trainer.

    Query Parameters:
    - limit: Max results per page (default: 10, max: 100)
    - offset: Number of results to skip (default: 0)

    Response (200 OK):
    {
        "sessions": [
            {
                "session_id": "UUID",
                "title": "Anfänger Training",
                "level": "beginner",
                "created_at": "2026-08-05T10:00:00",
                "ai_generated": true,
                "is_template": false
            }
        ],
        "total": 50,
        "limit": 10,
        "offset": 0
    }
    """
    try:
        trainer_id = g.user_id

        # Parse query parameters
        limit = request.args.get('limit', 10, type=int)
        offset = request.args.get('offset', 0, type=int)

        # Validation
        if limit < 1:
            limit = 10
        if limit > 100:
            limit = 100
        if offset < 0:
            offset = 0

        # Query sessions for this trainer, ordered by created_at DESC
        query = Session.query.filter_by(trainer_id=trainer_id).order_by(
            Session.created_at.desc()
        )

        # Get total count
        total = query.count()

        # Apply pagination
        sessions = query.limit(limit).offset(offset).all()

        # Serialize sessions
        sessions_data = [_serialize_session_summary(s) for s in sessions]

        logger.info(
            f'Listed {len(sessions_data)} sessions for trainer {trainer_id} '
            f'(total: {total}, limit: {limit}, offset: {offset})'
        )

        return jsonify({
            'sessions': sessions_data,
            'total': total,
            'limit': limit,
            'offset': offset
        }), 200

    except Exception as e:
        logger.error(f'Error in list_sessions: {str(e)}')
        return jsonify({'error': 'Internal server error'}), 500


@sessions_bp.route('/<session_id>', methods=['GET'])
@login_required
def get_session(session_id):
    """
    Retrieve a single training session by ID.

    Response (200 OK):
    {
        "session_id": "UUID",
        "level": "beginner",
        "title": "Beginner Training",
        "duration_minutes": 60,
        "ai_generated": false,
        "phases": [
            {
                "phase_id": "UUID",
                "phase_type": "warmup",
                "order_index": 0,
                "duration_minutes": 10,
                "exercises": [
                    {
                        "exercise_id": "tt-archive-01",
                        "exercise_title": "Ballkontrolle Grundschlag",
                        "exercise_source": "archive",
                        "duration_minutes": 5,
                        "order_index": 0,
                        "custom_notes": ""
                    }
                ]
            }
        ]
    }
    """
    try:
        trainer_id = g.user_id

        # Fetch session
        session = Session.query.filter_by(
            id=session_id,
            trainer_id=trainer_id
        ).first()

        if not session:
            return jsonify({'error': 'Session not found'}), 404

        # Return full session data
        response_data = _serialize_session_full(session)

        logger.info(f'Retrieved session {session_id} for trainer {trainer_id}')
        return jsonify(response_data), 200

    except Exception as e:
        logger.error(f'Error in get_session: {str(e)}')
        return jsonify({'error': 'Internal server error'}), 500


@sessions_bp.route('/<session_id>', methods=['PUT'])
@login_required
def update_session(session_id):
    """
    Update a training session.

    Request JSON:
    {
        "title": "Updated Title" (optional),
        "description": "Updated description" (optional),
        "notes": "Training notes" (optional)
    }

    Response (200 OK): Updated session data

    Errors:
    - 404 Not Found: Session doesn't exist
    - 403 Forbidden: Trainer doesn't own this session
    """
    try:
        trainer_id = g.user_id
        data = request.get_json() or {}

        # Fetch session
        session = Session.query.filter_by(
            id=session_id,
            trainer_id=trainer_id
        ).first()

        if not session:
            return jsonify({'error': 'Session not found'}), 404

        # Update fields
        if 'title' in data:
            session.title = data['title'].strip()

        if 'description' in data:
            session.description = data['description'].strip()

        # Note: We could update phases here if needed, but for now keep it simple

        db.session.commit()

        # Return updated session
        response_data = _serialize_session_full(session)

        logger.info(f'Updated session {session_id} for trainer {trainer_id}')
        return jsonify(response_data), 200

    except Exception as e:
        logger.error(f'Error in update_session: {str(e)}')
        db.session.rollback()
        return jsonify({'error': 'Internal server error'}), 500


@sessions_bp.route('/<session_id>', methods=['DELETE'])
@login_required
def delete_session(session_id):
    """
    Delete a training session.

    Response (204 No Content)

    Errors:
    - 404 Not Found: Session doesn't exist
    - 403 Forbidden: Trainer doesn't own this session
    """
    try:
        trainer_id = g.user_id

        # Fetch session
        session = Session.query.filter_by(
            id=session_id,
            trainer_id=trainer_id
        ).first()

        if not session:
            return jsonify({'error': 'Session not found'}), 404

        # Delete session (cascade will delete phases and exercises)
        db.session.delete(session)
        db.session.commit()

        logger.info(f'Deleted session {session_id} for trainer {trainer_id}')
        return '', 204

    except Exception as e:
        logger.error(f'Error in delete_session: {str(e)}')
        db.session.rollback()
        return jsonify({'error': 'Internal server error'}), 500
