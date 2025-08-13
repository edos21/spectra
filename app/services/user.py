"""
User service for user management operations.
"""

import uuid
from typing import Optional

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate
from app.services.auth import AuthService


class UserService:
    """Service for user management operations."""

    def __init__(self, db: AsyncSession):
        """
        Initialize user service with database session.

        Args:
            db: Database session
        """
        self.db = db

    async def create_user(self, user_data: UserCreate) -> User:
        """
        Create a new user.

        Args:
            user_data: User creation data

        Returns:
            User: Created user instance

        Raises:
            ValueError: If username or email already exists
        """
        # Hash password
        hashed_password = AuthService.hash_password(user_data.password)

        # Create user instance
        user = User(
            username=user_data.username,
            email=user_data.email,
            password_hash=hashed_password,
        )

        try:
            self.db.add(user)
            await self.db.commit()
            await self.db.refresh(user)
            return user
        except IntegrityError as e:
            await self.db.rollback()
            if "username" in str(e):
                raise ValueError("Username already exists")
            elif "email" in str(e):
                raise ValueError("Email already exists")
            else:
                raise ValueError("User creation failed")

    async def get_user_by_id(self, user_id: uuid.UUID) -> Optional[User]:
        """
        Get user by ID.

        Args:
            user_id: User UUID

        Returns:
            Optional[User]: User instance if found, None otherwise
        """
        result = await self.db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def get_user_by_username(self, username: str) -> Optional[User]:
        """
        Get user by username.

        Args:
            username: Username to search for

        Returns:
            Optional[User]: User instance if found, None otherwise
        """
        result = await self.db.execute(select(User).where(User.username == username))
        return result.scalar_one_or_none()

    async def get_user_by_email(self, email: str) -> Optional[User]:
        """
        Get user by email.

        Args:
            email: Email to search for

        Returns:
            Optional[User]: User instance if found, None otherwise
        """
        result = await self.db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    async def authenticate_user(self, username: str, password: str) -> Optional[User]:
        """
        Authenticate user by username/email and password.

        Args:
            username: Username or email
            password: Plain text password

        Returns:
            Optional[User]: User instance if authentication successful, None otherwise
        """
        # Try to find user by username or email
        user = await self.get_user_by_username(username)
        if not user:
            user = await self.get_user_by_email(username)

        if user and AuthService.verify_password(password, user.password_hash):
            return user

        return None

    async def update_user(self, user_id: uuid.UUID, user_data: UserUpdate) -> Optional[User]:
        """
        Update user information.

        Args:
            user_id: User UUID
            user_data: Update data

        Returns:
            Optional[User]: Updated user instance if found, None otherwise

        Raises:
            ValueError: If username or email already exists
        """
        user = await self.get_user_by_id(user_id)
        if not user:
            return None

        # Update fields if provided
        if user_data.username is not None:
            user.username = user_data.username
        if user_data.email is not None:
            user.email = user_data.email
        if user_data.password is not None:
            user.password_hash = AuthService.hash_password(user_data.password)

        try:
            await self.db.commit()
            await self.db.refresh(user)
            return user
        except IntegrityError as e:
            await self.db.rollback()
            if "username" in str(e):
                raise ValueError("Username already exists")
            elif "email" in str(e):
                raise ValueError("Email already exists")
            else:
                raise ValueError("User update failed")

    async def delete_user(self, user_id: uuid.UUID) -> bool:
        """
        Delete user by ID.

        Args:
            user_id: User UUID

        Returns:
            bool: True if user was deleted, False if not found
        """
        user = await self.get_user_by_id(user_id)
        if not user:
            return False

        await self.db.delete(user)
        await self.db.commit()
        return True
