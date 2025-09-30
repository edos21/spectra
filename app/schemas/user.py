"""
Pydantic schemas for User model validation.
"""

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserBase(BaseModel):
    """Base user schema with common fields."""

    username: str = Field(
        ...,
        min_length=3,
        max_length=50,
        pattern="^[a-zA-Z0-9_-]+$",
        description="Username (3-50 chars, alphanumeric, underscore, hyphen only)",
    )
    email: EmailStr = Field(..., description="Valid email address")


class UserCreate(UserBase):
    """Schema for creating a new user."""

    password: str = Field(..., min_length=8, max_length=100, description="Password (minimum 8 characters)")


class UserUpdate(BaseModel):
    """Schema for updating user information."""

    username: Optional[str] = Field(
        None, min_length=3, max_length=50, pattern="^[a-zA-Z0-9_-]+$", description="New username (optional)"
    )
    email: Optional[EmailStr] = Field(None, description="New email address (optional)")
    password: Optional[str] = Field(None, min_length=8, max_length=100, description="New password (optional)")


class UserResponse(UserBase):
    """Schema for user responses (excludes sensitive data)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID = Field(..., description="Unique user identifier")
    account_id: Optional[uuid.UUID] = Field(None, description="User's primary account ID")
    created_at: datetime = Field(..., description="User creation timestamp")
    updated_at: Optional[datetime] = Field(None, description="Last update timestamp")


class UserLogin(BaseModel):
    """Schema for user login."""

    username: str = Field(..., description="Username or email")
    password: str = Field(..., description="User password")
