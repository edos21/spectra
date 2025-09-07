"""
Price synchronization service for external APIs.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Asset, Price
from app.services.external.coingecko_service import CoinGeckoService

logger = logging.getLogger(__name__)


class PriceSyncService:
    """Service for syncing prices with external APIs"""

    def __init__(self):
        self.coingecko_service = CoinGeckoService()

    async def should_sync_asset(self, asset: Asset) -> bool:
        """Determine if an asset needs syncing"""
        if not asset.last_price_sync:
            return True

        time_since_sync = datetime.utcnow() - asset.last_price_sync
        return bool(time_since_sync.total_seconds() > (asset.sync_frequency_hours * 3600))

    async def sync_asset_price(self, asset: Asset, db: AsyncSession) -> Dict:
        """Sync price of a specific asset"""

        try:
            # 1. Get price from external API
            if asset.source == "coingecko":
                price_data = await self.coingecko_service.get_prices_batch([asset.external_id])
                if not price_data:
                    raise Exception(f"Could not get price for {asset.ticker}")

                price_info = price_data[0]
            else:
                raise Exception(f"Data source not supported: {asset.source}")

            # 2. Create new price record (INSERT, no UPSERT)
            new_price = Price(
                asset_id=asset.id,
                price_usd=price_info["price_usd"],
                volume_24h=price_info.get("volume_24h"),
                market_cap=price_info.get("market_cap"),
                price_change_24h=price_info.get("price_change_24h"),
                source=price_info["source"],
                timestamp=price_info["timestamp"],
                raw_data=price_info.get("raw_data"),
            )

            # Insert into database
            db.add(new_price)
            await db.commit()

            # 3. Update timestamp in Asset
            setattr(asset, "last_price_sync", datetime.utcnow())
            await db.commit()

            # 4. Optional: Clean up old prices (keep only last 2 years)
            await self._cleanup_old_prices(str(asset.id), db, years_to_keep=2)

            logger.info(f"Price synced for {asset.ticker}: ${price_info['price_usd']}")
            return dict(price_info)

        except Exception as e:
            logger.error(f"Error syncing price for {asset.ticker}: {e}")
            raise

    async def _cleanup_old_prices(self, asset_id: str, db: AsyncSession, years_to_keep: int = 2):
        """Clean up old price records"""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=years_to_keep * 365)

            # Get old prices
            old_prices_query = (
                select(Price)
                .where(Price.asset_id == asset_id, Price.timestamp < cutoff_date)
                .order_by(Price.timestamp.desc())
            )

            result = await db.execute(old_prices_query)
            old_prices = result.scalars().all()

            if old_prices:
                # Keep only the oldest price within the range
                prices_to_delete = old_prices[1:]  # Keep the first one

                for price in prices_to_delete:
                    await db.delete(price)

                await db.commit()
                logger.info(f"Deleted {len(prices_to_delete)} old prices for asset {asset_id}")

        except Exception as e:
            logger.error(f"Error cleaning up old prices: {e}")

    async def get_assets_needing_sync(self, db: AsyncSession) -> List[Asset]:
        """Get assets that need syncing"""
        try:
            # Get active assets that need sync
            query = select(Asset).where(
                Asset.source.isnot(None), Asset.external_id.isnot(None)  # Only external source assets
            )

            result = await db.execute(query)
            all_assets = result.scalars().all()

            # Filter by need for sync
            assets_needing_sync = [asset for asset in all_assets if await self.should_sync_asset(asset)]

            return assets_needing_sync

        except Exception as e:
            logger.error(f"Error getting assets for sync: {e}")
            return []

    async def sync_assets_batch(self, assets: List[Asset], db: AsyncSession) -> List[Dict]:
        """Sync multiple assets efficiently"""
        if not assets:
            return []

        # Group by data source
        coingecko_assets = [a for a in assets if a.source == "coingecko"]

        results = []

        # Sync CoinGecko assets
        if coingecko_assets:
            try:
                # Get prices in batch
                external_ids = [asset.external_id for asset in coingecko_assets]
                batch_prices = await self.coingecko_service.get_prices_batch(external_ids)

                # Create price records for each asset
                for asset in coingecko_assets:
                    try:
                        # Find corresponding price
                        price_info = next((p for p in batch_prices if p["external_id"] == asset.external_id), None)

                        if price_info:
                            # Create new price record
                            new_price = Price(
                                asset_id=asset.id,
                                price_usd=price_info["price_usd"],
                                volume_24h=price_info.get("volume_24h"),
                                market_cap=price_info.get("market_cap"),
                                price_change_24h=price_info.get("price_change_24h"),
                                source=price_info["source"],
                                timestamp=price_info["timestamp"],
                                raw_data=price_info.get("raw_data"),
                            )

                            db.add(new_price)

                            # Update timestamp in Asset
                            setattr(asset, "last_price_sync", datetime.utcnow())

                            results.append(
                                {
                                    "asset_id": str(asset.id),
                                    "ticker": asset.ticker,
                                    "status": "success",
                                    "price": price_info["price_usd"],
                                }
                            )

                        else:
                            results.append(
                                {
                                    "asset_id": str(asset.id),
                                    "ticker": asset.ticker,
                                    "status": "error",
                                    "error": "No price found in batch",
                                }
                            )

                    except Exception as e:
                        logger.error(f"Error processing asset {asset.ticker}: {e}")
                        results.append(
                            {"asset_id": str(asset.id), "ticker": asset.ticker, "status": "error", "error": str(e)}
                        )

                # Commit all changes
                await db.commit()

                # Clean up old prices
                for asset in coingecko_assets:
                    await self._cleanup_old_prices(str(asset.id), db)

            except Exception as e:
                logger.error(f"Error in sync batch of CoinGecko: {e}")
                await db.rollback()
                raise

        return results

    async def close(self):
        """Close external services"""
        await self.coingecko_service.close()
