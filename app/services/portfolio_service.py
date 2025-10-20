"""
Service layer for Portfolio calculations and analytics.
"""

import uuid
from collections import defaultdict
from decimal import Decimal
from typing import Dict, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.asset import Asset
from app.models.transaction import Transaction, TransactionType
from app.repositories.asset import asset_repository
from app.repositories.transaction import transaction_repository
from app.schemas.portfolio import (
    AllocationByClassification,
    AllocationByType,
    HoldingResponse,
    PortfolioHoldings,
    PortfolioSearch,
    PortfolioSummary,
)


class PortfolioService:
    """Service for Portfolio calculations and analytics."""

    def __init__(self):
        self.asset_repository = asset_repository
        self.transaction_repository = transaction_repository

    async def calculate_holdings(self, db: AsyncSession, account_id: Optional[uuid.UUID]) -> Dict[uuid.UUID, dict]:
        """Calculate current holdings for a specific account."""

        # Get all transactions with assets for this account
        stmt = select(Transaction, Asset).join(Asset).order_by(Transaction.date, Transaction.created_at)

        if account_id is not None:
            stmt = stmt.where(Transaction.account_id == account_id)
        result = await db.execute(stmt)

        holdings: Dict[uuid.UUID, dict] = defaultdict(
            lambda: {
                "asset": None,
                "quantity": Decimal("0"),
                "total_invested": Decimal("0"),
                "total_cost": Decimal("0"),
                "transactions": [],
            }
        )

        for transaction, asset in result:
            asset_id = transaction.asset_id
            holdings[asset_id]["asset"] = asset
            holdings[asset_id]["transactions"].append(transaction)

            if transaction.type == TransactionType.BUY:
                holdings[asset_id]["quantity"] += transaction.quantity
                # Convert to USD - for now assume all prices are in USD or use currency field
                total_cost = transaction.total_amount + transaction.commission
                holdings[asset_id]["total_invested"] += total_cost
                holdings[asset_id]["total_cost"] += total_cost
            else:  # SELL
                holdings[asset_id]["quantity"] -= transaction.quantity
                # For sales, we reduce the cost basis proportionally
                current_quantity = holdings[asset_id]["quantity"]
                if isinstance(current_quantity, Decimal) and current_quantity > 0:
                    sold_ratio = transaction.quantity / (current_quantity + transaction.quantity)
                    cost_reduction = holdings[asset_id]["total_cost"] * sold_ratio
                    holdings[asset_id]["total_cost"] -= cost_reduction

        # Filter out assets with zero or negative holdings
        active_holdings = {}
        for asset_id, holding in holdings.items():
            quantity = holding["quantity"]
            if isinstance(quantity, Decimal) and quantity > 0:
                active_holdings[asset_id] = holding

        return active_holdings

    async def get_portfolio_summary(
        self, db: AsyncSession, base_currency: str = "USD", account_id: Optional[uuid.UUID] = None
    ) -> PortfolioSummary:
        """Get complete portfolio summary with allocations for a specific account."""

        holdings = await self.calculate_holdings(db, account_id)

        if not holdings:
            # Return empty portfolio
            return PortfolioSummary(
                total_value_usd=Decimal("0"),
                total_invested_usd=Decimal("0"),
                total_pnl_usd=Decimal("0"),
                total_pnl_pct=Decimal("0"),
                holdings_count=0,
                transactions_count=0,
                allocation_by_type=[],
                allocation_by_classification=[],
                last_updated=None,
            )

        # Calculate totals
        total_value = Decimal("0")
        total_invested = Decimal("0")
        type_allocations: Dict[str, dict] = defaultdict(lambda: {"value": Decimal("0"), "count": 0})
        classification_allocations: Dict[str, dict] = defaultdict(lambda: {"value": Decimal("0"), "count": 0})

        for holding in holdings.values():
            asset = holding["asset"]
            # For MVP, assume current price equals average price (no real-time prices yet)
            quantity = holding["quantity"]
            total_cost = holding["total_cost"]
            if isinstance(quantity, Decimal) and isinstance(total_cost, Decimal) and quantity > 0:
                current_value = quantity * (total_cost / quantity)
            else:
                current_value = Decimal("0")

            total_value += current_value
            total_invested += holding["total_invested"]

            asset_type_str = str(asset.asset_type.value)
            classification_str = str(asset.classification.value)

            type_allocations[asset_type_str]["value"] += current_value
            type_allocations[asset_type_str]["count"] += 1

            classification_allocations[classification_str]["value"] += current_value
            classification_allocations[classification_str]["count"] += 1

        # Calculate P&L
        total_pnl = total_value - total_invested
        total_pnl_pct = (total_pnl / total_invested * 100) if total_invested > 0 else Decimal("0")

        # Create allocation responses
        allocation_by_type = []
        for asset_type_str, data in type_allocations.items():
            allocation_pct = (data["value"] / total_value * 100) if total_value > 0 else Decimal("0")
            allocation_by_type.append(
                AllocationByType(
                    asset_type=asset_type_str,
                    value_usd=data["value"],
                    allocation_pct=allocation_pct,
                    count=data["count"],
                )
            )

        allocation_by_classification = []
        for classification_str, data in classification_allocations.items():
            allocation_pct = (data["value"] / total_value * 100) if total_value > 0 else Decimal("0")
            allocation_by_classification.append(
                AllocationByClassification(
                    classification=classification_str,
                    value_usd=data["value"],
                    allocation_pct=allocation_pct,
                    count=data["count"],
                )
            )

        # Count total transactions
        total_transactions = await self.transaction_repository.count(db)

        return PortfolioSummary(
            total_value_usd=total_value,
            total_invested_usd=total_invested,
            total_pnl_usd=total_pnl,
            total_pnl_pct=total_pnl_pct,
            holdings_count=len(holdings),
            transactions_count=total_transactions,
            allocation_by_type=allocation_by_type,
            allocation_by_classification=allocation_by_classification,
            last_updated=None,  # Will be updated when we add price sync
        )

    async def get_portfolio_holdings(
        self, db: AsyncSession, search_params: Optional[PortfolioSearch] = None, account_id: Optional[uuid.UUID] = None
    ) -> PortfolioHoldings:
        """Get detailed portfolio holdings with filters for a specific account."""

        holdings = await self.calculate_holdings(db, account_id)
        summary = await self.get_portfolio_summary(db, "USD", account_id)

        holding_responses = []

        for asset_id, holding in holdings.items():
            asset = holding["asset"]

            # Apply filters if provided
            if search_params:
                if search_params.asset_type and asset.asset_type != search_params.asset_type:
                    continue
                if search_params.classification and asset.classification != search_params.classification:
                    continue
                if not search_params.only_active and holding["quantity"] <= 0:
                    continue

            # Calculate metrics
            avg_price = holding["total_cost"] / holding["quantity"] if holding["quantity"] > 0 else Decimal("0")
            current_price = avg_price  # For MVP, assume current price = avg price
            current_value = holding["quantity"] * current_price
            unrealized_pnl = current_value - holding["total_invested"]
            unrealized_pnl_pct = (
                (unrealized_pnl / holding["total_invested"] * 100) if holding["total_invested"] > 0 else Decimal("0")
            )
            allocation_pct = (
                (current_value / summary.total_value_usd * 100) if summary.total_value_usd > 0 else Decimal("0")
            )

            # Apply minimum allocation filter
            if search_params and search_params.min_allocation_pct:
                if allocation_pct < search_params.min_allocation_pct:
                    continue

            from app.schemas.asset import AssetResponse

            holding_response = HoldingResponse(
                asset=AssetResponse.model_validate(asset),
                total_quantity=holding["quantity"],
                avg_price_usd=avg_price,
                current_price_usd=current_price,
                current_value_usd=current_value,
                invested_amount_usd=holding["total_invested"],
                unrealized_pnl_usd=unrealized_pnl,
                unrealized_pnl_pct=unrealized_pnl_pct,
                allocation_pct=allocation_pct,
            )

            holding_responses.append(holding_response)

        # Sort by allocation percentage (descending)
        holding_responses.sort(key=lambda x: x.allocation_pct, reverse=True)

        return PortfolioHoldings(holdings=holding_responses, summary=summary)

    async def get_asset_holding(
        self, db: AsyncSession, asset_id: uuid.UUID, account_id: uuid.UUID
    ) -> Optional[HoldingResponse]:
        """Get holding details for a specific asset in a specific account."""

        holdings = await self.calculate_holdings(db, account_id)

        if asset_id not in holdings:
            return None

        holding = holdings[asset_id]
        asset = holding["asset"]

        # Calculate metrics
        avg_price = holding["total_cost"] / holding["quantity"] if holding["quantity"] > 0 else Decimal("0")
        current_price = avg_price  # For MVP
        current_value = holding["quantity"] * current_price
        unrealized_pnl = current_value - holding["total_invested"]
        unrealized_pnl_pct = (
            (unrealized_pnl / holding["total_invested"] * 100) if holding["total_invested"] > 0 else Decimal("0")
        )

        # Get total portfolio value for allocation calculation
        summary = await self.get_portfolio_summary(db)
        allocation_pct = (
            (current_value / summary.total_value_usd * 100) if summary.total_value_usd > 0 else Decimal("0")
        )

        from app.schemas.asset import AssetResponse

        return HoldingResponse(
            asset=AssetResponse.model_validate(asset),
            total_quantity=holding["quantity"],
            avg_price_usd=avg_price,
            current_price_usd=current_price,
            current_value_usd=current_value,
            invested_amount_usd=holding["total_invested"],
            unrealized_pnl_usd=unrealized_pnl,
            unrealized_pnl_pct=unrealized_pnl_pct,
            allocation_pct=allocation_pct,
        )


# Create singleton instance
portfolio_service = PortfolioService()
