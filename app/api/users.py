"""
User management API endpoints.
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.user import UserCreate, UserLogin, UserResponse, UserUpdate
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
async def get_current_user(db: AsyncSession = Depends(get_db)) -> UserResponse:
    """
    Get current authenticated user information.

    This is a simplified version for development - in production this would require JWT authentication.
    For now, it returns a mock user since we're using simple token authentication.

    Args:
        db: Database session

    Returns:
        UserResponse: Current user data
    """
    # Para desarrollo, retornamos el primer usuario que encontremos
    # En producción esto debería usar JWT y obtener el usuario del token
    UserService(db)

    # Buscar un usuario existente para demo
    from sqlalchemy import select

    from app.models.user import User

    result = await db.execute(select(User).limit(1))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No users found")

    return UserResponse.model_validate(user)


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


@router.post("/authenticate", response_model=UserResponse)
async def authenticate_user(login_data: UserLogin, db: AsyncSession = Depends(get_db)) -> UserResponse:
    """
    Authenticate user with username/email and password.

    Args:
        login_data: Login credentials
        db: Database session

    Returns:
        UserResponse: Authenticated user data

    Raises:
        HTTPException: If authentication fails
    """
    user_service = UserService(db)
    user = await user_service.authenticate_user(login_data.username, login_data.password)

    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    return UserResponse.model_validate(user)
