"""
Repository for Asset model operations.
"""

import uuid
from typing import List, Optional, Tuple

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.asset import Asset, AssetClassification, AssetSource, AssetType
from app.repositories.base import BaseRepository
from app.schemas.asset import AssetCreate, AssetUpdate


class AssetRepository(BaseRepository[Asset, AssetCreate, AssetUpdate]):
    """Repository for Asset operations."""

    def __init__(self):
        super().__init__(Asset)

    async def get_by_ticker(self, db: AsyncSession, *, ticker: str) -> Optional[Asset]:
        """Get asset by ticker symbol."""
        stmt = select(Asset).where(Asset.ticker == ticker.upper())
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    async def search(
        self,
        db: AsyncSession,
        *,
        search: Optional[str] = None,
        asset_type: Optional[AssetType] = None,
        classification: Optional[AssetClassification] = None,
        account_id: Optional[uuid.UUID] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> Tuple[List[Asset], int]:
        """Search assets with filters and return results + total count."""

        # Base query
        stmt = select(Asset)
        count_stmt = select(func.count(Asset.id))

        # Apply filters
        filters = []

        if search:
            search_term = f"%{search.lower()}%"
            filters.append(
                or_(func.lower(Asset.ticker).contains(search_term), func.lower(Asset.name).contains(search_term))
            )

        if asset_type:
            filters.append(Asset.asset_type == asset_type)  # type: ignore

        if classification:
            filters.append(Asset.classification == classification)  # type: ignore

        # Filter by account: show external assets (public) + manual assets from user's account
        if account_id is not None:
            print(f"🔍 Repository: Filtering with account_id: {account_id}")
            # Show external assets (source != MANUAL) OR manual assets from user's account
            account_filter = or_(
                Asset.source != AssetSource.MANUAL,  # External assets (public)
                and_(
                    Asset.source == AssetSource.MANUAL, Asset.account_id == account_id
                ),  # Manual assets from user's account
            )
            filters.append(account_filter)
        else:
            print("🔍 Repository: No account_id provided, showing only external assets")
            # If no account provided, only show external assets
            filters.append(Asset.source != AssetSource.MANUAL)

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        # Get total count
        count_result = await db.execute(count_stmt)
        total = count_result.scalar() or 0

        # Get paginated results
        stmt = stmt.offset(skip).limit(limit).order_by(Asset.ticker)
        result = await db.execute(stmt)
        assets = list(result.scalars().all())

        return assets, total

    async def get_by_type(
        self, db: AsyncSession, *, asset_type: AssetType, skip: int = 0, limit: int = 100
    ) -> List[Asset]:
        """Get assets by type."""
        stmt = select(Asset).where(Asset.asset_type == asset_type).offset(skip).limit(limit).order_by(Asset.ticker)  # type: ignore
        result = await db.execute(stmt)
        return list(result.scalars().all())

    async def get_by_classification(
        self, db: AsyncSession, *, classification: AssetClassification, skip: int = 0, limit: int = 100
    ) -> List[Asset]:
        """Get assets by classification."""
        stmt = (
            select(Asset).where(Asset.classification == classification).offset(skip).limit(limit).order_by(Asset.ticker)  # type: ignore
        )
        result = await db.execute(stmt)
        return list(result.scalars().all())

    async def check_ticker_exists(
        self, db: AsyncSession, *, ticker: str, exclude_id: Optional[uuid.UUID] = None
    ) -> bool:
        """Check if ticker already exists (useful for validation)."""
        stmt = select(Asset).where(Asset.ticker == ticker.upper())

        if exclude_id:
            stmt = stmt.where(Asset.id != exclude_id)

        result = await db.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def get_tickers_list(self, db: AsyncSession) -> List[str]:
        """Get list of all tickers for autocomplete."""
        stmt = select(Asset.ticker).order_by(Asset.ticker)
        result = await db.execute(stmt)
        return list(result.scalars().all())


# Create singleton instance
asset_repository = AssetRepository()
