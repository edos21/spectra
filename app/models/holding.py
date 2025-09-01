"""
Holding model for calculated positions per account and asset.
"""

import uuid

from sqlalchemy import Column, DateTime, ForeignKey, Numeric, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.user import Base


class Holding(Base):
    """Calculated position for an account-asset combination."""

    __tablename__ = "holdings"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, comment="Unique identifier for the holding")

    # Foreign keys
    account_id = Column(
        UUID(as_uuid=True),
        ForeignKey("accounts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Reference to the account",
    )
    asset_id = Column(
        UUID(as_uuid=True),
        ForeignKey("assets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Reference to the asset",
    )

    # Calculated position data
    total_quantity = Column(
        Numeric(18, 8), nullable=False, comment="Net position quantity (positive for long, negative for short)"
    )
    avg_price_usd = Column(Numeric(18, 8), nullable=False, comment="Average purchase price in USD")
    current_value_usd = Column(Numeric(18, 2), nullable=False, comment="Current market value in USD")
    realized_pnl = Column(Numeric(18, 2), default=0, comment="Realized profit/loss from closed positions")
    unrealized_pnl = Column(Numeric(18, 2), nullable=False, comment="Unrealized profit/loss from open positions")

    # Timestamps
    last_updated = Column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), comment="When holding was last calculated"
    )

    # Relationships
    account = relationship("Account", back_populates="holdings")
    asset = relationship("Asset", back_populates="holdings")

    # Constraints
    __table_args__ = ({"comment": "Calculated positions for account-asset combinations"},)

    def __repr__(self) -> str:
        """String representation of the holding."""
        return f"<Holding(account_id={self.account_id}, asset_id={self.asset_id}, quantity={self.total_quantity})>"

    def __str__(self) -> str:
        """Human-readable string representation."""
        return f"Holding: {self.total_quantity} units at ${self.avg_price_usd} avg"
