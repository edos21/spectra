"""
JWT service for token creation, validation, and management.
"""

import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from jwt.exceptions import DecodeError, ExpiredSignatureError, InvalidTokenError

from app.core.config import get_settings
from app.schemas.auth import Token, TokenData

logger = logging.getLogger(__name__)
settings = get_settings()


class JWTService:
    """Service for JWT token operations."""

    @staticmethod
    def create_access_token(
        user_id: uuid.UUID, username: str, account_id: uuid.UUID, expires_delta: Optional[timedelta] = None
    ) -> str:
        """
        Create a JWT access token.

        Args:
            user_id: User UUID
            username: Username
            account_id: Primary account UUID
            expires_delta: Custom expiration time

        Returns:
            str: Encoded JWT access token
        """
        if expires_delta:
            expire = datetime.now(timezone.utc) + expires_delta
        else:
            expire = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)

        to_encode = {
            "user_id": str(user_id),
            "username": username,
            "account_id": str(account_id),
            "exp": expire,
            "iat": datetime.now(timezone.utc),
            "token_type": "access",
        }

        try:
            encoded_jwt = jwt.encode(to_encode, settings.secret_key, algorithm=settings.jwt_algorithm)
            return str(encoded_jwt)
        except Exception as e:
            logger.error(f"Error creating access token: {e}")
            raise ValueError("Failed to create access token")

    @staticmethod
    def create_refresh_token(
        user_id: uuid.UUID, username: str, account_id: uuid.UUID, expires_delta: Optional[timedelta] = None
    ) -> str:
        """
        Create a JWT refresh token.

        Args:
            user_id: User UUID
            username: Username
            account_id: Primary account UUID
            expires_delta: Custom expiration time

        Returns:
            str: Encoded JWT refresh token
        """
        if expires_delta:
            expire = datetime.now(timezone.utc) + expires_delta
        else:
            expire = datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days)

        to_encode = {
            "user_id": str(user_id),
            "username": username,
            "account_id": str(account_id),
            "exp": expire,
            "iat": datetime.now(timezone.utc),
            "token_type": "refresh",
        }

        try:
            encoded_jwt = jwt.encode(to_encode, settings.secret_key, algorithm=settings.jwt_algorithm)
            return str(encoded_jwt)
        except Exception as e:
            logger.error(f"Error creating refresh token: {e}")
            raise ValueError("Failed to create refresh token")

    @staticmethod
    def create_token_pair(user_id: uuid.UUID, username: str, account_id: uuid.UUID) -> Token:
        """
        Create both access and refresh tokens.

        Args:
            user_id: User UUID
            username: Username
            account_id: Primary account UUID

        Returns:
            Token: Token pair with access and refresh tokens
        """
        access_token = JWTService.create_access_token(user_id, username, account_id)
        refresh_token = JWTService.create_refresh_token(user_id, username, account_id)

        return Token(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.access_token_expire_minutes * 60,
        )

    @staticmethod
    def verify_token(token: str, token_type: str = "access") -> Optional[TokenData]:
        """
        Verify and decode a JWT token.

        Args:
            token: JWT token string
            token_type: Expected token type ("access" or "refresh")

        Returns:
            TokenData: Decoded token data or None if invalid
        """
        try:
            payload = jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])

            # Verify token type
            if payload.get("token_type") != token_type:
                logger.warning(f"Invalid token type: expected {token_type}, got {payload.get('token_type')}")
                return None

            # Check if token is expired
            exp = payload.get("exp")
            if exp and datetime.now(timezone.utc) > datetime.fromtimestamp(exp, tz=timezone.utc):
                logger.warning("Token has expired")
                return None

            return TokenData(
                user_id=uuid.UUID(payload.get("user_id")) if payload.get("user_id") else None,
                username=payload.get("username"),
                account_id=uuid.UUID(payload.get("account_id")) if payload.get("account_id") else None,
                exp=datetime.fromtimestamp(exp, tz=timezone.utc) if exp else None,
                iat=(
                    datetime.fromtimestamp(float(payload.get("iat", 0)), tz=timezone.utc)
                    if payload.get("iat")
                    else None
                ),
                token_type=payload.get("token_type", "access"),
            )

        except ExpiredSignatureError:
            logger.warning("Token has expired")
            return None
        except DecodeError:
            logger.warning("Token could not be decoded")
            return None
        except InvalidTokenError:
            logger.warning("Invalid token")
            return None
        except Exception as e:
            logger.error(f"Error verifying token: {e}")
            return None

    @staticmethod
    def refresh_access_token(refresh_token: str) -> Optional[Token]:
        """
        Create a new access token from a refresh token.

        Args:
            refresh_token: Valid refresh token

        Returns:
            Token: New token pair or None if refresh token is invalid
        """
        token_data = JWTService.verify_token(refresh_token, "refresh")

        if not token_data or not token_data.user_id or not token_data.username or not token_data.account_id:
            return None

        return JWTService.create_token_pair(token_data.user_id, token_data.username, token_data.account_id)

    @staticmethod
    def extract_token_from_header(authorization: str) -> Optional[str]:
        """
        Extract JWT token from Authorization header.

        Args:
            authorization: Authorization header value

        Returns:
            str: JWT token or None if not found
        """
        if not authorization:
            return None

        try:
            scheme, token = authorization.split()
            if scheme.lower() != "bearer":
                return None
            return token
        except ValueError:
            return None
