"""
Repository for Transaction model operations.
"""

import uuid
from datetime import date
from typing import List, Optional, Tuple

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.transaction import Transaction, TransactionType
from app.repositories.base import BaseRepository
from app.schemas.transaction import TransactionCreate, TransactionUpdate


class TransactionRepository(BaseRepository[Transaction, TransactionCreate, TransactionUpdate]):
    """Repository for Transaction operations."""

    def __init__(self):
        super().__init__(Transaction)

    async def get_with_asset(self, db: AsyncSession, id: uuid.UUID) -> Optional[Transaction]:
        """Get transaction with asset details loaded."""
        stmt = select(Transaction).options(selectinload(Transaction.asset)).where(Transaction.id == id)
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_asset(
        self, db: AsyncSession, *, asset_id: uuid.UUID, skip: int = 0, limit: int = 100
    ) -> List[Transaction]:
        """Get transactions for a specific asset."""
        stmt = (
            select(Transaction)
            .options(selectinload(Transaction.asset))
            .where(Transaction.asset_id == asset_id)
            .order_by(Transaction.date.desc(), Transaction.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await db.execute(stmt)
        return list(result.scalars().all())

    async def search(
        self,
        db: AsyncSession,
        *,
        account_id: Optional[uuid.UUID] = None,
        asset_id: Optional[uuid.UUID] = None,
        from_date: Optional[date] = None,
        to_date: Optional[date] = None,
        transaction_type: Optional[TransactionType] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> Tuple[List[Transaction], int]:
        """Search transactions with filters and return results + total count."""

        # Base query with asset loaded
        stmt = select(Transaction).options(selectinload(Transaction.asset))
        count_stmt = select(func.count(Transaction.id))

        # Apply filters
        filters = []

        if account_id:
            filters.append(Transaction.account_id == account_id)

        if asset_id:
            filters.append(Transaction.asset_id == asset_id)

        if from_date:
            filters.append(Transaction.date >= from_date)

        if to_date:
            filters.append(Transaction.date <= to_date)

        if transaction_type:
            filters.append(Transaction.type == transaction_type)  # type: ignore

        if filters:
            stmt = stmt.where(and_(*filters))
            count_stmt = count_stmt.where(and_(*filters))

        # Get total count
        count_result = await db.execute(count_stmt)
        total = count_result.scalar() or 0

        # Get paginated results
        stmt = stmt.offset(skip).limit(limit).order_by(Transaction.date.desc(), Transaction.created_at.desc())
        result = await db.execute(stmt)
        transactions = list(result.scalars().all())

        return transactions, total

    async def get_recent(self, db: AsyncSession, *, limit: int = 10) -> List[Transaction]:
        """Get most recent transactions."""
        stmt = (
            select(Transaction)
            .options(selectinload(Transaction.asset))
            .order_by(Transaction.created_at.desc())
            .limit(limit)
        )
        result = await db.execute(stmt)
        return list(result.scalars().all())

    async def get_by_date_range(
        self, db: AsyncSession, *, from_date: date, to_date: date, asset_id: Optional[uuid.UUID] = None
    ) -> List[Transaction]:
        """Get transactions within a date range."""
        filters = [Transaction.date >= from_date, Transaction.date <= to_date]

        if asset_id:
            filters.append(Transaction.asset_id == asset_id)

        stmt = (
            select(Transaction)
            .options(selectinload(Transaction.asset))
            .where(and_(*filters))
            .order_by(Transaction.date.asc())
        )
        result = await db.execute(stmt)
        return list(result.scalars().all())

    async def get_summary_by_asset(self, db: AsyncSession, *, asset_id: uuid.UUID) -> dict:
        """Get transaction summary for an asset."""
        # Count transactions by type
        buy_stmt = select(func.count(Transaction.id), func.sum(Transaction.quantity)).where(
            and_(Transaction.asset_id == asset_id, Transaction.type == TransactionType.BUY)  # type: ignore
        )

        sell_stmt = select(func.count(Transaction.id), func.sum(Transaction.quantity)).where(
            and_(Transaction.asset_id == asset_id, Transaction.type == TransactionType.SELL)  # type: ignore
        )

        buy_result = await db.execute(buy_stmt)
        sell_result = await db.execute(sell_stmt)

        buy_count, buy_quantity = buy_result.first() or (0, 0)
        sell_count, sell_quantity = sell_result.first() or (0, 0)

        return {
            "total_transactions": buy_count + sell_count,
            "buy_transactions": buy_count or 0,
            "sell_transactions": sell_count or 0,
            "total_bought": buy_quantity or 0,
            "total_sold": sell_quantity or 0,
            "net_quantity": (buy_quantity or 0) - (sell_quantity or 0),
        }

    async def count_by_asset(self, db: AsyncSession, *, asset_id: uuid.UUID) -> int:
        """Count transactions for a specific asset."""
        stmt = select(func.count(Transaction.id)).where(Transaction.asset_id == asset_id)
        result = await db.execute(stmt)
        return result.scalar() or 0


# Create singleton instance
transaction_repository = TransactionRepository()
