"""
Price model for storing historical price data.
"""

import uuid

from sqlalchemy import Column, DateTime, ForeignKey, Index, Numeric, String, func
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

    # Foreign key to asset (MÚLTIPLES precios por asset)
    asset_id = Column(
        UUID(as_uuid=True),
        ForeignKey("assets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Reference to the asset",
    )

    # Datos del precio
    price_usd = Column(Numeric(18, 8), nullable=False, comment="Price in USD")

    # Nuevos campos para optimización
    volume_24h = Column(Numeric(18, 2), nullable=True, comment="24h trading volume")
    market_cap = Column(Numeric(18, 2), nullable=True, comment="Market capitalization")
    price_change_24h = Column(Numeric(8, 4), nullable=True, comment="24h price change %")

    # Metadata
    source = Column(String(50), nullable=False, comment="Data source (e.g., 'yfinance', 'coingecko')")
    timestamp = Column(DateTime, nullable=False, comment="When this price was recorded")

    # Additional price data
    raw_data = Column(JSONB, nullable=True, comment="Raw response from the API for debugging")

    # Timestamps
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        comment="Timestamp when price record was created",
    )

    # Relationships
    asset = relationship("Asset", back_populates="prices")

    # Constraints
    __table_args__ = (
        Index("idx_price_asset_timestamp", "asset_id", "timestamp"),  # Para queries históricas
        Index("idx_price_timestamp", "timestamp"),  # Para análisis temporal
        Index("idx_price_source", "source"),  # Para filtros por fuente
        {"comment": "Historical price data for assets (multiple prices per asset)"},
    )

    def __repr__(self) -> str:
        """String representation of the price."""
        return (
            f"<Price(id={self.id}, asset_id={self.asset_id}, "
            f"timestamp={self.timestamp}, price_usd={self.price_usd})>"
        )

    def __str__(self) -> str:
        """Human-readable string representation."""
        return f"${self.price_usd} on {self.timestamp} from {self.source}"
