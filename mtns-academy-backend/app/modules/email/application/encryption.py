"""Fernet encryption helpers for stored email provider credentials."""

from cryptography.fernet import Fernet, InvalidToken

from app.core.settings import settings


class EmailCredentialEncryptionError(Exception):
    """Raised when email credentials cannot be safely encrypted or decrypted."""


def _fernet() -> Fernet:
    key = settings.EMAIL_ENCRYPTION_KEY.strip()
    if not key:
        raise EmailCredentialEncryptionError(
            "Email credential encryption is not configured."
        )

    try:
        return Fernet(key.encode("utf-8"))
    except (ValueError, TypeError) as exc:
        raise EmailCredentialEncryptionError(
            "Email credential encryption key is invalid."
        ) from exc


def encrypt_email_password(password: str) -> str:
    if not password:
        raise EmailCredentialEncryptionError(
            "Email provider password cannot be empty."
        )

    try:
        return _fernet().encrypt(password.encode("utf-8")).decode("ascii")
    except EmailCredentialEncryptionError:
        raise
    except Exception as exc:
        raise EmailCredentialEncryptionError(
            "Unable to encrypt email provider credentials."
        ) from exc


def decrypt_email_password(encrypted_password: str) -> str:
    try:
        return _fernet().decrypt(encrypted_password.encode("ascii")).decode("utf-8")
    except EmailCredentialEncryptionError:
        raise
    except (InvalidToken, ValueError, UnicodeDecodeError, TypeError) as exc:
        raise EmailCredentialEncryptionError(
            "Unable to decrypt email provider credentials."
        ) from exc
