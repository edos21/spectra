"""
Authentication API endpoints for JWT-based authentication.
"""

import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.models.user_account import UserAccount
from app.schemas.auth import LoginRequest, LoginResponse, RefreshTokenRequest, Token
from app.services.jwt_service import JWTService
from app.services.user import UserService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/login", response_model=LoginResponse, status_code=status.HTTP_200_OK)
async def login(login_data: LoginRequest, db: AsyncSession = Depends(get_db)) -> LoginResponse:
    """
    Authenticate user and return JWT tokens.

    Args:
        login_data: Login credentials (username/email and password)
        db: Database session

    Returns:
        LoginResponse: User data and JWT tokens

    Raises:
        HTTPException: If authentication fails
    """
    try:
        # Use existing UserService for authentication
        user_service = UserService(db)
        user = await user_service.authenticate_user(login_data.username, login_data.password)

        if not user:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

        # Get user's primary account
        result = await db.execute(
            select(UserAccount).where(UserAccount.user_id == user.id, UserAccount.is_primary.is_(True))
        )
        user_account = result.scalar_one_or_none()

        if not user_account:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="No primary account found for user"
            )

        # Create JWT tokens
        token = JWTService.create_token_pair(user.id, user.username, uuid.UUID(str(user_account.account_id)))

        logger.info(f"User {user.username} logged in successfully")

        return LoginResponse(
            user_id=user.id,
            username=user.username,
            email=user.email,
            account_id=uuid.UUID(str(user_account.account_id)),
            token=token,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error during login: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error during authentication"
        )


@router.post("/refresh", response_model=Token, status_code=status.HTTP_200_OK)
async def refresh_token(refresh_request: RefreshTokenRequest, db: AsyncSession = Depends(get_db)) -> Token:
    """
    Refresh access token using refresh token.

    Args:
        refresh_request: Refresh token request
        db: Database session

    Returns:
        Token: New token pair

    Raises:
        HTTPException: If refresh token is invalid
    """
    try:
        new_token = JWTService.refresh_access_token(refresh_request.refresh_token)

        if not new_token:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired refresh token")

        return new_token

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error refreshing token: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error during token refresh"
        )


@router.post("/logout", status_code=status.HTTP_200_OK)
async def logout(current_user: User = Depends(get_current_user)) -> dict:
    """
    Logout user (client-side token invalidation).

    Note: Since JWT tokens are stateless, actual invalidation happens client-side.
    In a production system, you might want to implement a token blacklist.

    Args:
        current_user: Current authenticated user

    Returns:
        dict: Logout confirmation message
    """
    logger.info(f"User {current_user.username} logged out")

    return {"message": "Successfully logged out", "user_id": str(current_user.id)}


# Note: User information endpoint is available at /api/v1/users/me
# This endpoint is kept for backward compatibility but redirects to users endpoint


@router.get("/verify", status_code=status.HTTP_200_OK)
async def verify_token(current_user: User = Depends(get_current_user)) -> dict:
    """
    Verify if the current token is valid.

    Args:
        current_user: Current authenticated user

    Returns:
        dict: Token verification status
    """
    return {"valid": True, "user_id": str(current_user.id), "username": current_user.username}
