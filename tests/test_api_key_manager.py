"""
Tests for API Key Manager Service.
Tests encryption/decryption, CRUD operations, and validation.
"""

import pytest
import os
from datetime import datetime, timezone
from unittest.mock import Mock, MagicMock, patch
from cryptography.fernet import Fernet
from app.services.api_key_manager import APIKeyManager
from app.models import TrainerAPIKey


class TestAPIKeyManagerEncryption:
    """Test encryption and decryption functionality."""

    @pytest.fixture
    def db_session(self):
        """Mock database session."""
        return MagicMock()

    @pytest.fixture
    def manager(self, db_session):
        """Create APIKeyManager with mocked session."""
        with patch.dict(os.environ, {'ENCRYPTION_KEY': Fernet.generate_key().decode()}):
            return APIKeyManager(db_session)

    def test_init_cipher_no_encryption_key_raises_error(self):
        """Test that missing ENCRYPTION_KEY raises ValueError on init."""
        # Remove ENCRYPTION_KEY from environment
        with patch.dict(os.environ, {}, clear=True):
            db_session = MagicMock()
            with pytest.raises(ValueError, match='ENCRYPTION_KEY environment variable is required'):
                APIKeyManager(db_session)

    def test_init_cipher_invalid_key_format_raises_error(self):
        """Test that invalid ENCRYPTION_KEY format raises ValueError."""
        with patch.dict(os.environ, {'ENCRYPTION_KEY': 'invalid-key-format'}):
            db_session = MagicMock()
            with pytest.raises(ValueError, match='Invalid ENCRYPTION_KEY format'):
                APIKeyManager(db_session)

    def test_encrypt_decrypt_roundtrip(self, manager):
        """Test that encrypt/decrypt is reversible."""
        original_key = 'sk-ant-test-key-12345'
        encrypted = manager.encrypt_key(original_key)
        decrypted = manager.decrypt_key(encrypted)

        assert encrypted != original_key
        assert decrypted == original_key
        assert isinstance(encrypted, str)

    def test_encrypt_empty_key_raises_error(self, manager):
        """Test that encrypting empty key raises ValueError."""
        with pytest.raises(ValueError, match='must be a non-empty string'):
            manager.encrypt_key('')

    def test_encrypt_none_key_raises_error(self, manager):
        """Test that encrypting None raises ValueError."""
        with pytest.raises(ValueError, match='must be a non-empty string'):
            manager.encrypt_key(None)

    def test_decrypt_empty_key_raises_error(self, manager):
        """Test that decrypting empty key raises ValueError."""
        with pytest.raises(ValueError, match='must be a non-empty string'):
            manager.decrypt_key('')

    def test_decrypt_invalid_token_raises_error(self, manager):
        """Test that decrypting invalid token raises ValueError."""
        with pytest.raises(ValueError, match='Failed to decrypt'):
            manager.decrypt_key('invalid-encrypted-key-not-valid-base64')


class TestAPIKeyManagerCRUD:
    """Test CRUD operations (save, get, delete, activate, deactivate)."""

    @pytest.fixture
    def db_session(self):
        """Mock database session."""
        session = MagicMock()
        return session

    @pytest.fixture
    def manager(self, db_session):
        """Create APIKeyManager with mocked session."""
        with patch.dict(os.environ, {'ENCRYPTION_KEY': Fernet.generate_key().decode()}):
            return APIKeyManager(db_session)

    def test_save_key_creates_new_record(self, manager, db_session):
        """Test saving a new API key."""
        trainer_id = 'trainer-123'
        provider = 'claude'
        api_key = 'sk-ant-valid-key-12345'

        # Mock db.query to handle both trainer existence check and key lookup
        # First call checks trainer exists (query(Session).filter...first() should return truthy)
        # Second call checks for existing key (should return None)
        mock_query = MagicMock()
        db_session.query.return_value = mock_query

        # Configure chained calls
        def query_side_effect(model):
            mock_q = MagicMock()
            if model.__name__ == 'Session':
                # Trainer exists check - return truthy
                mock_q.filter.return_value.first.return_value = MagicMock()
            else:
                # Key lookup - return None (no existing key)
                mock_q.filter.return_value.first.return_value = None
            return mock_q

        db_session.query.side_effect = query_side_effect

        result = manager.save_key(trainer_id, provider, api_key)

        # Verify add was called
        db_session.add.assert_called_once()
        db_session.commit.assert_called()

    def test_save_key_updates_existing_record(self, manager, db_session):
        """Test updating an existing API key."""
        trainer_id = 'trainer-123'
        provider = 'claude'
        api_key = 'sk-ant-new-key-67890'

        # Create mock existing key
        existing_key = MagicMock(spec=TrainerAPIKey)
        existing_key.api_key_encrypted = 'old-encrypted'

        # Mock db.query to handle both trainer existence check and key lookup
        def query_side_effect(model):
            mock_q = MagicMock()
            if model.__name__ == 'Session':
                # Trainer exists check - return truthy
                mock_q.filter.return_value.first.return_value = MagicMock()
            else:
                # Key lookup - return existing key
                mock_q.filter.return_value.first.return_value = existing_key
            return mock_q

        db_session.query.side_effect = query_side_effect

        result = manager.save_key(trainer_id, provider, api_key)

        # Verify update was performed
        assert existing_key.api_key_encrypted != 'old-encrypted'
        assert existing_key.is_active == True
        db_session.commit.assert_called()

    def test_save_key_invalid_trainer_id_raises_error(self, manager):
        """Test that invalid trainer_id raises ValueError."""
        with pytest.raises(ValueError, match='trainer_id'):
            manager.save_key('', 'claude', 'valid-key')

        with pytest.raises(ValueError, match='trainer_id'):
            manager.save_key(None, 'claude', 'valid-key')

    def test_save_key_invalid_provider_raises_error(self, manager):
        """Test that invalid provider raises ValueError."""
        with pytest.raises(ValueError, match='provider must be one of'):
            manager.save_key('trainer-123', 'invalid', 'valid-key')

    def test_save_key_empty_api_key_raises_error(self, manager):
        """Test that empty api_key raises ValueError."""
        with pytest.raises(ValueError, match='api_key'):
            manager.save_key('trainer-123', 'claude', '')

    def test_save_key_trainer_not_exists(self, manager, db_session):
        """Test that saving key for non-existent trainer raises ValueError."""
        trainer_id = 'non-existent-trainer'
        provider = 'claude'
        api_key = 'sk-ant-valid-key-12345'

        # Mock db.query to return None for trainer existence check (trainer doesn't exist)
        def query_side_effect(model):
            mock_q = MagicMock()
            # Session query returns None (trainer doesn't exist)
            mock_q.filter.return_value.first.return_value = None
            return mock_q

        db_session.query.side_effect = query_side_effect

        with pytest.raises(ValueError, match='Trainer .* does not exist'):
            manager.save_key(trainer_id, provider, api_key)

    def test_save_key_trainer_exists(self, manager, db_session):
        """Test that saving key for existing trainer succeeds."""
        trainer_id = 'existing-trainer'
        provider = 'claude'
        api_key = 'sk-ant-valid-key-12345'

        # Mock db.query to return truthy for trainer existence check
        def query_side_effect(model):
            mock_q = MagicMock()
            if model.__name__ == 'Session':
                # Trainer exists check - return truthy
                mock_q.filter.return_value.first.return_value = MagicMock()
            else:
                # Key lookup - return None (no existing key)
                mock_q.filter.return_value.first.return_value = None
            return mock_q

        db_session.query.side_effect = query_side_effect

        result = manager.save_key(trainer_id, provider, api_key)

        # Verify add was called
        db_session.add.assert_called_once()
        db_session.commit.assert_called()

    def test_get_key_returns_decrypted_key(self, manager, db_session):
        """Test retrieving and decrypting a saved key."""
        trainer_id = 'trainer-123'
        provider = 'claude'
        original_key = 'sk-ant-secret-key-12345'

        # Encrypt key for storage
        encrypted = manager.encrypt_key(original_key)

        # Create mock key record
        key_record = MagicMock(spec=TrainerAPIKey)
        key_record.api_key_encrypted = encrypted
        key_record.last_used = None

        # Mock db.query to return key record
        db_session.query.return_value.filter.return_value.first.return_value = key_record

        result = manager.get_key(trainer_id, provider)

        assert result == original_key
        # Verify last_used was updated
        assert key_record.last_used is not None
        db_session.commit.assert_called()

    def test_get_key_returns_none_if_not_found(self, manager, db_session):
        """Test that get_key returns None if key doesn't exist."""
        db_session.query.return_value.filter.return_value.first.return_value = None

        result = manager.get_key('trainer-123', 'claude')

        assert result is None

    def test_delete_key_removes_record(self, manager, db_session):
        """Test deleting an API key."""
        key_record = MagicMock(spec=TrainerAPIKey)
        db_session.query.return_value.filter.return_value.first.return_value = key_record

        result = manager.delete_key('trainer-123', 'claude')

        assert result == True
        db_session.delete.assert_called_once_with(key_record)
        db_session.commit.assert_called_once()

    def test_delete_key_returns_false_if_not_found(self, manager, db_session):
        """Test that delete_key returns False if key doesn't exist."""
        db_session.query.return_value.filter.return_value.first.return_value = None

        result = manager.delete_key('trainer-123', 'claude')

        assert result == False
        db_session.delete.assert_not_called()


class TestAPIKeyManagerActivation:
    """Test key activation/deactivation."""

    @pytest.fixture
    def db_session(self):
        """Mock database session."""
        return MagicMock()

    @pytest.fixture
    def manager(self, db_session):
        """Create APIKeyManager with mocked session."""
        with patch.dict(os.environ, {'ENCRYPTION_KEY': Fernet.generate_key().decode()}):
            return APIKeyManager(db_session)

    def test_activate_key_sets_is_active_true(self, manager, db_session):
        """Test activating a deactivated key."""
        key_record = MagicMock(spec=TrainerAPIKey)
        key_record.is_active = False

        db_session.query.return_value.filter.return_value.first.return_value = key_record

        result = manager.activate_key('trainer-123', 'claude')

        assert result == True
        assert key_record.is_active == True
        db_session.commit.assert_called_once()

    def test_deactivate_key_sets_is_active_false(self, manager, db_session):
        """Test deactivating an active key."""
        key_record = MagicMock(spec=TrainerAPIKey)
        key_record.is_active = True

        db_session.query.return_value.filter.return_value.first.return_value = key_record

        result = manager.deactivate_key('trainer-123', 'claude')

        assert result == True
        assert key_record.is_active == False
        db_session.commit.assert_called_once()

    def test_activate_key_returns_false_if_not_found(self, manager, db_session):
        """Test that activate_key returns False if key doesn't exist."""
        db_session.query.return_value.filter.return_value.first.return_value = None

        result = manager.activate_key('trainer-123', 'claude')

        assert result == False

    def test_deactivate_key_returns_false_if_not_found(self, manager, db_session):
        """Test that deactivate_key returns False if key doesn't exist."""
        db_session.query.return_value.filter.return_value.first.return_value = None

        result = manager.deactivate_key('trainer-123', 'claude')

        assert result == False


class TestAPIKeyManagerList:
    """Test listing keys."""

    @pytest.fixture
    def db_session(self):
        """Mock database session."""
        return MagicMock()

    @pytest.fixture
    def manager(self, db_session):
        """Create APIKeyManager with mocked session."""
        with patch.dict(os.environ, {'ENCRYPTION_KEY': Fernet.generate_key().decode()}):
            return APIKeyManager(db_session)

    def test_list_keys_returns_non_sensitive_data(self, manager, db_session):
        """Test that list_keys returns metadata without encrypted keys."""
        # Create mock key records
        key1 = MagicMock(spec=TrainerAPIKey)
        key1.to_dict.return_value = {
            'id': 'key-1',
            'provider': 'claude',
            'is_active': True,
            'last_used': None,
            'created_at': '2026-08-05T10:00:00',
            'api_key_encrypted': None  # Should be None in list response
        }

        key2 = MagicMock(spec=TrainerAPIKey)
        key2.to_dict.return_value = {
            'id': 'key-2',
            'provider': 'gpt4',
            'is_active': False,
            'last_used': '2026-08-05T11:00:00',
            'created_at': '2026-08-05T09:00:00',
            'api_key_encrypted': None
        }

        db_session.query.return_value.filter.return_value.all.return_value = [key1, key2]

        result = manager.list_keys('trainer-123')

        assert len(result) == 2
        assert result[0]['provider'] == 'claude'
        assert result[1]['provider'] == 'gpt4'
        # Verify that to_dict was called with include_key=False
        key1.to_dict.assert_called_once_with(include_key=False)
        key2.to_dict.assert_called_once_with(include_key=False)

    def test_list_keys_returns_empty_list_if_no_keys(self, manager, db_session):
        """Test that list_keys returns empty list if trainer has no keys."""
        db_session.query.return_value.filter.return_value.all.return_value = []

        result = manager.list_keys('trainer-123')

        assert result == []


class TestAPIKeyManagerValidation:
    """Test input validation."""

    @pytest.fixture
    def db_session(self):
        """Mock database session."""
        return MagicMock()

    @pytest.fixture
    def manager(self, db_session):
        """Create APIKeyManager with mocked session."""
        with patch.dict(os.environ, {'ENCRYPTION_KEY': Fernet.generate_key().decode()}):
            return APIKeyManager(db_session)

    def test_valid_providers(self, manager, db_session):
        """Test that valid providers are accepted."""
        # Mock db.query to handle both trainer existence check and key lookup
        def query_side_effect(model):
            mock_q = MagicMock()
            if model.__name__ == 'Session':
                # Trainer exists check - return truthy
                mock_q.filter.return_value.first.return_value = MagicMock()
            else:
                # Key lookup - return None (no existing key)
                mock_q.filter.return_value.first.return_value = None
            return mock_q

        db_session.query.side_effect = query_side_effect

        for provider in ['claude', 'gpt4', 'gemini']:
            manager.save_key('trainer-123', provider, 'valid-key')
            db_session.add.assert_called()
            db_session.reset_mock()

    def test_invalid_providers_rejected(self, manager):
        """Test that invalid providers are rejected."""
        invalid_providers = ['openai', 'anthropic', 'invalid', '', None]

        for provider in invalid_providers:
            with pytest.raises(ValueError, match='provider'):
                manager.save_key('trainer-123', provider, 'valid-key')
