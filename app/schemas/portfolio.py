"""
Pydantic schemas for Portfolio analytics and summaries.
"""

from datetime import date
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, Field

from app.models.asset import AssetClassification, AssetType
from app.schemas.asset import AssetResponse


class HoldingResponse(BaseModel):
    """Schema for individual asset holdings."""

    asset: AssetResponse = Field(..., description="Asset information")
    total_quantity: Decimal = Field(..., description="Total units held")
    avg_price_usd: Decimal = Field(..., description="Average purchase price in USD")
    current_price_usd: Optional[Decimal] = Field(None, description="Current market price in USD")
    current_value_usd: Decimal = Field(..., description="Current market value in USD")
    invested_amount_usd: Decimal = Field(..., description="Total amount invested in USD")
    unrealized_pnl_usd: Decimal = Field(..., description="Unrealized profit/loss in USD")
    unrealized_pnl_pct: Decimal = Field(..., description="Unrealized P&L percentage")
    allocation_pct: Decimal = Field(..., description="Percentage of total portfolio")


class AllocationByType(BaseModel):
    """Schema for allocation breakdown by asset type."""

    asset_type: AssetType = Field(..., description="Asset type")
    value_usd: Decimal = Field(..., description="Total value in USD")
    allocation_pct: Decimal = Field(..., description="Percentage of total portfolio")
    count: int = Field(..., description="Number of assets in this category")


class AllocationByClassification(BaseModel):
    """Schema for allocation breakdown by classification."""

    classification: AssetClassification = Field(..., description="Asset classification")
    value_usd: Decimal = Field(..., description="Total value in USD")
    allocation_pct: Decimal = Field(..., description="Percentage of total portfolio")
    count: int = Field(..., description="Number of assets in this category")


class PortfolioSummary(BaseModel):
    """Schema for portfolio summary response."""

    total_value_usd: Decimal = Field(..., description="Total portfolio value in USD")
    total_invested_usd: Decimal = Field(..., description="Total amount invested in USD")
    total_pnl_usd: Decimal = Field(..., description="Total profit/loss in USD")
    total_pnl_pct: Decimal = Field(..., description="Total P&L percentage")

    holdings_count: int = Field(..., description="Number of different assets held")
    transactions_count: int = Field(..., description="Total number of transactions")

    allocation_by_type: List[AllocationByType] = Field(..., description="Portfolio allocation by asset type")
    allocation_by_classification: List[AllocationByClassification] = Field(
        ..., description="Portfolio allocation by classification"
    )

    last_updated: Optional[date] = Field(None, description="Last price update date")


class PortfolioHoldings(BaseModel):
    """Schema for detailed portfolio holdings."""

    holdings: List[HoldingResponse] = Field(..., description="List of current holdings")
    summary: PortfolioSummary = Field(..., description="Portfolio summary")


class PortfolioPerformance(BaseModel):
    """Schema for portfolio performance metrics."""

    period_start: date = Field(..., description="Start date of the period")
    period_end: date = Field(..., description="End date of the period")

    start_value_usd: Decimal = Field(..., description="Portfolio value at period start")
    end_value_usd: Decimal = Field(..., description="Portfolio value at period end")

    total_return_usd: Decimal = Field(..., description="Total return in USD")
    total_return_pct: Decimal = Field(..., description="Total return percentage")

    # Investment flow during period
    deposits_usd: Decimal = Field(..., description="Money added during period")
    withdrawals_usd: Decimal = Field(..., description="Money withdrawn during period")

    # Time-weighted return (excludes impact of deposits/withdrawals)
    time_weighted_return_pct: Decimal = Field(..., description="Time-weighted return percentage")


class PortfolioSearch(BaseModel):
    """Schema for portfolio search and filtering parameters."""

    asset_type: Optional[AssetType] = Field(None, description="Filter holdings by asset type")
    classification: Optional[AssetClassification] = Field(None, description="Filter holdings by classification")
    min_allocation_pct: Optional[Decimal] = Field(None, ge=0, le=100, description="Minimum allocation percentage")
    only_active: bool = Field(default=True, description="Show only assets with non-zero holdings")
