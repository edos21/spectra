"""
Service layer for Transaction operations.
"""

import uuid
from datetime import date
from typing import Any, Dict, List, Tuple

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.asset import asset_repository
from app.repositories.transaction import transaction_repository
from app.schemas.transaction import TransactionCreate, TransactionResponse, TransactionSearch, TransactionUpdate


class TransactionService:
    """Service for Transaction business logic."""

    def __init__(self):
        self.repository = transaction_repository
        self.asset_repository = asset_repository

    async def create_transaction(
        self, db: AsyncSession, transaction_data: TransactionCreate, account_id: uuid.UUID
    ) -> TransactionResponse:
        """Create a new transaction with validation."""

        # Verify asset exists
        asset = await self.asset_repository.get(db, transaction_data.asset_id)
        if not asset:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=f"Asset with ID {transaction_data.asset_id} not found"
            )

        # Validate transaction date (not in the future)
        if transaction_data.transaction_date > date.today():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Transaction date cannot be in the future"
            )

        # Map schema fields to model fields
        transaction_dict = transaction_data.model_dump()
        if "transaction_date" in transaction_dict:
            transaction_dict["date"] = transaction_dict.pop("transaction_date")
        if "transaction_type" in transaction_dict:
            transaction_dict["type"] = transaction_dict.pop("transaction_type")

        # Add account_id to transaction
        transaction_dict["account_id"] = account_id

        # Create transaction
        from app.models.transaction import Transaction

        db_transaction = Transaction(**transaction_dict)
        db.add(db_transaction)
        await db.commit()
        await db.refresh(db_transaction)
        transaction = db_transaction

        # Load the transaction with asset details
        transaction_with_asset = await self.repository.get_with_asset(db, transaction.id)

        return TransactionResponse.model_validate(transaction_with_asset)

    async def get_transaction(self, db: AsyncSession, transaction_id: uuid.UUID) -> TransactionResponse:
        """Get transaction by ID with asset details."""

        transaction = await self.repository.get_with_asset(db, transaction_id)
        if not transaction:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail=f"Transaction with ID {transaction_id} not found"
            )

        return TransactionResponse.model_validate(transaction)

    async def update_transaction(
        self, db: AsyncSession, transaction_id: uuid.UUID, transaction_data: TransactionUpdate
    ) -> TransactionResponse:
        """Update transaction with validation."""

        # Get existing transaction
        transaction = await self.repository.get(db, transaction_id)
        if not transaction:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail=f"Transaction with ID {transaction_id} not found"
            )

        # Validate date if provided
        if transaction_data.transaction_date and transaction_data.transaction_date > date.today():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Transaction date cannot be in the future"
            )

        # Update transaction
        updated_transaction = await self.repository.update(db, db_obj=transaction, obj_in=transaction_data)

        # Load with asset details
        transaction_with_asset = await self.repository.get_with_asset(db, updated_transaction.id)

        return TransactionResponse.model_validate(transaction_with_asset)

    async def delete_transaction(self, db: AsyncSession, transaction_id: uuid.UUID) -> bool:
        """Delete transaction."""

        transaction = await self.repository.get(db, transaction_id)
        if not transaction:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail=f"Transaction with ID {transaction_id} not found"
            )

        deleted_transaction = await self.repository.delete(db, id=transaction_id)
        return deleted_transaction is not None

    async def search_transactions(
        self, db: AsyncSession, search_params: TransactionSearch, account_id: uuid.UUID
    ) -> Tuple[List[TransactionResponse], int]:
        """Search transactions with filters for a specific account."""

        # Validate date range
        if search_params.from_date and search_params.to_date and search_params.from_date > search_params.to_date:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="from_date cannot be later than to_date"
            )

        # Verify asset exists if filtering by asset
        if search_params.asset_id:
            asset = await self.asset_repository.get(db, search_params.asset_id)
            if not asset:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST, detail=f"Asset with ID {search_params.asset_id} not found"
                )

        transactions, total = await self.repository.search(
            db,
            account_id=account_id,
            asset_id=search_params.asset_id,
            from_date=search_params.from_date,
            to_date=search_params.to_date,
            transaction_type=search_params.transaction_type,
            skip=search_params.offset,
            limit=search_params.limit,
        )

        transaction_responses = [TransactionResponse.model_validate(transaction) for transaction in transactions]
        return transaction_responses, total

    async def get_transactions_by_asset(
        self, db: AsyncSession, asset_id: uuid.UUID, skip: int = 0, limit: int = 100
    ) -> List[TransactionResponse]:
        """Get all transactions for a specific asset."""

        # Verify asset exists
        asset = await self.asset_repository.get(db, asset_id)
        if not asset:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Asset with ID {asset_id} not found")

        transactions = await self.repository.get_by_asset(db, asset_id=asset_id, skip=skip, limit=limit)

        return [TransactionResponse.model_validate(transaction) for transaction in transactions]

    async def get_recent_transactions(self, db: AsyncSession, limit: int = 10) -> List[TransactionResponse]:
        """Get most recent transactions."""

        transactions = await self.repository.get_recent(db, limit=limit)

        return [TransactionResponse.model_validate(transaction) for transaction in transactions]

    async def get_transaction_summary_by_asset(self, db: AsyncSession, asset_id: uuid.UUID) -> Dict[str, Any]:
        """Get transaction summary for an asset."""

        # Verify asset exists
        asset = await self.asset_repository.get(db, asset_id)
        if not asset:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Asset with ID {asset_id} not found")

        summary = await self.repository.get_summary_by_asset(db, asset_id=asset_id)
        return dict(summary)


# Create singleton instance
transaction_service = TransactionService()
