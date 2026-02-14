import logging
from typing import List, Dict
from motor.motor_asyncio import AsyncIOMotorDatabase
from backend.exchange_service import ExchangeService
from backend.encryption import decrypt_data
import ccxt

logger = logging.getLogger(__name__)

class ArbitrageService:
    """
    Service for detecting arbitrage opportunities across exchanges
    """
    
    def __init__(self):
        self.exchange_service = ExchangeService()
    
    async def find_arbitrage_opportunities(self, db: AsyncIOMotorDatabase, user_id: str, 
                                          symbols: List[str] = None) -> List[Dict]:
        """
        Find arbitrage opportunities across user's connected exchanges
        """
        opportunities = []
        
        try:
            # Get user's exchange API keys
            exchange_keys = await db.exchange_api_keys.find(
                {"user_id": user_id, "is_connected": True},
                {"_id": 0}
            ).to_list(100)
            
            if len(exchange_keys) < 2:
                return opportunities
            
            # Default symbols to check
            if not symbols:
                symbols = ['BTC/USDT', 'ETH/USDT', 'BNB/USDT', 'SOL/USDT', 'XRP/USDT']
            
            # Initialize exchanges
            exchanges = {}
            for key_doc in exchange_keys:
                try:
                    exchange = await self.exchange_service.initialize_exchange(
                        exchange_id=key_doc['exchange_id'],
                        api_key=key_doc['api_key'],
                        api_secret=decrypt_data(key_doc['api_secret_encrypted']),
                        api_passphrase=decrypt_data(key_doc['api_passphrase_encrypted']) if key_doc.get('api_passphrase_encrypted') else None,
                        testnet=key_doc.get('testnet', False)
                    )
                    exchanges[key_doc['exchange_id']] = exchange
                except Exception as e:
                    logger.error(f"Failed to initialize {key_doc['exchange_id']}: {e}")
            
            # Compare prices across exchanges
            for symbol in symbols:
                prices = {}
                
                for exchange_id, exchange in exchanges.items():
                    try:
                        ticker = await self.exchange_service.get_ticker(exchange, symbol)
                        if ticker and 'last' in ticker:
                            prices[exchange_id] = ticker['last']
                    except Exception as e:
                        logger.debug(f"Failed to fetch {symbol} from {exchange_id}: {e}")
                
                # Find arbitrage opportunities
                if len(prices) >= 2:
                    min_exchange = min(prices, key=prices.get)
                    max_exchange = max(prices, key=prices.get)
                    
                    buy_price = prices[min_exchange]
                    sell_price = prices[max_exchange]
                    profit_pct = ((sell_price - buy_price) / buy_price) * 100
                    
                    # Only report if profit > 0.5% (to account for fees)
                    if profit_pct > 0.5:
                        opportunities.append({
                            'symbol': symbol,
                            'buy_exchange': min_exchange,
                            'sell_exchange': max_exchange,
                            'buy_price': buy_price,
                            'sell_price': sell_price,
                            'profit_percentage': round(profit_pct, 2)
                        })
        
        except Exception as e:
            logger.error(f"Failed to find arbitrage opportunities: {e}")
        
        # Sort by profit percentage
        opportunities.sort(key=lambda x: x['profit_percentage'], reverse=True)
        return opportunities