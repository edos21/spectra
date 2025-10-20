"""
FastAPI router for Portfolio endpoints.
"""

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_dependencies import get_current_user_account
from app.core.database import get_db
from app.models.asset import AssetClassification, AssetType
from app.schemas.portfolio import HoldingResponse, PortfolioHoldings, PortfolioSearch, PortfolioSummary
from app.services.portfolio_service import portfolio_service

router = APIRouter(prefix="/portfolio", tags=["portfolio"])


@router.get("/summary", response_model=PortfolioSummary)
async def get_portfolio_summary(
    base_currency: str = Query("USD", description="Base currency for calculations"),
    db: AsyncSession = Depends(get_db),
    account_id: uuid.UUID = Depends(get_current_user_account),
) -> PortfolioSummary:
    """
    Get complete portfolio summary with key metrics and allocations.

    Returns:
    - Total portfolio value and P&L
    - Asset counts and allocation breakdowns
    - Performance metrics

    Note: In MVP, prices are based on average cost. Real-time pricing will be added later.
    """
    return await portfolio_service.get_portfolio_summary(db, base_currency, account_id)


@router.get("/holdings", response_model=PortfolioHoldings)
async def get_portfolio_holdings(
    asset_type: AssetType = Query(None, description="Filter holdings by asset type"),
    classification: AssetClassification = Query(None, description="Filter holdings by classification"),
    min_allocation_pct: float = Query(None, ge=0, le=100, description="Minimum allocation percentage"),
    only_active: bool = Query(True, description="Show only assets with non-zero holdings"),
    db: AsyncSession = Depends(get_db),
    account_id: uuid.UUID = Depends(get_current_user_account),
) -> PortfolioHoldings:
    """
    Get detailed portfolio holdings with optional filters.

    Returns holdings data including:
    - Asset details
    - Current positions and values
    - P&L calculations
    - Allocation percentages

    Supports filtering by:
    - Asset type (ETF, STOCK, CRYPTO, etc.)
    - Classification (renta_fija, renta_variable, etc.)
    - Minimum allocation percentage
    - Active holdings only
    """
    search_params = PortfolioSearch(
        asset_type=asset_type,
        classification=classification,
        min_allocation_pct=min_allocation_pct,
        only_active=only_active,
    )

    return await portfolio_service.get_portfolio_holdings(db, search_params, account_id)


@router.get("/holdings/{asset_id}", response_model=Optional[HoldingResponse])
async def get_asset_holding(
    asset_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    account_id: uuid.UUID = Depends(get_current_user_account),
) -> Optional[HoldingResponse]:
    """
    Get detailed holding information for a specific asset.

    Returns None if the asset is not currently held in the portfolio.
    """
    return await portfolio_service.get_asset_holding(db, asset_id, account_id)
