"""
CoinGecko API service for cryptocurrency market data.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import get_settings

from .base_api_service import BaseAPIService

logger = logging.getLogger(__name__)


class CoinGeckoService(BaseAPIService):
    """Service for the CoinGecko API"""

    service_name = "coingecko"
    rate_limit = 100  # 100 calls per minute

    def __init__(self):
        settings = get_settings()
        self.base_url = settings.coingecko_api_url
        self.api_key = settings.coin_gecko_api_key
        self.session: Optional[httpx.AsyncClient] = None
        self.last_request_time = 0
        self.request_count = 0
        self.rate_limit_reset_time = datetime.now()

    async def _get_session(self) -> httpx.AsyncClient:
        """Get or create HTTP session"""
        if self.session is None:
            headers = {"User-Agent": "Lumina-Spectra/1.0", "Accept": "application/json"}

            # Add API key if available
            if self.api_key:
                headers["x-cg-demo-api-key"] = self.api_key

            self.session = httpx.AsyncClient(timeout=30.0, headers=headers)
        return self.session

    async def _check_rate_limit(self):
        """Check and respect rate limiting"""
        now = datetime.now()

        # Reset counter if 1 minute has passed
        if now - self.rate_limit_reset_time >= timedelta(minutes=1):
            self.request_count = 0
            self.rate_limit_reset_time = now

        # Check if we can make the request
        if self.request_count >= self.rate_limit:
            wait_time = 60 - (now - self.rate_limit_reset_time).seconds
            if wait_time > 0:
                logger.warning(f"Rate limit reached. Waiting {wait_time} seconds")
                await asyncio.sleep(wait_time)
                self.request_count = 0
                self.rate_limit_reset_time = datetime.now()

        self.request_count += 1

    async def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Dict[str, Any]:
        """Make HTTP request with rate limiting"""
        await self._check_rate_limit()

        session = await self._get_session()
        url = f"{self.base_url}/{endpoint}"

        try:
            response = await session.get(url, params=params)
            response.raise_for_status()
            json_data = response.json()
            return json_data if isinstance(json_data, dict) else {"data": json_data}
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error {e.response.status_code}: {e.response.text}")
            raise
        except httpx.RequestError as e:
            logger.error(f"Request error: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            raise

    async def search_assets(self, query: str) -> List[Dict]:
        """Search for cryptos by query - optimized with trending coins first"""
        try:
            # Strategy: Start with trending coins (usually what users search for)
            # Then fall back to full list if needed
            query_lower = query.lower()

            # 1. First try trending coins (more relevant, fewer results)
            try:
                trending_data = await self._make_request("search/trending")
                # Handle both direct dict response and wrapped response
                if isinstance(trending_data, dict) and "data" in trending_data:
                    trending_coins = trending_data["data"].get("coins", [])
                else:
                    trending_coins = trending_data.get("coins", [])

                # Filter trending coins by query and transform to our format
                matching_trending = []
                for coin in trending_coins:
                    if isinstance(coin, dict) and "item" in coin and isinstance(coin["item"], dict):
                        item = coin["item"]
                        if query_lower in item.get("name", "").lower() or query_lower in item.get("symbol", "").lower():
                            matching_trending.append(
                                {
                                    "id": item.get("id"),
                                    "ticker": str(item.get("symbol", "")).upper(),
                                    "symbol": str(item.get("symbol", "")).upper(),
                                    "name": item.get("name"),
                                    "asset_type": "CRYPTO",
                                    "classification": "crypto",
                                    "currency": "USD",
                                    "source": self.service_name,
                                    "external_id": item.get("id"),
                                    "is_popular": True,
                                    "popularity_rank": item.get("market_cap_rank"),
                                    "raw_data": item,
                                }
                            )

                if matching_trending:
                    logger.info(f"Found {len(matching_trending)} matching trending coins for '{query}'")
                    return matching_trending[:20]

            except Exception as e:
                logger.debug(f"Trending search failed, falling back to full list: {e}")

            # 2. Fallback: Use coins/list (more comprehensive but slower)
            coins_data = await self._make_request("coins/list")

            # Handle both direct list response and wrapped response
            if isinstance(coins_data, dict) and "data" in coins_data:
                coins_list = coins_data["data"]
            else:
                coins_list = coins_data

            # Filter by query (case insensitive) and transform to our format
            matching_coins = []
            for coin in coins_list:
                if isinstance(coin, dict) and (
                    query_lower in coin.get("name", "").lower() or query_lower in coin.get("symbol", "").lower()
                ):
                    matching_coins.append(
                        {
                            "id": coin.get("id"),
                            "ticker": str(coin.get("symbol", "")).upper(),
                            "symbol": str(coin.get("symbol", "")).upper(),
                            "name": coin.get("name"),
                            "asset_type": "CRYPTO",
                            "classification": "crypto",
                            "currency": "USD",
                            "source": self.service_name,
                            "external_id": coin.get("id"),
                            "is_popular": coin.get("market_cap_rank", 0) <= 100,
                            "popularity_rank": coin.get("market_cap_rank"),
                            "raw_data": coin,
                        }
                    )

            # Limit results
            return matching_coins[:20]

        except Exception as e:
            logger.error(f"Error searching assets: {e}")
            return []

    async def get_asset_details(self, external_id: str) -> Dict:
        """Get full details of a crypto"""
        try:
            # Get basic information
            coin_data = await self._make_request(f"coins/{external_id}")

            # Get current price
            price_data = await self._make_request(
                "simple/price",
                params={
                    "ids": external_id,
                    "vs_currencies": "usd",
                    "include_24hr_change": "true",
                    "include_24hr_vol": "true",
                    "include_market_cap": "true",
                },
            )

            # Combine data
            result = {
                "id": coin_data.get("id"),
                "ticker": str(coin_data.get("symbol", "")).upper(),
                "symbol": str(coin_data.get("symbol", "")).upper(),
                "name": coin_data.get("name"),
                "asset_type": "CRYPTO",
                "classification": "crypto",
                "currency": "USD",
                "source": self.service_name,
                "external_id": external_id,
                "is_popular": coin_data.get("market_cap_rank", 0) <= 100,
                "popularity_rank": coin_data.get("market_cap_rank"),
                "raw_data": coin_data,
            }

            # Add price data if available
            if external_id in price_data:
                price_info = price_data[external_id]
                result.update(
                    {
                        "current_price_usd": price_info.get("usd"),
                        "price_change_24h": price_info.get("usd_24h_change"),
                        "volume_24h": price_info.get("usd_24h_vol"),
                        "market_cap": price_info.get("usd_market_cap"),
                    }
                )

            return result

        except Exception as e:
            logger.error(f"Error getting asset details for {external_id}: {e}")
            return {}

    async def get_prices_batch(self, external_ids: List[str]) -> List[Dict]:
        """Get prices of multiple cryptos"""
        try:
            if not external_ids:
                return []

            # CoinGecko supports multiple IDs in one call
            price_data = await self._make_request(
                "simple/price",
                params={
                    "ids": ",".join(external_ids),
                    "vs_currencies": "usd",
                    "include_24hr_change": "true",
                    "include_24hr_vol": "true",
                    "include_market_cap": "true",
                },
            )

            results = []
            for coin_id, price_info in price_data.items():
                if isinstance(price_info, dict):
                    results.append(
                        {
                            "external_id": coin_id,
                            "price_usd": price_info.get("usd"),
                            "price_change_24h": price_info.get("usd_24h_change"),
                            "volume_24h": price_info.get("usd_24h_vol"),
                            "market_cap": price_info.get("usd_market_cap"),
                            "source": self.service_name,
                            "timestamp": datetime.now(),
                            "raw_data": price_info,
                        }
                    )

            return results

        except Exception as e:
            logger.error(f"Error getting batch prices: {e}")
            return []

    async def get_top_cryptos(self, limit: int = 50) -> List[Dict]:
        """Get top cryptos by market cap - single API call"""
        try:
            # Single API call to get top cryptos with all data
            coins_data = await self._make_request(
                "coins/markets",
                params={
                    "vs_currency": "usd",
                    "order": "market_cap_desc",
                    "per_page": limit,
                    "page": 1,
                    "sparkline": False,
                    "include_24hr_change": "true",
                    "include_24hr_vol": "true",
                    "include_market_cap": "true",
                },
            )

            # Handle both direct list response and wrapped response
            if isinstance(coins_data, dict) and "data" in coins_data:
                coins_list = coins_data["data"]
            else:
                coins_list = coins_data

            results: List[Dict[str, Any]] = []
            for coin in coins_list:
                if isinstance(coin, dict):
                    results.append(
                        {
                            "id": coin.get("id"),
                            "ticker": str(coin.get("symbol", "")).upper(),
                            "symbol": str(coin.get("symbol", "")).upper(),
                            "name": coin.get("name"),
                            "asset_type": "CRYPTO",
                            "classification": "crypto",
                            "currency": "USD",
                            "source": self.service_name,
                            "external_id": coin.get("id"),
                            "is_popular": True,
                            "popularity_rank": coin.get("market_cap_rank"),
                            "current_price_usd": coin.get("current_price"),
                            "price_change_24h": coin.get("price_change_percentage_24h"),
                            "volume_24h": coin.get("total_volume"),
                            "market_cap": coin.get("market_cap"),
                            "raw_data": coin,
                        }
                    )

            logger.info(f"Retrieved {len(results)} top cryptos in single API call")
            return results

        except Exception as e:
            logger.error(f"Error getting top cryptos: {e}")
            return []

    async def close(self):
        """Close HTTP session"""
        if self.session:
            await self.session.aclose()
            self.session = None
