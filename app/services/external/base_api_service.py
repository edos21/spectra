"""
Base API service for external market data providers.
"""

from abc import ABC, abstractmethod
from typing import Dict, List


class BaseAPIService(ABC):
    """Base class for all external API services"""

    @property
    @abstractmethod
    def service_name(self) -> str:
        """Name of the service (e.g. 'coingecko', 'yfinance')"""
        pass

    @property
    @abstractmethod
    def rate_limit(self) -> int:
        """Call limit per minute"""
        pass

    @abstractmethod
    async def search_assets(self, query: str) -> List[Dict]:
        """Search assets by query"""
        pass

    @abstractmethod
    async def get_asset_details(self, external_id: str) -> Dict:
        """Get full details of an asset"""
        pass

    @abstractmethod
    async def get_prices_batch(self, external_ids: List[str]) -> List[Dict]:
        """Get prices of multiple assets"""
        pass

    async def health_check(self) -> Dict[str, str]:
        """Check health of the service"""
        return {"service": self.service_name, "status": "healthy", "rate_limit": f"{self.rate_limit} calls/minute"}
