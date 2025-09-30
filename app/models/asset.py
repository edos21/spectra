"""
Asset model for investment instruments.
"""

import uuid
from enum import Enum

from sqlalchemy import Boolean, Column, DateTime
from sqlalchemy import Enum as SQLEnum
from sqlalchemy import ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship

from app.models.user import Base


class AssetType(str, Enum):
    """Enum for asset types."""

    ETF = "ETF"
    STOCK = "STOCK"
    CRYPTO = "CRYPTO"
    BOND = "BOND"
    CASH = "CASH"
    OTHER = "OTHER"


class AssetClassification(str, Enum):
    """Enum for asset classifications."""

    RENTA_FIJA = "renta_fija"
    RENTA_VARIABLE = "renta_variable"
    CRYPTO = "crypto"
    ALTERNATIVE = "alternative"
    CASH = "cash"


class AssetSource(str, Enum):
    """Enum for asset data sources."""

    COINGECKO = "coingecko"
    YFINANCE = "yfinance"
    MANUAL = "manual"


class Asset(Base):
    """Asset model representing financial instruments."""

    __tablename__ = "assets"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, comment="Unique identifier for the asset")

    # Asset identification
    ticker = Column(String(20), nullable=False, index=True, comment="Asset ticker/symbol (e.g., AAPL, BTC-USD)")

    name = Column(String(255), nullable=False, comment="Full name of the asset")

    # Asset categorization
    asset_type = Column(  # type: ignore[var-annotated]
        SQLEnum(AssetType, name="asset_type_enum"), nullable=False, comment="Type of asset (ETF, STOCK, CRYPTO, etc.)"
    )

    classification = Column(  # type: ignore[var-annotated]
        SQLEnum(AssetClassification, name="asset_classification_enum"),
        nullable=False,
        comment="Investment classification for allocation",
    )

    # Currency and metadata
    currency = Column(String(3), nullable=False, default="USD", comment="ISO 4217 currency code")

    notes = Column(Text, nullable=True, comment="Personal notes about the asset")

    extra_data = Column(JSONB, nullable=True, comment="Additional asset-specific data")

    # Campos para sincronización con APIs externas
    source = Column(  # type: ignore[var-annotated]
        SQLEnum(AssetSource, name="asset_source_enum"),
        nullable=False,
        default=AssetSource.MANUAL,
        comment="Data source (coingecko, yfinance, manual)",
    )
    external_id = Column(String(100), nullable=True, comment="ID in external API")
    sync_frequency_hours = Column(Integer, default=24, comment="Hours between price updates")
    last_price_sync = Column(DateTime, nullable=True, comment="Last successful price sync")

    # Relación con Account para assets manuales
    account_id = Column(
        UUID(as_uuid=True),
        ForeignKey("accounts.id", ondelete="CASCADE"),
        nullable=True,
        comment="Account that owns this manual asset (null for public external assets)",
    )

    # Campos para assets populares
    is_popular = Column(Boolean, default=False, comment="Is this a commonly traded asset?")
    popularity_rank = Column(Integer, nullable=True, comment="Rank in popularity lists")

    # Timestamps
    created_at = Column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), comment="Timestamp when asset was created"
    )

    updated_at = Column(
        DateTime(timezone=True), nullable=True, onupdate=func.now(), comment="Timestamp when asset was last updated"
    )

    # Relationships
    transactions = relationship("Transaction", back_populates="asset", cascade="all, delete-orphan")
    prices = relationship("Price", back_populates="asset", cascade="all, delete-orphan")
    holdings = relationship("Holding", back_populates="asset", cascade="all, delete-orphan")
    account = relationship("Account", back_populates="assets")

    def __repr__(self) -> str:
        """String representation of the asset."""
        return f"<Asset(id={self.id}, ticker='{self.ticker}', name='{self.name}')>"

    def __str__(self) -> str:
        """Human-readable string representation."""
        return f"{self.ticker} - {self.name}"
