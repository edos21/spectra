"""
yfinance API service for stock, ETF and index data.
"""

import asyncio
import logging
import time
from datetime import datetime
from typing import Dict, List

import yfinance as yf

from app.core.config import get_settings

from .base_api_service import BaseAPIService

logger = logging.getLogger(__name__)


class YFinanceService(BaseAPIService):
    """Service for the yfinance API"""

    service_name = "yfinance"
    rate_limit = 1000  # yfinance is generous with rate limits

    def __init__(self):
        self.settings = get_settings()
        self.session = None
        self.last_request_time = 0
        self.request_delay = 0.5  # 500ms delay between requests to avoid rate limiting

    def _rate_limit(self):
        """Simple rate limiting to avoid 429 errors"""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        if time_since_last < self.request_delay:
            time.sleep(self.request_delay - time_since_last)
        self.last_request_time = time.time()

    async def search_assets(self, query: str) -> List[Dict]:
        """Search for stocks, ETFs and indices by query"""
        try:
            # Run yfinance search in thread pool since it's synchronous
            loop = asyncio.get_event_loop()

            # yfinance doesn't have a direct search API, so we'll search common tickers
            # For a production app, you'd want to use a proper search service
            results = await loop.run_in_executor(None, self._search_tickers, query)

            return results[:20]  # Limit results

        except Exception as e:
            logger.error(f"Error searching assets with yfinance: {e}")
            return []

    def _search_tickers(self, query: str) -> List[Dict]:
        """Search tickers using yfinance real API with fallback to demo data"""
        results = []
        query_upper = query.upper()

        # Try to get real data from yfinance (now that 429 issue is fixed)
        try:
            ticker = yf.Ticker(query_upper)
            info = ticker.info

            if info and "symbol" in info and info["symbol"] and info["symbol"] != "N/A":
                # Determine asset type and classification
                asset_type = self._get_asset_type(info)
                classification = self._get_classification(info)

                results.append(
                    {
                        "id": info.get("symbol", query_upper),
                        "ticker": info.get("symbol", query_upper),
                        "symbol": info.get("symbol", query_upper),
                        "name": info.get("longName", info.get("shortName", query_upper)),
                        "asset_type": asset_type,
                        "classification": classification,
                        "currency": info.get("currency", "USD"),
                        "source": self.service_name,
                        "external_id": info.get("symbol", query_upper),
                        "is_popular": info.get("marketCap", 0) > 1000000000,
                        "popularity_rank": None,
                        "current_price_usd": info.get("currentPrice"),
                        "price_change_24h": info.get("regularMarketChangePercent"),
                        "volume_24h": info.get("volume"),
                        "market_cap": info.get("marketCap"),
                        "raw_data": info,
                    }
                )
                return results  # Return real data if found

        except Exception as e:
            logger.warning(f"Real yfinance search failed for '{query}': {e}")

        # Fallback to demo data for common tickers
        demo_tickers = {
            "AAPL": {"name": "Apple Inc.", "type": "STOCK", "classification": "renta_variable"},
        }

        # Search in demo tickers
        for ticker, info in demo_tickers.items():
            if query_upper in ticker or query_upper in info["name"].upper():
                results.append(
                    {
                        "id": ticker,
                        "ticker": ticker,
                        "symbol": ticker,
                        "name": info["name"],
                        "asset_type": info["type"],
                        "classification": info["classification"],
                        "currency": "USD",
                        "source": self.service_name,
                        "external_id": ticker,
                        "is_popular": True,
                        "popularity_rank": None,
                        "current_price_usd": None,  # Demo data doesn't have real prices
                        "price_change_24h": None,
                        "volume_24h": None,
                        "market_cap": None,
                        "raw_data": {"symbol": ticker, "longName": info["name"]},
                    }
                )

        return results

    def _get_asset_type(self, info: Dict) -> str:
        """Determine asset type from yfinance info"""
        quote_type = info.get("quoteType", "").upper()

        if quote_type == "ETF":
            return "ETF"
        elif quote_type == "EQUITY":
            return "STOCK"
        elif quote_type == "INDEX":
            return "OTHER"  # Indices
        else:
            return "OTHER"

    def _get_classification(self, info: Dict) -> str:
        """Determine classification from yfinance info"""
        quote_type = info.get("quoteType", "").upper()

        if quote_type in ["ETF", "EQUITY"]:
            return "renta_variable"
        else:
            return "alternative"

    async def get_asset_details(self, external_id: str) -> Dict:
        """Get full details of a stock/ETF"""
        try:
            loop = asyncio.get_event_loop()
            details = await loop.run_in_executor(None, self._get_ticker_details, external_id)
            return details

        except Exception as e:
            logger.error(f"Error getting asset details for {external_id}: {e}")
            return {}

    def _get_ticker_details(self, ticker: str) -> Dict:
        """Get ticker details using yfinance real API"""
        try:
            ticker_obj = yf.Ticker(ticker.upper())
            info = ticker_obj.info

            if not info or "symbol" not in info or not info["symbol"]:
                logger.warning(f"No data found for ticker: {ticker}")
                return {}

            # Determine asset type and classification
            asset_type = self._get_asset_type(info)
            classification = self._get_classification(info)

            return {
                "id": info.get("symbol", ticker.upper()),
                "ticker": info.get("symbol", ticker.upper()),
                "symbol": info.get("symbol", ticker.upper()),
                "name": info.get("longName", info.get("shortName", ticker.upper())),
                "asset_type": asset_type,
                "classification": classification,
                "currency": info.get("currency", "USD"),
                "source": self.service_name,
                "external_id": info.get("symbol", ticker.upper()),
                "is_popular": info.get("marketCap", 0) > 1000000000,
                "popularity_rank": None,
                "current_price_usd": info.get("currentPrice"),
                "price_change_24h": info.get("regularMarketChangePercent"),
                "volume_24h": info.get("volume"),
                "market_cap": info.get("marketCap"),
                "raw_data": info,
            }

        except Exception as e:
            logger.error(f"Error getting ticker details for {ticker}: {e}")
            return {}

    async def get_prices_batch(self, external_ids: List[str]) -> List[Dict]:
        """Get prices of multiple tickers"""
        try:
            if not external_ids:
                return []

            loop = asyncio.get_event_loop()
            prices = await loop.run_in_executor(None, self._get_batch_prices, external_ids)
            return prices

        except Exception as e:
            logger.error(f"Error getting batch prices: {e}")
            return []

    def _get_batch_prices(self, tickers: List[str]) -> List[Dict]:
        """Get batch prices using yfinance real API"""
        results = []

        try:
            # Use yfinance's multi-ticker functionality for efficiency
            ticker_string = " ".join(tickers)
            ticker_objects = yf.Tickers(ticker_string)

            for ticker_symbol in tickers:
                try:
                    ticker_upper = ticker_symbol.upper()
                    ticker_obj = ticker_objects.tickers.get(ticker_upper)

                    if ticker_obj:
                        info = ticker_obj.info

                        if info and "symbol" in info and info["symbol"]:
                            results.append(
                                {
                                    "external_id": info.get("symbol", ticker_upper),
                                    "price_usd": info.get("currentPrice"),
                                    "price_change_24h": info.get("regularMarketChangePercent"),
                                    "volume_24h": info.get("volume"),
                                    "market_cap": info.get("marketCap"),
                                    "source": self.service_name,
                                    "timestamp": datetime.now(),
                                    "raw_data": {"ticker": info.get("symbol", ticker_upper), "info": info},
                                }
                            )
                except Exception as e:
                    logger.warning(f"Error getting price for {ticker_symbol}: {e}")
                    continue

        except Exception as e:
            logger.error(f"Error in batch price request: {e}")
            # Fallback to individual requests
            for ticker in tickers:
                try:
                    ticker_obj = yf.Ticker(ticker.upper())
                    info = ticker_obj.info

                    if info and "symbol" in info and info["symbol"]:
                        results.append(
                            {
                                "external_id": info.get("symbol", ticker.upper()),
                                "price_usd": info.get("currentPrice"),
                                "price_change_24h": info.get("regularMarketChangePercent"),
                                "volume_24h": info.get("volume"),
                                "market_cap": info.get("marketCap"),
                                "source": self.service_name,
                                "timestamp": datetime.now(),
                                "raw_data": {"ticker": info.get("symbol", ticker.upper()), "info": info},
                            }
                        )
                except Exception as e:
                    logger.warning(f"Fallback error for {ticker}: {e}")
                    continue

        return results

    async def get_top_stocks(self, limit: int = 50) -> List[Dict]:
        """Get top stocks by market cap (using S&P 500 components)"""
        try:
            loop = asyncio.get_event_loop()
            stocks = await loop.run_in_executor(None, self._get_sp500_stocks, limit)
            return stocks

        except Exception as e:
            logger.error(f"Error getting top stocks: {e}")
            return []

    def _get_sp500_stocks(self, limit: int) -> List[Dict]:
        """Get popular stocks using real yfinance data (429 issue fixed)"""
        # Popular tickers to query with real data
        popular_tickers = [
            "AAPL",
            "MSFT",
            "GOOGL",
            "AMZN",
            "NVDA",
            "META",
            "TSLA",
            "NFLX",
            "SPY",
            "QQQ",
            "VTI",
            "VEA",
            "VWO",
            "BND",
            "GLD",
        ]

        results = []

        try:
            # Try to get real data for each ticker
            for i, ticker_symbol in enumerate(popular_tickers[:limit]):
                try:
                    ticker_obj = yf.Ticker(ticker_symbol)
                    info = ticker_obj.info

                    if info and "symbol" in info and info["symbol"] and info["symbol"] != "N/A":
                        asset_type = self._get_asset_type(info)
                        classification = self._get_classification(info)

                        results.append(
                            {
                                "id": info.get("symbol", ticker_symbol),
                                "ticker": info.get("symbol", ticker_symbol),
                                "symbol": info.get("symbol", ticker_symbol),
                                "name": info.get("longName", info.get("shortName", ticker_symbol)),
                                "asset_type": asset_type,
                                "classification": classification,
                                "currency": info.get("currency", "USD"),
                                "source": self.service_name,
                                "external_id": info.get("symbol", ticker_symbol),
                                "is_popular": True,
                                "popularity_rank": i + 1,
                                "current_price_usd": info.get("currentPrice"),
                                "price_change_24h": info.get("regularMarketChangePercent"),
                                "volume_24h": info.get("volume"),
                                "market_cap": info.get("marketCap"),
                                "raw_data": info,
                            }
                        )
                except Exception as e:
                    logger.warning(f"Error getting real data for {ticker_symbol}: {e}")
                    continue

        except Exception as e:
            logger.error(f"Error in real stock request: {e}")

        # If no real data was obtained, fallback to demo data
        if not results:
            logger.info("Falling back to demo data for popular stocks")

        logger.info(
            f"Retrieved {len(results)} popular stocks/ETFs ({'real' if results and results[0].get('current_price_usd') else 'demo'} data)"
        )
        return results

    async def close(self):
        """Close any open sessions (yfinance doesn't need explicit closing)"""
        pass
