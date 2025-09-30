"""
Account model for grouping users and managing account-specific settings.
"""

import uuid

from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.user import Base


class Account(Base):
    """Account model for grouping users and managing settings."""

    __tablename__ = "accounts"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, comment="Unique identifier for the account")

    # Basic information
    name = Column(String(100), nullable=False, comment="Account name")
    description = Column(Text, nullable=True, comment="Account description")

    # Configuration
    base_currency = Column(String(3), default="USD", comment="Base currency for calculations")
    timezone = Column(String(50), default="UTC", comment="Account timezone")

    # Sync preferences
    default_sync_frequency_hours = Column(Integer, default=24, comment="Default hours between price updates")
    enable_notifications = Column(Boolean, default=True, comment="Enable notifications for this account")

    # Timestamps
    created_at = Column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), comment="When account was created"
    )
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
        comment="When account was last updated",
    )

    # Relationships
    users = relationship("UserAccount", back_populates="account", cascade="all, delete-orphan")
    transactions = relationship("Transaction", back_populates="account", cascade="all, delete-orphan")
    holdings = relationship("Holding", back_populates="account", cascade="all, delete-orphan")
    assets = relationship("Asset", back_populates="account", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        """String representation of the account."""
        return f"<Account(id={self.id}, name='{self.name}')>"

    def __str__(self) -> str:
        """Human-readable string representation."""
        return f"Account: {self.name}"
