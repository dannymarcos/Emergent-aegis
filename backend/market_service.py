import aiohttp
import logging
from typing import List, Dict, Optional
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

class MarketDataService:
    """Service for fetching cryptocurrency market data"""
    
    def __init__(self):
        self.coingecko_url = "https://api.coingecko.com/api/v3"
        self.fmp_url = "https://financialmodelingprep.com/api/v3"
    
    async def get_trending_coins(self, limit: int = 10) -> List[Dict]:
        """Get trending cryptocurrencies from CoinGecko"""
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.coingecko_url}/search/trending"
                async with session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()
                        coins = data.get('coins', [])[:limit]
                        return [{
                            'id': coin['item']['id'],
                            'symbol': coin['item']['symbol'],
                            'name': coin['item']['name'],
                            'thumb': coin['item']['thumb'],
                            'market_cap_rank': coin['item'].get('market_cap_rank', 0)
                        } for coin in coins]
                    return []
        except Exception as e:
            logger.error(f"Error fetching trending coins: {e}")
            return []
    
    async def get_coin_prices(self, coin_ids: List[str]) -> Dict:
        """Get current prices for specific coins"""
        try:
            async with aiohttp.ClientSession() as session:
                ids = ','.join(coin_ids)
                url = f"{self.coingecko_url}/simple/price?ids={ids}&vs_currencies=usd&include_24hr_change=true"
                async with session.get(url) as response:
                    if response.status == 200:
                        return await response.json()
                    return {}
        except Exception as e:
            logger.error(f"Error fetching coin prices: {e}")
            return {}
    
    async def search_coins(self, query: str) -> List[Dict]:
        """Search cryptocurrencies"""
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.coingecko_url}/search?query={query}"
                async with session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data.get('coins', [])[:10]
                    return []
        except Exception as e:
            logger.error(f"Error searching coins: {e}")
            return []
    
    async def get_crypto_news(self, limit: int = 20) -> List[Dict]:
        """Get crypto news from free sources"""
        try:
            async with aiohttp.ClientSession() as session:
                # Using FMP free tier (no API key needed for basic news)
                url = f"{self.fmp_url}/stock_news?tickers=CRYPTO:BTC&limit={limit}"
                async with session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()
                        return [{
                            'title': article.get('title', ''),
                            'description': article.get('text', ''),
                            'url': article.get('url', ''),
                            'source': article.get('site', 'Unknown'),
                            'published_at': article.get('publishedDate', datetime.now(timezone.utc).isoformat()),
                            'image_url': article.get('image', None)
                        } for article in data[:limit]] if isinstance(data, list) else []
                    return []
        except Exception as e:
            logger.error(f"Error fetching crypto news: {e}")
            # Fallback to mock news if API fails
            return self._get_fallback_news(limit)
    
    def _get_fallback_news(self, limit: int) -> List[Dict]:
        """Return fallback news when API is unavailable"""
        return [
            {
                'title': 'Crypto Markets Update',
                'description': 'Stay tuned for the latest cryptocurrency market updates and analysis.',
                'url': '#',
                'source': 'AEGIS IA',
                'published_at': datetime.now(timezone.utc).isoformat(),
                'image_url': None
            }
        ]
