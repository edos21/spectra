"""
Transaction model for buy/sell operations.
"""

import uuid
from decimal import Decimal
from enum import Enum

from sqlalchemy import Column, Date, DateTime
from sqlalchemy import Enum as SQLEnum
from sqlalchemy import ForeignKey, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.user import Base


class TransactionType(str, Enum):
    """Enum for transaction types."""

    BUY = "BUY"
    SELL = "SELL"


class Transaction(Base):
    """Transaction model representing buy/sell operations."""

    __tablename__ = "transactions"

    # Primary key
    id = Column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, comment="Unique identifier for the transaction"
    )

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
        comment="Reference to the asset being traded",
    )

    # Transaction details
    date = Column(Date, nullable=False, index=True, comment="Date of the transaction")

    type = Column(  # type: ignore[var-annotated]
        SQLEnum(TransactionType, name="transaction_type_enum"), nullable=False, comment="Type of transaction (BUY/SELL)"
    )

    quantity = Column(Numeric(18, 8), nullable=False, comment="Number of units traded")

    price_per_unit = Column(Numeric(18, 8), nullable=False, comment="Price per unit in the transaction currency")

    total_amount = Column(Numeric(18, 2), nullable=False, comment="Total amount of the transaction")

    currency = Column(String(3), nullable=False, comment="ISO 4217 currency code for the transaction")

    commission = Column(
        Numeric(18, 2), nullable=False, default=Decimal("0.00"), comment="Commission paid for the transaction"
    )

    # Optional fields
    notes = Column(Text, nullable=True, comment="Personal notes about the transaction")

    # Timestamps
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        comment="Timestamp when transaction was created",
    )

    updated_at = Column(
        DateTime(timezone=True),
        nullable=True,
        onupdate=func.now(),
        comment="Timestamp when transaction was last updated",
    )

    # Relationships
    account = relationship("Account", back_populates="transactions")
    asset = relationship("Asset", back_populates="transactions")

    def __repr__(self) -> str:
        """String representation of the transaction."""
        return (
            f"<Transaction(id={self.id}, account_id={self.account_id}, asset_id={self.asset_id}, "
            f"type={self.type}, quantity={self.quantity}, "
            f"price={self.price_per_unit})>"
        )

    def __str__(self) -> str:
        """Human-readable string representation."""
        return f"{self.type} {self.quantity} units @ " f"{self.price_per_unit} {self.currency} on {self.date}"

    @property
    def signed_quantity(self) -> Decimal:
        """Return quantity with sign based on transaction type."""
        if isinstance(self.quantity, Decimal):
            return self.quantity if self.type == TransactionType.BUY else -self.quantity
        return Decimal(str(self.quantity)) if self.type == TransactionType.BUY else -Decimal(str(self.quantity))
