"""
Authentication schemas for JWT tokens and authentication data.
"""

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class Token(BaseModel):
    """JWT token response schema."""

    access_token: str = Field(..., description="JWT access token")
    refresh_token: str = Field(..., description="JWT refresh token")
    token_type: str = Field(default="bearer", description="Token type")
    expires_in: int = Field(..., description="Token expiration time in seconds")


class TokenData(BaseModel):
    """JWT token payload data."""

    user_id: Optional[uuid.UUID] = Field(None, description="User ID from token")
    username: Optional[str] = Field(None, description="Username from token")
    account_id: Optional[uuid.UUID] = Field(None, description="Primary account ID from token")
    exp: Optional[datetime] = Field(None, description="Token expiration time")
    iat: Optional[datetime] = Field(None, description="Token issued at time")
    token_type: str = Field(default="access", description="Token type (access or refresh)")


class RefreshTokenRequest(BaseModel):
    """Refresh token request schema."""

    refresh_token: str = Field(..., description="Refresh token to exchange for new access token")


class LoginRequest(BaseModel):
    """Login request schema."""

    username: str = Field(..., min_length=3, max_length=50, description="Username or email")
    password: str = Field(..., min_length=6, description="User password")


class LoginResponse(BaseModel):
    """Login response schema."""

    user_id: uuid.UUID = Field(..., description="User ID")
    username: str = Field(..., description="Username")
    email: str = Field(..., description="User email")
    account_id: uuid.UUID = Field(..., description="Primary account ID")
    token: Token = Field(..., description="JWT tokens")
