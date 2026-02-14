import aiohttp
import logging
from typing import List, Dict
from datetime import datetime

logger = logging.getLogger(__name__)

class MarketDataService:
    """
    Service for fetching market data from CoinGecko and news from free sources
    """
    
    def __init__(self):
        self.coingecko_base = "https://api.coingecko.com/api/v3"
        self.news_api_base = "https://financialmodelingprep.com/stable/news"
    
    async def get_trending_coins(self, limit: int = 20) -> List[Dict]:
        """
        Get trending cryptocurrencies
        """
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.coingecko_base}/search/trending"
                async with session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()
                        coins = data.get('coins', [])
                        return [{
                            'id': coin['item']['id'],
                            'symbol': coin['item']['symbol'],
                            'name': coin['item']['name'],
                            'market_cap_rank': coin['item'].get('market_cap_rank'),
                            'thumb': coin['item'].get('thumb'),
                            'price_btc': coin['item'].get('price_btc', 0)
                        } for coin in coins[:limit]]
        except Exception as e:
            logger.error(f"Failed to fetch trending coins: {e}")
        return []
    
    async def get_coin_prices(self, coin_ids: List[str]) -> Dict:
        """
        Get current prices for multiple coins
        """
        try:
            ids = ','.join(coin_ids)
            async with aiohttp.ClientSession() as session:
                url = f"{self.coingecko_base}/simple/price"
                params = {
                    'ids': ids,
                    'vs_currencies': 'usd',
                    'include_24hr_change': 'true',
                    'include_24hr_vol': 'true',
                    'include_market_cap': 'true'
                }
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        return await response.json()
        except Exception as e:
            logger.error(f"Failed to fetch coin prices: {e}")
        return {}
    
    async def search_coins(self, query: str) -> List[Dict]:
        """
        Search for cryptocurrencies
        """
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.coingecko_base}/search"
                params = {'query': query}
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data.get('coins', [])
        except Exception as e:
            logger.error(f"Failed to search coins: {e}")
        return []
    
    async def get_crypto_news(self, limit: int = 20) -> List[Dict]:
        """
        Get latest crypto news from free sources
        """
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.news_api_base}/crypto-latest"
                params = {'page': 0, 'limit': limit}
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        news_data = await response.json()
                        return [{
                            'title': item.get('title', ''),
                            'description': item.get('text', ''),
                            'url': item.get('url', ''),
                            'source': item.get('site', 'Unknown'),
                            'published_at': item.get('publishedDate', datetime.now().isoformat()),
                            'image_url': item.get('image')
                        } for item in news_data]
        except Exception as e:
            logger.error(f"Failed to fetch crypto news: {e}")
            # Fallback mock news
            return [{
                'title': 'Bitcoin Reaches New Highs',
                'description': 'Bitcoin continues its upward trajectory in the crypto market.',
                'url': 'https://example.com',
                'source': 'Crypto News',
                'published_at': datetime.now().isoformat(),
                'image_url': None
            }]
        return []