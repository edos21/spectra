"""
FastAPI dependencies for JWT authentication.
"""

import logging
import uuid
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.user import User
from app.models.user_account import UserAccount
from app.schemas.auth import TokenData
from app.services.jwt_service import JWTService

logger = logging.getLogger(__name__)

# Security scheme for OpenAPI documentation
security = HTTPBearer(auto_error=False)


async def get_current_user_token(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)) -> TokenData:
    """
    Extract and validate JWT token from Authorization header.

    Args:
        credentials: HTTP Authorization credentials

    Returns:
        TokenData: Validated token data

    Raises:
        HTTPException: If token is missing or invalid
    """
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header missing",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token_data = JWTService.verify_token(credentials.credentials, "access")

    if not token_data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return token_data


async def get_current_user(
    token_data: TokenData = Depends(get_current_user_token), db: AsyncSession = Depends(get_db)
) -> User:
    """
    Get current authenticated user from database.

    Args:
        token_data: Validated token data
        db: Database session

    Returns:
        User: Current authenticated user

    Raises:
        HTTPException: If user not found
    """
    if not token_data.user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token: missing user ID",
        )

    try:
        result = await db.execute(select(User).where(User.id == token_data.user_id))
        user = result.scalar_one_or_none()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found",
            )

        return user

    except Exception as e:
        logger.error(f"Error getting current user: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving user information",
        )


async def get_current_user_account(
    token_data: TokenData = Depends(get_current_user_token), db: AsyncSession = Depends(get_db)
) -> uuid.UUID:
    """
    Get current user's primary account ID from JWT token.

    This replaces the mock implementation with real JWT-based authentication.

    Args:
        token_data: Validated token data
        db: Database session

    Returns:
        uuid.UUID: Primary account ID

    Raises:
        HTTPException: If account not found or user not authenticated
    """
    if not token_data.user_id or not token_data.account_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token: missing user or account information",
        )

    try:
        # Verify that the account belongs to the user and is primary
        result = await db.execute(
            select(UserAccount).where(
                UserAccount.user_id == token_data.user_id,
                UserAccount.account_id == token_data.account_id,
                UserAccount.is_primary.is_(True),
            )
        )
        user_account = result.scalar_one_or_none()

        if not user_account:
            # If account not found in DB, try to get user's primary account
            result = await db.execute(
                select(UserAccount).where(UserAccount.user_id == token_data.user_id, UserAccount.is_primary.is_(True))
            )
            user_account = result.scalar_one_or_none()

            if not user_account:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Primary account not found for user",
                )

        return uuid.UUID(str(user_account.account_id))

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting current user account: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving account information",
        )


async def get_current_user_account_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security), db: AsyncSession = Depends(get_db)
) -> Optional[uuid.UUID]:
    """
    Get current user's primary account ID, but don't require authentication.

    This is useful for endpoints that work for both authenticated and anonymous users.

    Args:
        credentials: HTTP Authorization credentials (optional)
        db: Database session

    Returns:
        Optional[uuid.UUID]: Primary account ID if authenticated, None otherwise
    """
    if not credentials:
        return None

    try:
        token_data = JWTService.verify_token(credentials.credentials, "access")
        if not token_data or not token_data.user_id or not token_data.account_id:
            return None

        # Verify that the account belongs to the user and is primary
        result = await db.execute(
            select(UserAccount).where(
                UserAccount.user_id == token_data.user_id,
                UserAccount.account_id == token_data.account_id,
                UserAccount.is_primary.is_(True),
            )
        )
        user_account = result.scalar_one_or_none()

        if user_account:
            return uuid.UUID(str(user_account.account_id))

        return None

    except Exception as e:
        logger.warning(f"Error getting optional user account: {e}")
        return None


# Dependency for refresh token validation
async def get_refresh_token_data(credentials: HTTPAuthorizationCredentials = Depends(security)) -> TokenData:
    """
    Extract and validate JWT refresh token from Authorization header.

    Args:
        credentials: HTTP Authorization credentials

    Returns:
        TokenData: Validated refresh token data

    Raises:
        HTTPException: If refresh token is missing or invalid
    """
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header missing",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token_data = JWTService.verify_token(credentials.credentials, "refresh")

    if not token_data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return token_data
