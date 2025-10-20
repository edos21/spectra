"""
Pydantic schemas for Transaction model validation.
"""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.transaction import TransactionType
from app.schemas.asset import AssetResponse


class TransactionBase(BaseModel):
    """Base transaction schema with common fields."""

    asset_id: uuid.UUID = Field(..., description="Reference to the asset being traded")
    transaction_date: date = Field(..., alias="date", description="Date of the transaction")
    transaction_type: TransactionType = Field(..., alias="type", description="Type of transaction (BUY/SELL)")
    quantity: Decimal = Field(..., gt=0, decimal_places=8, description="Number of units traded (must be positive)")
    price_per_unit: Decimal = Field(
        ..., gt=0, decimal_places=8, description="Price per unit in the transaction currency (must be positive)"
    )
    total_amount: Decimal = Field(
        ..., gt=0, decimal_places=2, description="Total amount of the transaction (must be positive)"
    )
    currency: str = Field(..., min_length=3, max_length=3, description="ISO 4217 currency code for the transaction")
    commission: Decimal = Field(
        default=Decimal("0.00"), ge=0, decimal_places=2, description="Commission paid for the transaction"
    )
    notes: Optional[str] = Field(None, description="Personal notes about the transaction")

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, v: str) -> str:
        """Validate currency code format."""
        return v.upper()


class TransactionCreate(TransactionBase):
    """Schema for creating a new transaction."""

    @model_validator(mode="after")
    def validate_total_amount(self) -> "TransactionCreate":
        """Validate that total amount makes sense with quantity and price."""
        quantity = self.quantity
        price_per_unit = self.price_per_unit
        total_amount = self.total_amount
        commission = self.commission

        # Calculate expected total
        expected_total = quantity * price_per_unit + commission

        # Allow some tolerance for rounding differences (1 cent)
        tolerance = Decimal("0.01")
        if abs(total_amount - expected_total) > tolerance:
            raise ValueError(
                f"Total amount {total_amount} should be approximately "
                f"{expected_total} (quantity {quantity} × price {price_per_unit} + commission {commission})"
            )

        return self


class TransactionUpdate(BaseModel):
    """Schema for updating transaction information."""

    transaction_date: Optional[date] = Field(None, alias="date", description="New transaction date (optional)")
    transaction_type: Optional[TransactionType] = Field(
        None, alias="type", description="New transaction type (optional)"
    )
    quantity: Optional[Decimal] = Field(
        None, gt=0, decimal_places=8, description="New quantity (optional, must be positive)"
    )
    price_per_unit: Optional[Decimal] = Field(
        None, gt=0, decimal_places=8, description="New price per unit (optional, must be positive)"
    )
    total_amount: Optional[Decimal] = Field(
        None, gt=0, decimal_places=2, description="New total amount (optional, must be positive)"
    )
    currency: Optional[str] = Field(None, min_length=3, max_length=3, description="New currency (optional)")
    commission: Optional[Decimal] = Field(None, ge=0, decimal_places=2, description="New commission (optional)")
    notes: Optional[str] = Field(None, description="New notes (optional)")

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, v: Optional[str]) -> Optional[str]:
        """Validate currency code format."""
        return v.upper() if v is not None else v


class TransactionResponse(TransactionBase):
    """Schema for transaction responses."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID = Field(..., description="Unique transaction identifier")
    asset: Optional[AssetResponse] = Field(None, description="Asset information")
    created_at: datetime = Field(..., description="Transaction creation timestamp")
    updated_at: Optional[datetime] = Field(None, description="Last update timestamp")


class TransactionList(BaseModel):
    """Schema for transaction list responses."""

    transactions: List[TransactionResponse] = Field(..., description="List of transactions")
    total: int = Field(..., description="Total number of transactions")
    limit: int = Field(..., description="Items per page")
    offset: int = Field(..., description="Offset from start")


class TransactionSearch(BaseModel):
    """Schema for transaction search parameters."""

    asset_id: Optional[uuid.UUID] = Field(None, description="Filter by asset ID")
    from_date: Optional[date] = Field(None, description="Filter transactions from this date")
    to_date: Optional[date] = Field(None, description="Filter transactions until this date")
    transaction_type: Optional[TransactionType] = Field(None, alias="type", description="Filter by transaction type")
    limit: int = Field(default=50, ge=1, le=1000, description="Maximum number of results")
    offset: int = Field(default=0, ge=0, description="Number of results to skip")
