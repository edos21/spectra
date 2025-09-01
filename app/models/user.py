"""
User model for authentication and user management.
"""

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Base class for all database models."""

    pass


class User(Base):
    """User model for authentication and portfolio ownership."""

    __tablename__ = "users"

    # Primary key
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, comment="Unique identifier for the user"
    )

    # Authentication fields
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, comment="Unique username for login")

    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, comment="User's email address")

    password_hash: Mapped[str] = mapped_column(
        String(255), nullable=False, comment="Hashed password for authentication"
    )

    # Metadata
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), comment="Timestamp when user was created"
    )

    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, onupdate=func.now(), comment="Timestamp when user was last updated"
    )

    # Relationships
    accounts = relationship("UserAccount", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        """String representation of the user."""
        return f"<User(id={self.id}, username='{self.username}', email='{self.email}')>"

    def __str__(self) -> str:
        """Human-readable string representation."""
        return f"{self.username} ({self.email})"
