"""
Pydantic schemas for request/response validation.
"""

from .asset import AssetCreate, AssetList, AssetResponse, AssetSearch, AssetUpdate
from .portfolio import (
    AllocationByClassification,
    AllocationByType,
    HoldingResponse,
    PortfolioHoldings,
    PortfolioPerformance,
    PortfolioSearch,
    PortfolioSummary,
)
from .transaction import TransactionCreate, TransactionList, TransactionResponse, TransactionSearch, TransactionUpdate
from .user import UserCreate, UserResponse, UserUpdate

__all__ = [
    # User schemas
    "UserCreate",
    "UserResponse",
    "UserUpdate",
    # Asset schemas
    "AssetCreate",
    "AssetUpdate",
    "AssetResponse",
    "AssetList",
    "AssetSearch",
    # Transaction schemas
    "TransactionCreate",
    "TransactionUpdate",
    "TransactionResponse",
    "TransactionList",
    "TransactionSearch",
    # Portfolio schemas
    "HoldingResponse",
    "AllocationByType",
    "AllocationByClassification",
    "PortfolioSummary",
    "PortfolioHoldings",
    "PortfolioPerformance",
    "PortfolioSearch",
]
