"""
Service layer for Asset operations.
"""

import uuid
from typing import List, Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.asset import AssetClassification, AssetType
from app.repositories.asset import asset_repository
from app.schemas.asset import AssetCreate, AssetResponse, AssetSearch, AssetUpdate


class AssetService:
    """Service for Asset business logic."""

    def __init__(self):
        self.repository = asset_repository

    async def create_asset(self, db: AsyncSession, asset_data: AssetCreate) -> AssetResponse:
        """Create a new asset with validation."""

        # Check if ticker already exists
        existing_asset = await self.repository.get_by_ticker(db, ticker=asset_data.ticker)
        if existing_asset:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Asset with ticker '{asset_data.ticker}' already exists",
            )

        # Create asset
        asset = await self.repository.create(db, obj_in=asset_data)
        return AssetResponse.model_validate(asset)

    async def get_asset(self, db: AsyncSession, asset_id: uuid.UUID) -> AssetResponse:
        """Get asset by ID."""

        asset = await self.repository.get(db, asset_id)
        if not asset:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Asset with ID {asset_id} not found")

        return AssetResponse.model_validate(asset)

    async def get_asset_by_ticker(self, db: AsyncSession, ticker: str) -> AssetResponse:
        """Get asset by ticker."""

        asset = await self.repository.get_by_ticker(db, ticker=ticker)
        if not asset:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Asset with ticker '{ticker}' not found")

        return AssetResponse.model_validate(asset)

    async def update_asset(self, db: AsyncSession, asset_id: uuid.UUID, asset_data: AssetUpdate) -> AssetResponse:
        """Update asset with validation."""

        # Get existing asset
        asset = await self.repository.get(db, asset_id)
        if not asset:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Asset with ID {asset_id} not found")

        # Check ticker uniqueness if ticker is being updated
        if asset_data.ticker and asset_data.ticker != asset.ticker:
            ticker_exists = await self.repository.check_ticker_exists(db, ticker=asset_data.ticker, exclude_id=asset_id)
            if ticker_exists:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Asset with ticker '{asset_data.ticker}' already exists",
                )

        # Update asset
        updated_asset = await self.repository.update(db, db_obj=asset, obj_in=asset_data)
        return AssetResponse.model_validate(updated_asset)

    async def delete_asset(self, db: AsyncSession, asset_id: uuid.UUID) -> bool:
        """Delete asset if it has no transactions."""

        asset = await self.repository.get(db, asset_id)
        if not asset:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Asset with ID {asset_id} not found")

        # Check if asset has transactions (this would be handled by foreign key constraint)
        # But we can provide a more user-friendly error message
        # For now, let the database constraint handle it

        deleted_asset = await self.repository.delete(db, id=asset_id)
        return deleted_asset is not None

    async def search_assets(
        self, db: AsyncSession, search_params: AssetSearch, account_id: Optional[uuid.UUID] = None
    ) -> Tuple[List[AssetResponse], int]:
        """Search assets with filters."""

        assets, total = await self.repository.search(
            db,
            search=search_params.search,
            asset_type=search_params.asset_type,
            classification=search_params.classification,
            account_id=account_id,
            skip=search_params.offset,
            limit=search_params.limit,
        )

        asset_responses = [AssetResponse.model_validate(asset) for asset in assets]
        return asset_responses, total

    async def get_assets_by_type(
        self, db: AsyncSession, asset_type: AssetType, skip: int = 0, limit: int = 100
    ) -> List[AssetResponse]:
        """Get assets filtered by type."""

        assets = await self.repository.get_by_type(db, asset_type=asset_type, skip=skip, limit=limit)

        return [AssetResponse.model_validate(asset) for asset in assets]

    async def get_assets_by_classification(
        self, db: AsyncSession, classification: AssetClassification, skip: int = 0, limit: int = 100
    ) -> List[AssetResponse]:
        """Get assets filtered by classification."""

        assets = await self.repository.get_by_classification(db, classification=classification, skip=skip, limit=limit)

        return [AssetResponse.model_validate(asset) for asset in assets]

    async def get_tickers_autocomplete(self, db: AsyncSession) -> List[str]:
        """Get list of all tickers for autocomplete."""

        tickers = await self.repository.get_tickers_list(db)
        return list(tickers)


# Create singleton instance
asset_service = AssetService()
