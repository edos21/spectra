"""
FastAPI router for Asset endpoints.
"""

import uuid
from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.asset import AssetClassification, AssetType
from app.schemas.asset import AssetCreate, AssetList, AssetResponse, AssetSearch, AssetUpdate
from app.services.asset_service import asset_service

router = APIRouter(prefix="/assets", tags=["assets"])


@router.post("/", response_model=AssetResponse, status_code=201)
async def create_asset(
    asset_data: AssetCreate,
    db: AsyncSession = Depends(get_db),
) -> AssetResponse:
    """
    Create a new asset.

    - **ticker**: Asset ticker/symbol (must be unique)
    - **name**: Full name of the asset
    - **asset_type**: Type of asset (ETF, STOCK, CRYPTO, etc.)
    - **classification**: Investment classification
    - **currency**: ISO 4217 currency code (default: USD)
    - **notes**: Optional personal notes
    - **extra_data**: Optional additional data
    """
    return await asset_service.create_asset(db, asset_data)


@router.get("/", response_model=AssetList)
async def search_assets(
    search: str = Query(None, description="Search term for ticker or name"),
    asset_type: AssetType = Query(None, description="Filter by asset type"),
    classification: AssetClassification = Query(None, description="Filter by classification"),
    limit: int = Query(50, ge=1, le=1000, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    db: AsyncSession = Depends(get_db),
) -> AssetList:
    """
    Search and list assets with optional filters.

    Supports:
    - Text search in ticker and name
    - Filter by asset type
    - Filter by classification
    - Pagination with limit/offset
    """
    search_params = AssetSearch(
        search=search, asset_type=asset_type, classification=classification, limit=limit, offset=offset
    )

    assets, total = await asset_service.search_assets(db, search_params)

    return AssetList(assets=assets, total=total, limit=limit, offset=offset)


@router.get("/tickers", response_model=List[str])
async def get_tickers_autocomplete(
    db: AsyncSession = Depends(get_db),
) -> List[str]:
    """
    Get list of all asset tickers for autocomplete functionality.
    """
    return await asset_service.get_tickers_autocomplete(db)


@router.get("/by-type/{asset_type}", response_model=List[AssetResponse])
async def get_assets_by_type(
    asset_type: AssetType,
    skip: int = Query(0, ge=0, description="Number of results to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of results"),
    db: AsyncSession = Depends(get_db),
) -> List[AssetResponse]:
    """
    Get assets filtered by type.
    """
    return await asset_service.get_assets_by_type(db, asset_type, skip, limit)


@router.get("/by-classification/{classification}", response_model=List[AssetResponse])
async def get_assets_by_classification(
    classification: AssetClassification,
    skip: int = Query(0, ge=0, description="Number of results to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of results"),
    db: AsyncSession = Depends(get_db),
) -> List[AssetResponse]:
    """
    Get assets filtered by classification.
    """
    return await asset_service.get_assets_by_classification(db, classification, skip, limit)


@router.get("/ticker/{ticker}", response_model=AssetResponse)
async def get_asset_by_ticker(
    ticker: str,
    db: AsyncSession = Depends(get_db),
) -> AssetResponse:
    """
    Get asset by ticker symbol.
    """
    return await asset_service.get_asset_by_ticker(db, ticker)


@router.get("/{asset_id}", response_model=AssetResponse)
async def get_asset(
    asset_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> AssetResponse:
    """
    Get asset by ID.
    """
    return await asset_service.get_asset(db, asset_id)


@router.put("/{asset_id}", response_model=AssetResponse)
async def update_asset(
    asset_id: uuid.UUID,
    asset_data: AssetUpdate,
    db: AsyncSession = Depends(get_db),
) -> AssetResponse:
    """
    Update an existing asset.

    Only provided fields will be updated. Ticker uniqueness is enforced.
    """
    return await asset_service.update_asset(db, asset_id, asset_data)


@router.delete("/{asset_id}", status_code=204)
async def delete_asset(
    asset_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> None:
    """
    Delete an asset.

    Note: Cannot delete assets that have associated transactions.
    """
    await asset_service.delete_asset(db, asset_id)
