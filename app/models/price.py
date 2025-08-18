"""
Price model for storing historical price data.
"""

import uuid

from sqlalchemy import Column, Date, DateTime, ForeignKey, Numeric, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship

from app.models.user import Base


class Price(Base):
    """Price model for storing historical asset prices."""

    __tablename__ = "prices"

    # Primary key
    id = Column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, comment="Unique identifier for the price record"
    )

    # Foreign key to asset
    asset_id = Column(
        UUID(as_uuid=True),
        ForeignKey("assets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Reference to the asset",
    )

    # Price data
    date = Column(Date, nullable=False, index=True, comment="Date of the price")

    price_usd = Column(Numeric(18, 8), nullable=False, comment="Price in USD for standardization")

    source = Column(String(50), nullable=False, comment="Data source (e.g., 'yfinance', 'coingecko')")

    # Additional price data
    raw_data = Column(JSONB, nullable=True, comment="Raw response from the API for debugging")

    # Timestamps
    created_at = Column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), comment="Timestamp when price was recorded"
    )

    # Relationships
    asset = relationship("Asset", back_populates="prices")

    # Constraints
    __table_args__ = (
        UniqueConstraint("asset_id", "date", "source", name="uq_price_asset_date_source"),
        {"comment": "Historical price data for assets"},
    )

    def __repr__(self) -> str:
        """String representation of the price."""
        return f"<Price(id={self.id}, asset_id={self.asset_id}, " f"date={self.date}, price_usd={self.price_usd})>"

    def __str__(self) -> str:
        """Human-readable string representation."""
        return f"${self.price_usd} on {self.date} from {self.source}"
