"""
UserAccount model for many-to-many relationship between users and accounts.
"""

import uuid

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.user import Base


class UserAccount(Base):
    """Many-to-many relationship between users and accounts with role-based permissions."""

    __tablename__ = "user_accounts"

    # Primary key
    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Unique identifier for the user-account relationship",
    )

    # Foreign keys
    user_id = Column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, comment="Reference to the user"
    )
    account_id = Column(
        UUID(as_uuid=True),
        ForeignKey("accounts.id", ondelete="CASCADE"),
        nullable=False,
        comment="Reference to the account",
    )

    # Permissions and settings
    role = Column(String(20), default="viewer", comment="User role in this account: viewer, editor, admin")
    is_primary = Column(Boolean, default=False, comment="Is this the user's primary account?")

    # Timestamps
    created_at = Column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), comment="When relationship was created"
    )

    # Relationships
    user = relationship("User", back_populates="accounts")
    account = relationship("Account", back_populates="users")

    # Constraints
    __table_args__ = ({"comment": "Many-to-many relationship between users and accounts"},)

    def __repr__(self) -> str:
        """String representation of the user-account relationship."""
        return f"<UserAccount(user_id={self.user_id}, account_id={self.account_id}, role='{self.role}')>"

    def __str__(self) -> str:
        """Human-readable string representation."""
        return f"User {self.user_id} in Account {self.account_id} as {self.role}"
