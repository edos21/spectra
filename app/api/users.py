"""
User management API endpoints.
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.models.user_account import UserAccount
from app.schemas.user import UserCreate, UserResponse, UserUpdate
from app.services.user import UserService

router = APIRouter(prefix="/users", tags=["users"])


@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(user_data: UserCreate, db: AsyncSession = Depends(get_db)) -> UserResponse:
    """
    Create a new user.

    Args:
        user_data: User creation data
        db: Database session

    Returns:
        UserResponse: Created user data

    Raises:
        HTTPException: If username or email already exists
    """
    user_service = UserService(db)

    try:
        user = await user_service.create_user(user_data)
        return UserResponse.model_validate(user)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> UserResponse:
    """
    Get current authenticated user information.

    Args:
        current_user: Current authenticated user from JWT token
        db: Database session

    Returns:
        UserResponse: Current user data with account_id
    """

    result = await db.execute(
        select(UserAccount).where(UserAccount.user_id == current_user.id, UserAccount.is_primary.is_(True))
    )
    user_account = result.scalar_one_or_none()

    # Create user response with account_id
    user_data = {
        "id": current_user.id,
        "username": current_user.username,
        "email": current_user.email,
        "account_id": user_account.account_id if user_account else None,
        "created_at": current_user.created_at,
        "updated_at": current_user.updated_at,
    }

    return UserResponse.model_validate(user_data)


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(user_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> UserResponse:
    """
    Get user by ID.

    Args:
        user_id: User UUID
        db: Database session

    Returns:
        UserResponse: User data

    Raises:
        HTTPException: If user not found
    """
    user_service = UserService(db)
    user = await user_service.get_user_by_id(user_id)

    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    return UserResponse.model_validate(user)


@router.get("/username/{username}", response_model=UserResponse)
async def get_user_by_username(username: str, db: AsyncSession = Depends(get_db)) -> UserResponse:
    """
    Get user by username.

    Args:
        username: Username to search for
        db: Database session

    Returns:
        UserResponse: User data

    Raises:
        HTTPException: If user not found
    """
    user_service = UserService(db)
    user = await user_service.get_user_by_username(username)

    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    return UserResponse.model_validate(user)


@router.put("/{user_id}", response_model=UserResponse)
async def update_user(user_id: uuid.UUID, user_data: UserUpdate, db: AsyncSession = Depends(get_db)) -> UserResponse:
    """
    Update user information.

    Args:
        user_id: User UUID
        user_data: Update data
        db: Database session

    Returns:
        UserResponse: Updated user data

    Raises:
        HTTPException: If user not found or validation error
    """
    user_service = UserService(db)

    try:
        user = await user_service.update_user(user_id, user_data)
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

        return UserResponse.model_validate(user)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(user_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> None:
    """
    Delete user by ID.

    Args:
        user_id: User UUID
        db: Database session

    Raises:
        HTTPException: If user not found
    """
    user_service = UserService(db)
    deleted = await user_service.delete_user(user_id)

    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")


# Note: Authentication endpoint moved to /api/v1/auth/login
# This endpoint is deprecated in favor of the JWT-based authentication system
