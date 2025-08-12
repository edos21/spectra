"""
Authentication service for password hashing and verification.
"""

from passlib.context import CryptContext

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class AuthService:
    """Service for authentication-related operations."""

    @staticmethod
    def hash_password(password: str) -> str:
        """
        Hash a password using bcrypt.

        Args:
            password: Plain text password to hash

        Returns:
            str: Hashed password
        """
        return str(pwd_context.hash(password))

    @staticmethod
    def verify_password(password: str, hashed_password: str) -> bool:
        """
        Verify a password against its hash.

        Args:
            password: Plain text password to verify
            hashed_password: Stored hash to check against

        Returns:
            bool: True if password matches, False otherwise
        """
        return bool(pwd_context.verify(password, hashed_password))
