"""
API Key Manager Service.
Securely manages encryption/decryption of API keys for Claude, GPT-4, and Gemini.
Uses Fernet symmetric encryption for secure key storage.
"""

import os
import logging
from datetime import datetime, timezone
from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy.orm import Session
from app.models import TrainerAPIKey

logger = logging.getLogger(__name__)


class APIKeyManager:
    """
    Manages encryption, decryption, and storage of API keys.
    Provides secure CRUD operations for trainer API keys.
    """

    # Valid AI providers
    VALID_PROVIDERS = ['claude', 'gpt4', 'gemini']

    def __init__(self, db_session: Session):
        """
        Initialize APIKeyManager with database session.

        Args:
            db_session: SQLAlchemy database session

        Raises:
            ValueError: If encryption key is not available
        """
        self.db = db_session
        self.cipher = self._init_cipher()

    def _init_cipher(self) -> Fernet:
        """
        Initialize Fernet cipher from environment variable.
        ENCRYPTION_KEY must be set before app startup to ensure consistent key across restarts.

        Returns:
            Fernet: Initialized cipher instance

        Raises:
            ValueError: If ENCRYPTION_KEY is not set or invalid format
        """
        try:
            # Load encryption key from environment (required for production)
            cipher_key = os.getenv('ENCRYPTION_KEY')

            if not cipher_key:
                logger.error('ENCRYPTION_KEY environment variable not set')
                raise ValueError(
                    'ENCRYPTION_KEY environment variable is required. '
                    'Set it before starting the app to enable key persistence. '
                    'Generate one with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"'
                )

            # Validate that the key is a valid Fernet key (base64 encoded, 44 bytes)
            try:
                cipher = Fernet(cipher_key.encode() if isinstance(cipher_key, str) else cipher_key)
                logger.info('Loaded encryption key from ENCRYPTION_KEY environment variable')
                return cipher
            except Exception as e:
                logger.error(f'Invalid encryption key format in ENCRYPTION_KEY: {str(e)}')
                raise ValueError('Invalid ENCRYPTION_KEY format. Must be a valid Fernet key.')

        except ValueError:
            raise
        except Exception as e:
            logger.error(f'Failed to initialize encryption cipher: {str(e)}')
            raise ValueError(f'Encryption initialization failed: {str(e)}')

    def encrypt_key(self, api_key: str) -> str:
        """
        Encrypt an API key using Fernet symmetric encryption.

        Args:
            api_key (str): Plain text API key to encrypt

        Returns:
            str: Encrypted key as UTF-8 string

        Raises:
            ValueError: If encryption fails
        """
        try:
            if not api_key or not isinstance(api_key, str):
                raise ValueError('API key must be a non-empty string')

            encrypted = self.cipher.encrypt(api_key.encode())
            return encrypted.decode('utf-8')

        except Exception as e:
            logger.error(f'Encryption failed: {str(e)}')
            raise ValueError(f'Failed to encrypt API key: {str(e)}')

    def decrypt_key(self, encrypted_key: str) -> str:
        """
        Decrypt an API key using Fernet symmetric decryption.

        Args:
            encrypted_key (str): Encrypted key to decrypt

        Returns:
            str: Decrypted API key

        Raises:
            ValueError: If decryption fails
        """
        try:
            if not encrypted_key or not isinstance(encrypted_key, str):
                raise ValueError('Encrypted key must be a non-empty string')

            decrypted = self.cipher.decrypt(encrypted_key.encode())
            return decrypted.decode('utf-8')

        except InvalidToken:
            logger.error('Invalid token - key may be corrupted or encrypted with different key')
            raise ValueError('Failed to decrypt key - corrupted or wrong encryption key')
        except Exception as e:
            logger.error(f'Decryption failed: {str(e)}')
            raise ValueError(f'Failed to decrypt API key: {str(e)}')

    def save_key(self, trainer_id: str, provider: str, api_key: str) -> TrainerAPIKey:
        """
        Encrypt and save API key to database.
        Only one active key per provider per trainer allowed.

        Args:
            trainer_id (str): Trainer's unique identifier
            provider (str): AI provider ('claude', 'gpt4', 'gemini')
            api_key (str): Plain text API key

        Returns:
            TrainerAPIKey: Saved key record

        Raises:
            ValueError: If validation fails or trainer doesn't exist
        """
        # Validate inputs
        if not trainer_id or not isinstance(trainer_id, str):
            raise ValueError('trainer_id must be a non-empty string')

        if not provider or provider not in self.VALID_PROVIDERS:
            raise ValueError(f'provider must be one of {self.VALID_PROVIDERS}')

        if not api_key or not isinstance(api_key, str):
            raise ValueError('api_key must be a non-empty string')

        # Validate trainer exists by checking if they have any sessions
        from app.models import Session
        trainer_exists = self.db.query(Session).filter(
            Session.trainer_id == trainer_id
        ).first() is not None

        if not trainer_exists:
            logger.warning(f'Trainer {trainer_id} does not exist in database')
            raise ValueError(f'Trainer {trainer_id} does not exist')

        try:
            # Encrypt the key
            encrypted = self.encrypt_key(api_key)

            # Check if key already exists for this trainer/provider
            existing = self.db.query(TrainerAPIKey).filter(
                TrainerAPIKey.trainer_id == trainer_id,
                TrainerAPIKey.provider == provider
            ).first()

            if existing:
                # Update existing key
                existing.api_key_encrypted = encrypted
                existing.is_active = True
                existing.updated_at = datetime.now(timezone.utc)
                logger.info(f'Updated API key for trainer {trainer_id} / {provider}')
            else:
                # Create new key
                key_record = TrainerAPIKey(
                    trainer_id=trainer_id,
                    provider=provider,
                    api_key_encrypted=encrypted,
                    is_active=True
                )
                self.db.add(key_record)
                logger.info(f'Created new API key for trainer {trainer_id} / {provider}')
                existing = key_record

            self.db.commit()
            return existing

        except Exception as e:
            self.db.rollback()
            logger.error(f'Failed to save API key: {str(e)}')
            raise ValueError(f'Failed to save API key: {str(e)}')

    def get_key(self, trainer_id: str, provider: str) -> str:
        """
        Retrieve and decrypt API key for trainer.
        Updates last_used timestamp.

        Args:
            trainer_id (str): Trainer's unique identifier
            provider (str): AI provider ('claude', 'gpt4', 'gemini')

        Returns:
            str: Decrypted API key, or None if not found

        Raises:
            ValueError: If retrieval fails
        """
        try:
            # Find active key
            key_record = self.db.query(TrainerAPIKey).filter(
                TrainerAPIKey.trainer_id == trainer_id,
                TrainerAPIKey.provider == provider,
                TrainerAPIKey.is_active == True
            ).first()

            if not key_record:
                logger.debug(f'No active key found for trainer {trainer_id} / {provider}')
                return None

            # Update last_used
            key_record.last_used = datetime.now(timezone.utc)
            self.db.commit()

            # Decrypt and return
            decrypted = self.decrypt_key(key_record.api_key_encrypted)
            logger.debug(f'Retrieved API key for trainer {trainer_id} / {provider}')
            return decrypted

        except Exception as e:
            logger.error(f'Failed to retrieve API key: {str(e)}')
            raise ValueError(f'Failed to retrieve API key: {str(e)}')

    def activate_key(self, trainer_id: str, provider: str) -> bool:
        """
        Activate a deactivated API key.

        Args:
            trainer_id (str): Trainer's unique identifier
            provider (str): AI provider

        Returns:
            bool: True if activated, False if not found

        Raises:
            ValueError: If operation fails
        """
        try:
            key_record = self.db.query(TrainerAPIKey).filter(
                TrainerAPIKey.trainer_id == trainer_id,
                TrainerAPIKey.provider == provider
            ).first()

            if not key_record:
                logger.warning(f'Key not found to activate: {trainer_id} / {provider}')
                return False

            if key_record.is_active:
                logger.info(f'Key already active: {trainer_id} / {provider}')
                return True

            key_record.is_active = True
            key_record.updated_at = datetime.now(timezone.utc)
            self.db.commit()
            logger.info(f'Activated API key: {trainer_id} / {provider}')
            return True

        except Exception as e:
            self.db.rollback()
            logger.error(f'Failed to activate API key: {str(e)}')
            raise ValueError(f'Failed to activate API key: {str(e)}')

    def deactivate_key(self, trainer_id: str, provider: str) -> bool:
        """
        Deactivate an active API key without deleting it.

        Args:
            trainer_id (str): Trainer's unique identifier
            provider (str): AI provider

        Returns:
            bool: True if deactivated, False if not found

        Raises:
            ValueError: If operation fails
        """
        try:
            key_record = self.db.query(TrainerAPIKey).filter(
                TrainerAPIKey.trainer_id == trainer_id,
                TrainerAPIKey.provider == provider
            ).first()

            if not key_record:
                logger.warning(f'Key not found to deactivate: {trainer_id} / {provider}')
                return False

            if not key_record.is_active:
                logger.info(f'Key already inactive: {trainer_id} / {provider}')
                return True

            key_record.is_active = False
            key_record.updated_at = datetime.now(timezone.utc)
            self.db.commit()
            logger.info(f'Deactivated API key: {trainer_id} / {provider}')
            return True

        except Exception as e:
            self.db.rollback()
            logger.error(f'Failed to deactivate API key: {str(e)}')
            raise ValueError(f'Failed to deactivate API key: {str(e)}')

    def delete_key(self, trainer_id: str, provider: str) -> bool:
        """
        Permanently delete an API key record.

        Args:
            trainer_id (str): Trainer's unique identifier
            provider (str): AI provider

        Returns:
            bool: True if deleted, False if not found

        Raises:
            ValueError: If operation fails
        """
        try:
            key_record = self.db.query(TrainerAPIKey).filter(
                TrainerAPIKey.trainer_id == trainer_id,
                TrainerAPIKey.provider == provider
            ).first()

            if not key_record:
                logger.warning(f'Key not found to delete: {trainer_id} / {provider}')
                return False

            self.db.delete(key_record)
            self.db.commit()
            logger.info(f'Deleted API key: {trainer_id} / {provider}')
            return True

        except Exception as e:
            self.db.rollback()
            logger.error(f'Failed to delete API key: {str(e)}')
            raise ValueError(f'Failed to delete API key: {str(e)}')

    def list_keys(self, trainer_id: str) -> list:
        """
        List all API keys for a trainer (without sensitive data).
        Only returns metadata, never returns encrypted or decrypted keys.

        Args:
            trainer_id (str): Trainer's unique identifier

        Returns:
            list: List of key metadata dictionaries with fields:
                - id: Key ID
                - provider: AI provider name
                - is_active: Whether key is active
                - last_used: Last use timestamp
                - created_at: Creation timestamp

        Raises:
            ValueError: If operation fails
        """
        try:
            key_records = self.db.query(TrainerAPIKey).filter(
                TrainerAPIKey.trainer_id == trainer_id
            ).all()

            keys_list = [key.to_dict(include_key=False) for key in key_records]
            logger.debug(f'Listed {len(keys_list)} keys for trainer {trainer_id}')
            return keys_list

        except Exception as e:
            logger.error(f'Failed to list API keys: {str(e)}')
            raise ValueError(f'Failed to list API keys: {str(e)}')
