"""
FastAPI router for Transaction endpoints.
"""

import uuid
from datetime import date
from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_dependencies import get_current_user_account
from app.core.database import get_db
from app.models.transaction import TransactionType
from app.schemas.transaction import (
    TransactionCreate,
    TransactionList,
    TransactionResponse,
    TransactionSearch,
    TransactionUpdate,
)
from app.services.transaction_service import transaction_service

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.post("/", response_model=TransactionResponse, status_code=201)
async def create_transaction(
    transaction_data: TransactionCreate,
    db: AsyncSession = Depends(get_db),
    account_id: uuid.UUID = Depends(get_current_user_account),
) -> TransactionResponse:
    """
    Create a new transaction.

    - **asset_id**: Reference to the asset being traded
    - **date**: Date of the transaction (cannot be in the future)
    - **type**: BUY or SELL
    - **quantity**: Number of units traded (must be positive)
    - **price_per_unit**: Price per unit (must be positive)
    - **total_amount**: Total amount (should match quantity * price + commission)
    - **currency**: ISO 4217 currency code
    - **commission**: Commission paid (default: 0.00)
    - **notes**: Optional personal notes
    """
    return await transaction_service.create_transaction(db, transaction_data, account_id)


@router.get("/", response_model=TransactionList)
async def search_transactions(
    asset_id: uuid.UUID = Query(None, description="Filter by asset ID"),
    from_date: date = Query(None, description="Filter transactions from this date"),
    to_date: date = Query(None, description="Filter transactions until this date"),
    transaction_type: TransactionType = Query(None, alias="type", description="Filter by transaction type"),
    limit: int = Query(50, ge=1, le=1000, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    db: AsyncSession = Depends(get_db),
    account_id: uuid.UUID = Depends(get_current_user_account),
) -> TransactionList:
    """
    Search and list transactions with optional filters.

    Supports:
    - Filter by asset
    - Filter by date range
    - Filter by transaction type (BUY/SELL)
    - Pagination with limit/offset

    Results are ordered by date (most recent first).
    """
    search_params = TransactionSearch(
        asset_id=asset_id, from_date=from_date, to_date=to_date, type=transaction_type, limit=limit, offset=offset
    )

    transactions, total = await transaction_service.search_transactions(db, search_params, account_id)

    return TransactionList(transactions=transactions, total=total, limit=limit, offset=offset)


@router.get("/recent", response_model=List[TransactionResponse])
async def get_recent_transactions(
    limit: int = Query(10, ge=1, le=100, description="Maximum number of results"),
    db: AsyncSession = Depends(get_db),
) -> List[TransactionResponse]:
    """
    Get most recent transactions across all assets.
    """
    return await transaction_service.get_recent_transactions(db, limit)


@router.get("/by-asset/{asset_id}", response_model=List[TransactionResponse])
async def get_transactions_by_asset(
    asset_id: uuid.UUID,
    skip: int = Query(0, ge=0, description="Number of results to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of results"),
    db: AsyncSession = Depends(get_db),
) -> List[TransactionResponse]:
    """
    Get all transactions for a specific asset.

    Results are ordered by date (most recent first).
    """
    return await transaction_service.get_transactions_by_asset(db, asset_id, skip, limit)


@router.get("/summary/by-asset/{asset_id}")
async def get_transaction_summary_by_asset(
    asset_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    Get transaction summary statistics for an asset.

    Returns:
    - Total transactions count
    - Buy/sell transaction counts
    - Total quantities bought/sold
    - Net quantity held
    """
    return await transaction_service.get_transaction_summary_by_asset(db, asset_id)


@router.get("/{transaction_id}", response_model=TransactionResponse)
async def get_transaction(
    transaction_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> TransactionResponse:
    """
    Get transaction by ID with asset details.
    """
    return await transaction_service.get_transaction(db, transaction_id)


@router.put("/{transaction_id}", response_model=TransactionResponse)
async def update_transaction(
    transaction_id: uuid.UUID,
    transaction_data: TransactionUpdate,
    db: AsyncSession = Depends(get_db),
) -> TransactionResponse:
    """
    Update an existing transaction.

    Only provided fields will be updated. Date cannot be in the future.
    """
    return await transaction_service.update_transaction(db, transaction_id, transaction_data)


@router.delete("/{transaction_id}", status_code=204)
async def delete_transaction(
    transaction_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> None:
    """
    Delete a transaction.

    This will affect portfolio calculations and holdings.
    """
    await transaction_service.delete_transaction(db, transaction_id)
