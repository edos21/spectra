"""
Pydantic schemas for Asset model validation.
"""

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.asset import AssetClassification, AssetType


class AssetBase(BaseModel):
    """Base asset schema with common fields."""

    ticker: str = Field(..., min_length=1, max_length=20, description="Asset ticker/symbol (e.g., AAPL, BTC-USD)")
    name: str = Field(..., min_length=1, max_length=255, description="Full name of the asset")
    asset_type: AssetType = Field(..., description="Type of asset (ETF, STOCK, CRYPTO, etc.)")
    classification: AssetClassification = Field(..., description="Investment classification for allocation")
    currency: str = Field(default="USD", min_length=3, max_length=3, description="ISO 4217 currency code")
    notes: Optional[str] = Field(None, description="Personal notes about the asset")
    extra_data: Optional[Dict[str, Any]] = Field(None, description="Additional asset-specific data")


class AssetCreate(AssetBase):
    """Schema for creating a new asset."""

    pass


class AssetUpdate(BaseModel):
    """Schema for updating asset information."""

    ticker: Optional[str] = Field(None, min_length=1, max_length=20, description="New ticker/symbol (optional)")
    name: Optional[str] = Field(None, min_length=1, max_length=255, description="New name (optional)")
    asset_type: Optional[AssetType] = Field(None, description="New asset type (optional)")
    classification: Optional[AssetClassification] = Field(None, description="New classification (optional)")
    currency: Optional[str] = Field(None, min_length=3, max_length=3, description="New currency (optional)")
    notes: Optional[str] = Field(None, description="New notes (optional)")
    extra_data: Optional[Dict[str, Any]] = Field(None, description="New extra data (optional)")


class AssetResponse(AssetBase):
    """Schema for asset responses."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID = Field(..., description="Unique asset identifier")
    created_at: datetime = Field(..., description="Asset creation timestamp")
    updated_at: Optional[datetime] = Field(None, description="Last update timestamp")


class AssetList(BaseModel):
    """Schema for asset list responses."""

    assets: List[AssetResponse] = Field(..., description="List of assets")
    total: int = Field(..., description="Total number of assets")
    limit: int = Field(..., description="Items per page")
    offset: int = Field(..., description="Offset from start")


class AssetSearch(BaseModel):
    """Schema for asset search parameters."""

    search: Optional[str] = Field(None, description="Search term for ticker or name")
    asset_type: Optional[AssetType] = Field(None, description="Filter by asset type")
    classification: Optional[AssetClassification] = Field(None, description="Filter by classification")
    limit: int = Field(default=50, ge=1, le=1000, description="Maximum number of results")
    offset: int = Field(default=0, ge=0, description="Number of results to skip")
