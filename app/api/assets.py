"""
Assets API endpoints for external API integration.
"""

import logging
import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_dependencies import get_current_user_account_optional
from app.core.database import get_db
from app.models import Asset
from app.schemas.asset import AssetCreate, AssetResponse, AssetSearch, AssetSearchResponse, AssetUpdate
from app.services.asset_service import AssetService
from app.services.external.coingecko_service import CoinGeckoService
from app.services.price_sync_service import PriceSyncService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/assets", tags=["assets"])


@router.post("/", response_model=AssetResponse, status_code=201)
async def create_asset(asset_data: AssetCreate, db: AsyncSession = Depends(get_db)) -> AssetResponse:
    """Create a new asset"""
    asset_service = AssetService()
    return await asset_service.create_asset(db, asset_data)


@router.get("/search", response_model=List[AssetSearchResponse])
async def search_assets(
    query: str = Query(..., min_length=2, description="Search query for assets"),
    limit: int = Query(20, ge=1, le=50, description="Maximum number of results"),
    db: AsyncSession = Depends(get_db),
    current_account_id: Optional[uuid.UUID] = Depends(get_current_user_account_optional),
) -> List[AssetSearchResponse]:
    """
    Buscar assets en la base de datos.

    - Assets externos (coingecko, yfinance): visibles para todos
    - Assets manuales: solo los de la cuenta del usuario logueado
    """
    try:
        # Buscar solo en assets existentes de la base de datos
        existing_assets = await _search_existing_assets(query, limit, db, current_account_id)

        return existing_assets[:limit]

    except Exception as e:
        logger.error(f"Error searching assets: {e}")
        raise HTTPException(status_code=500, detail="Error interno en búsqueda de assets")


@router.get("/popular", response_model=List[AssetSearchResponse])
async def get_popular_assets(
    asset_type: Optional[str] = Query(None, description="Filter by asset type"),
    limit: int = Query(50, ge=1, le=100, description="Maximum number of results"),
    db: AsyncSession = Depends(get_db),
) -> List[AssetSearchResponse]:
    """Obtener assets populares por tipo"""
    try:
        # Por ahora, solo retornamos cryptos populares de CoinGecko
        # En el futuro, esto se puede expandir para otros tipos de assets
        if asset_type and asset_type.upper() != "CRYPTO":
            return []

        coingecko_service = CoinGeckoService()
        popular_cryptos = await coingecko_service.get_top_cryptos(limit)
        await coingecko_service.close()

        return [
            AssetSearchResponse(
                id=asset.get("id"),
                ticker=asset.get("symbol"),
                name=asset.get("name"),
                asset_type=asset.get("asset_type"),
                classification=asset.get("classification"),
                currency=asset.get("currency"),
                source=asset.get("source"),
                external_id=asset.get("external_id"),
                is_popular=asset.get("is_popular", False),
                popularity_rank=asset.get("popularity_rank"),
                current_price_usd=asset.get("current_price_usd"),
                price_change_24h=asset.get("price_change_24h"),
                volume_24h=asset.get("volume_24h"),
                market_cap=asset.get("market_cap"),
            )
            for asset in popular_cryptos
        ]

    except Exception as e:
        logger.error(f"Error getting popular assets: {e}")
        raise HTTPException(status_code=500, detail="Error interno obteniendo assets populares")


@router.post("/sync/prices")
async def sync_prices(
    asset_ids: Optional[List[str]] = Query(None, description="Specific asset IDs to sync"),
    force_all: bool = Query(False, description="Force sync all assets"),
    db: AsyncSession = Depends(get_db),
):
    """
    Sincronizar precios de activos
    - Si asset_ids: solo esos activos
    - Si force_all: todos los activos activos
    - Por defecto: solo activos con precios desactualizados
    """
    try:
        price_sync_service = PriceSyncService()

        if asset_ids:
            # Sincronizar assets específicos
            assets = await _get_assets_by_ids(asset_ids, db)
            results = await price_sync_service.sync_assets_batch(assets, db)
        elif force_all:
            # Sincronizar todos los assets activos
            assets = await _get_all_active_assets(db)
            results = await price_sync_service.sync_assets_batch(assets, db)
        else:
            # Sincronizar solo assets que lo necesiten
            assets = await price_sync_service.get_assets_needing_sync(db)
            results = await price_sync_service.sync_assets_batch(assets, db)

        await price_sync_service.close()

        return {"message": "Sincronización completada", "synced_count": len(results), "results": results}

    except Exception as e:
        logger.error(f"Error syncing prices: {e}")
        raise HTTPException(status_code=500, detail=f"Error en sincronización: {str(e)}")


@router.get("/", response_model=List[AssetResponse])
async def list_assets(
    search: str = Query(None, description="Search term for ticker or name"),
    asset_type: str = Query(None, description="Filter by asset type"),
    limit: int = Query(50, ge=1, le=1000, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    db: AsyncSession = Depends(get_db),
    current_account_id: Optional[uuid.UUID] = Depends(get_current_user_account_optional),
) -> List[AssetResponse]:
    """
    List all assets with optional filters.

    - Assets externos (coingecko, yfinance): visibles para todos
    - Assets manuales: solo los de la cuenta del usuario logueado
    """
    try:
        asset_service = AssetService()
        search_params = AssetSearch(search=search, asset_type=asset_type, limit=limit, offset=offset)
        assets, total = await asset_service.search_assets(db, search_params, current_account_id)
        return assets
    except Exception as e:
        logger.error(f"Error listing assets: {e}")
        raise HTTPException(status_code=500, detail="Error interno listando assets")


@router.get("/{asset_id}", response_model=AssetResponse)
async def get_asset(
    asset_id: str,
    db: AsyncSession = Depends(get_db),
    current_account_id: Optional[uuid.UUID] = Depends(get_current_user_account_optional),
) -> AssetResponse:
    """
    Get asset by ID.

    - Assets externos: accesibles para todos
    - Assets manuales: solo accesibles para la cuenta propietaria
    """
    try:
        asset_service = AssetService()
        asset = await asset_service.get_asset(db, uuid.UUID(asset_id))

        # Check if user can access this asset
        if asset.source == "manual" and asset.account_id != current_account_id:
            raise HTTPException(status_code=404, detail="Asset not found")

        return asset
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid asset ID format")
    except Exception as e:
        logger.error(f"Error getting asset {asset_id}: {e}")
        raise HTTPException(status_code=500, detail="Error interno obteniendo asset")


@router.put("/{asset_id}", response_model=AssetResponse)
async def update_asset(
    asset_id: str,
    asset_data: AssetUpdate,
    db: AsyncSession = Depends(get_db),
    current_account_id: Optional[uuid.UUID] = Depends(get_current_user_account_optional),
) -> AssetResponse:
    """
    Update an existing asset.

    - Assets externos: no se pueden actualizar (solo lectura)
    - Assets manuales: solo la cuenta propietaria puede actualizarlos
    """
    try:
        asset_service = AssetService()

        # First get the asset to check permissions
        asset = await asset_service.get_asset(db, uuid.UUID(asset_id))

        # Check if user can update this asset
        if asset.source == "manual" and asset.account_id != current_account_id:
            raise HTTPException(status_code=404, detail="Asset not found")
        elif asset.source != "manual":
            raise HTTPException(status_code=403, detail="External assets cannot be updated")

        return await asset_service.update_asset(db, uuid.UUID(asset_id), asset_data)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid asset ID format")
    except Exception as e:
        logger.error(f"Error updating asset {asset_id}: {e}")
        raise HTTPException(status_code=500, detail="Error interno actualizando asset")


@router.delete("/{asset_id}", status_code=204)
async def delete_asset(
    asset_id: str,
    db: AsyncSession = Depends(get_db),
    current_account_id: Optional[uuid.UUID] = Depends(get_current_user_account_optional),
) -> None:
    """
    Delete an asset.

    - Assets externos: no se pueden eliminar (solo lectura)
    - Assets manuales: solo la cuenta propietaria puede eliminarlos
    """
    try:
        asset_service = AssetService()

        # First get the asset to check permissions
        asset = await asset_service.get_asset(db, uuid.UUID(asset_id))

        # Check if user can delete this asset
        if asset.source == "manual" and asset.account_id != current_account_id:
            raise HTTPException(status_code=404, detail="Asset not found")
        elif asset.source != "manual":
            raise HTTPException(status_code=403, detail="External assets cannot be deleted")

        await asset_service.delete_asset(db, uuid.UUID(asset_id))
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid asset ID format")
    except Exception as e:
        logger.error(f"Error deleting asset {asset_id}: {e}")
        raise HTTPException(status_code=500, detail="Error interno eliminando asset")


@router.get("/{asset_id}/prices/history")
async def get_asset_price_history(
    asset_id: str,
    days: int = Query(30, ge=1, le=3650, description="Number of days of history"),
    db: AsyncSession = Depends(get_db),
):
    """Obtener historial de precios de un asset"""
    try:
        # Por ahora retornamos un placeholder
        # En el futuro, esto consultará la tabla prices
        return {"asset_id": asset_id, "days": days, "message": "Endpoint en desarrollo - consultará tabla prices"}

    except Exception as e:
        logger.error(f"Error getting price history: {e}")
        raise HTTPException(status_code=500, detail="Error interno obteniendo historial")


@router.get("/{asset_id}/prices/latest")
async def get_asset_latest_price(asset_id: str, db: AsyncSession = Depends(get_db)):
    """Obtener el precio más reciente de un asset"""
    try:
        # Por ahora retornamos un placeholder
        # En el futuro, esto consultará la tabla prices
        return {"asset_id": asset_id, "message": "Endpoint en desarrollo - consultará tabla prices"}

    except Exception as e:
        logger.error(f"Error getting latest price: {e}")
        raise HTTPException(status_code=500, detail="Error interno obteniendo precio")


# Funciones auxiliares
async def _search_existing_assets(
    query: str, limit: int, db: AsyncSession, account_id: Optional[uuid.UUID] = None
) -> List[AssetSearchResponse]:
    """Buscar assets existentes en la base de datos"""
    try:
        asset_service = AssetService()
        search_params = AssetSearch(search=query, limit=limit)
        assets, total = await asset_service.search_assets(db, search_params, account_id)

        return [
            AssetSearchResponse(
                id=str(asset.id),
                ticker=asset.ticker,
                name=asset.name,
                asset_type=asset.asset_type,
                classification=asset.classification,
                currency=asset.currency,
                source=asset.source or "manual",
                external_id=asset.external_id,
                is_popular=asset.is_popular,
                popularity_rank=asset.popularity_rank,
            )
            for asset in assets
        ]
    except Exception as e:
        logger.error(f"Error searching existing assets: {e}")
        return []


async def _search_external_apis(query: str, limit: int) -> List[AssetSearchResponse]:
    """Buscar assets en APIs externas"""
    try:
        coingecko_service = CoinGeckoService()
        search_results = await coingecko_service.search_assets(query)
        await coingecko_service.close()

        return [
            AssetSearchResponse(
                id=asset.get("id"),
                ticker=asset.get("symbol"),
                name=asset.get("name"),
                asset_type=asset.get("asset_type", "CRYPTO"),
                classification=asset.get("classification", "crypto"),
                currency=asset.get("currency", "USD"),
                source=asset.get("source", "coingecko"),
                external_id=asset.get("id"),
                is_popular=False,
                popularity_rank=None,
            )
            for asset in search_results[:limit]
        ]

    except Exception as e:
        logger.error(f"Error searching external APIs: {e}")
        return []


async def _get_assets_by_ids(asset_ids: List[str], db: AsyncSession) -> List[Asset]:
    """Obtener assets por IDs específicos"""
    # Por ahora retornamos lista vacía
    # En el futuro, esto consultará la tabla assets
    return []


async def _get_all_active_assets(db: AsyncSession) -> List[Asset]:
    """Obtener todos los assets activos"""
    # Por ahora retornamos lista vacía
    # En el futuro, esto consultará la tabla assets
    return []
